from __future__ import annotations

from io import BytesIO
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest

from app import main
from app.config import RuntimeSettings
from app import teams
from app import whatsapp


def test_health_and_config_endpoints(client):
    assert client.get("/health").json() == {"status": "ok"}
    config = client.get("/api/config").json()
    assert "manifest" in config
    assert "runtime" in config
    assert "table_games" in config["starter_questions"]


def test_entra_protects_api_when_enabled(client, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(
        main,
        "settings",
        RuntimeSettings(
            openai_api_key="",
            twilio_auth_token="",
            twilio_account_sid="",
            twilio_account_auth_token="",
            entra_tenant_id="tenant-id",
            entra_client_id="client-id",
            entra_authority="https://login.microsoftonline.com/tenant-id",
            entra_api_audience="api://client-id",
            entra_api_scope="api://client-id/access_as_user",
            whatsapp_history_limit=18,
        ),
    )

    protected = client.get("/api/projects")
    public_config = client.get("/api/config")

    assert protected.status_code == 401
    assert "Microsoft Entra ID" in protected.json()["detail"]
    assert public_config.status_code == 200
    assert public_config.json()["runtime"]["identity"]["enabled"] is True


def test_entra_identity_audit_records_authenticated_mutation(client, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(
        main,
        "settings",
        RuntimeSettings(
            openai_api_key="",
            twilio_auth_token="",
            twilio_account_sid="",
            twilio_account_auth_token="",
            entra_tenant_id="tenant-id",
            entra_client_id="client-id",
            entra_authority="https://login.microsoftonline.com/tenant-id",
            entra_api_audience="api://client-id",
            entra_api_scope="api://client-id/access_as_user",
            whatsapp_history_limit=18,
        ),
    )

    async def fake_authenticate(request, runtime, validator):
        request.state.identity = SimpleNamespace(
            actor_name="Casey Operator (casey@example.com)",
            email="casey@example.com",
            subject="subject-123",
            tenant_id="tenant-id",
        )
        return request.state.identity

    monkeypatch.setattr(main, "authenticate_request", fake_authenticate)

    created = client.post(
        "/api/projects",
        json={"name": "Identity Audited Project", "actor_name": "Casey Operator (casey@example.com)"},
    )
    audit = client.get("/api/identity-audit")

    assert created.status_code == 200
    assert created.json()["project"]["created_by"] == "Casey Operator (casey@example.com)"
    assert audit.status_code == 200
    assert audit.json()["events"][0]["event_type"] == "api_mutation"
    assert audit.json()["events"][0]["actor_email"] == "casey@example.com"


def test_root_returns_runtime_fallback_shell(client):
    original_settings = main.settings
    main.settings = RuntimeSettings(
        openai_api_key="",
        twilio_auth_token="",
        twilio_account_sid="",
        twilio_account_auth_token="",
        whatsapp_history_limit=18,
        frontend_dist_dir=Path("/tmp/nonexistent-expert-agent-frontend"),
        frontend_index_file=Path("/tmp/nonexistent-expert-agent-frontend/index.html"),
    )
    try:
        response = client.get("/")
    finally:
        main.settings = original_settings

    assert response.status_code == 200
    assert "backend is running" in response.text


def test_root_serves_built_frontend_when_available(client, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    dist_dir = tmp_path / "dist"
    dist_dir.mkdir()
    index_file = dist_dir / "index.html"
    asset_dir = dist_dir / "assets"
    asset_dir.mkdir()
    asset_file = asset_dir / "app.js"
    index_file.write_text("<html><body>Built frontend</body></html>")
    asset_file.write_text("console.log('asset')")

    monkeypatch.setattr(
        main,
        "settings",
        RuntimeSettings(
            openai_api_key="",
            twilio_auth_token="",
            twilio_account_sid="",
            twilio_account_auth_token="",
            whatsapp_history_limit=18,
            frontend_dist_dir=dist_dir,
            frontend_index_file=index_file,
        ),
    )

    index_response = client.get("/")
    asset_response = client.get("/assets/app.js")

    assert index_response.status_code == 200
    assert "Built frontend" in index_response.text
    assert asset_response.status_code == 200
    assert "console.log('asset')" in asset_response.text


def test_upsert_sme_and_recommend(client):
    response = client.post(
        "/api/smes",
        json={
            "persona_key": "persona-02-table-supervisor",
            "name": "Morgan Ops",
            "whatsapp_phone": "whatsapp:+15551110000",
            "teams_upn": "morgan.ops@example.com",
            "email": "morgan@example.com",
            "title": "Floor Operations Manager",
            "organization": "Caesars Entertainment",
            "role_mode": "table_games",
            "vertical": "Table Solutions",
            "expertise": "dealer workflow and pit procedures",
        },
    )
    assert response.status_code == 200
    assert response.json()["profile"]["email"] == "morgan@example.com"
    assert response.json()["profile"]["organization"] == "Caesars Entertainment"
    assert response.json()["profile"]["persona_key"] == "persona-02-table-supervisor"
    assert response.json()["profile"]["teams_upn"] == "morgan.ops@example.com"

    recommendations = client.post(
        "/api/smes/recommend",
        json={"topic": "pit procedures for dealer workflow", "limit": 3},
    )
    assert recommendations.status_code == 200
    assert recommendations.json()["profiles"][0]["name"] == "Morgan Ops"


def test_project_workspace_uses_project_scoped_smes(client):
    sme_response = client.post(
        "/api/smes",
        json={
            "name": "Casey Ops",
            "whatsapp_phone": "whatsapp:+15551110001",
            "email": "casey.ops@example.com",
            "organization": "MGM Resorts",
            "role_mode": "table_games",
            "vertical": "Table Solutions",
            "expertise": "table operations and dealer procedures",
        },
    )
    sme_id = sme_response.json()["profile"]["id"]
    project_response = client.post(
        "/api/projects",
        json={"name": "Scoped Project", "description": "Project scoped roster"},
    )
    project_id = project_response.json()["project"]["id"]

    client.post(f"/api/projects/{project_id}/smes", json={"sme_profile_id": sme_id, "scope": "Table operations"})
    workspace = client.get(f"/api/projects/{project_id}/workspace")

    assert workspace.status_code == 200
    assert len(workspace.json()["smes"]) == 1
    assert workspace.json()["smes"][0]["name"] == "Casey Ops"


def test_project_operating_areas_persist_through_api(client):
    response = client.post(
        "/api/projects",
        json={
            "name": "Operating Area API Project",
            "operating_areas": ["Table Games Operations", "Compliance & AML"],
            "primary_operating_area": "Compliance & AML",
        },
    )

    assert response.status_code == 200
    project = response.json()["project"]
    assert project["operating_areas"] == ["Compliance & AML", "Table Games Operations"]
    assert project["primary_operating_area"] == "Compliance & AML"


def test_project_affected_personas_persist_through_api(client):
    response = client.post(
        "/api/projects",
        json={
            "name": "Persona Impact API Project",
            "affected_personas": ["persona-02-table-supervisor", "persona-07-casino-analyst"],
        },
    )

    assert response.status_code == 200
    project = response.json()["project"]
    assert project["affected_personas"] == ["persona-02-table-supervisor", "persona-07-casino-analyst"]


def test_project_type_and_target_issue_flow_through_api(client):
    response = client.post(
        "/api/projects",
        json={
            "name": "Change Request Intake",
            "project_type": "change_request_discovery",
            "description": "Clarify a small customer request.",
            "target_issue_id": "CR-42",
            "organizations": ["Caesars Entertainment", "MGM Resorts"],
            "verticals": ["Platform", "Table Solutions"],
        },
    )
    assert response.status_code == 200
    project = response.json()["project"]
    assert project["project_type"] == "change_request_discovery"
    assert project["target_issue_id"] == "CR-42"
    assert project["organizations"] == ["Caesars Entertainment", "MGM Resorts"]
    assert project["verticals"] == ["Platform", "Table Solutions"]

    workspace = client.get(f"/api/projects/{project['id']}/workspace")
    assert workspace.status_code == 200
    assert workspace.json()["project"]["project_type"] == "change_request_discovery"


def test_delete_project_cascades_project_content_and_preserves_shared_smes(client):
    unique_sme = client.post(
        "/api/smes",
        json={
            "name": "Delete Unique",
            "whatsapp_phone": "whatsapp:+15551119990",
            "email": "delete.unique@example.com",
            "organization": "Caesars Entertainment",
            "role_mode": "finance",
            "vertical": "Cage Solutions",
            "expertise": "reconciliation and controls",
        },
    ).json()["profile"]
    shared_sme = client.post(
        "/api/smes",
        json={
            "name": "Delete Shared",
            "whatsapp_phone": "whatsapp:+15551119991",
            "email": "delete.shared@example.com",
            "organization": "MGM Resorts",
            "role_mode": "product",
            "vertical": "Platform",
            "expertise": "product intake and prioritization",
        },
    ).json()["profile"]

    project_one = client.post("/api/projects", json={"name": "Delete API Project"}).json()["project"]
    project_two = client.post("/api/projects", json={"name": "Keep API Project"}).json()["project"]

    client.post(f"/api/projects/{project_one['id']}/smes", json={"sme_profile_id": unique_sme["id"]})
    client.post(f"/api/projects/{project_one['id']}/smes", json={"sme_profile_id": shared_sme["id"]})
    client.post(f"/api/projects/{project_two['id']}/smes", json={"sme_profile_id": shared_sme["id"]})
    client.post("/api/sessions", json={"project_id": project_one["id"], "title": "Delete API session"})
    client.post(
        f"/api/projects/{project_one['id']}/documents",
        json={"title": "Delete API doc", "source_type": "notes", "content": "Delete me"},
    )
    client.post(
        "/api/knowledge",
        json={"project_id": project_one["id"], "entry_type": "workflow", "title": "Delete API knowledge"},
    )
    artifact = client.post(
        "/api/artifacts",
        json={"project_id": project_one["id"], "artifact_type": "brief", "title": "Delete API artifact"},
    ).json()["artifact"]
    client.post(
        f"/api/artifacts/{artifact['id']}/review-feedback",
        json={
            "reviewer_name": "API tester",
            "business_clarity": 4,
            "completeness": 4,
            "granularity": 4,
            "ambiguity": 4,
            "traceability": 4,
            "delivery_usefulness": 4,
            "qe_automation_readiness": 4,
            "notes": "Delete with project",
        },
    )

    deleted = client.delete(f"/api/projects/{project_one['id']}")

    assert deleted.status_code == 200
    payload = deleted.json()
    assert payload["deleted"] is True
    assert unique_sme["id"] in payload["deleted_smes"]
    assert shared_sme["id"] in payload["retained_smes"]
    assert client.get(f"/api/projects/{project_one['id']}/workspace").status_code == 404
    remaining_project_smes = client.get(f"/api/projects/{project_two['id']}/smes").json()["profiles"]
    assert len(remaining_project_smes) == 1
    assert remaining_project_smes[0]["name"] == "Delete Shared"


def test_session_detail_endpoint_returns_messages(client):
    project_response = client.post("/api/projects", json={"name": "Session Detail API"})
    project_id = project_response.json()["project"]["id"]
    session_response = client.post(
        "/api/sessions",
        json={"project_id": project_id, "title": "Detail Session", "interaction_mode": "async"},
    )
    session_id = session_response.json()["session"]["id"]
    main.session_store.add_session_message(session_id, "user", "First message")

    detail = client.get(f"/api/sessions/{session_id}")
    assert detail.status_code == 200
    assert detail.json()["session"]["title"] == "Detail Session"
    assert detail.json()["session"]["messages"][0]["content"] == "First message"


def test_session_creation_auto_assigns_sme_to_project(client):
    sme_response = client.post(
        "/api/smes",
        json={
            "name": "Jordan Finance",
            "whatsapp_phone": "whatsapp:+15551110002",
            "email": "jordan.finance@example.com",
            "organization": "Boyd Gaming",
            "role_mode": "finance",
            "vertical": "Cage Solutions",
            "expertise": "finance controls and cage balancing",
        },
    )
    sme_id = sme_response.json()["profile"]["id"]
    project_response = client.post("/api/projects", json={"name": "Session Project"})
    project_id = project_response.json()["project"]["id"]

    session_response = client.post(
        "/api/sessions",
        json={
            "project_id": project_id,
            "sme_profile_id": sme_id,
            "title": "Finance discovery",
            "interaction_mode": "facilitated",
        },
    )
    assert session_response.status_code == 200

    project_smes = client.get(f"/api/projects/{project_id}/smes").json()["profiles"]
    assert len(project_smes) == 1
    assert project_smes[0]["name"] == "Jordan Finance"


def test_add_knowledge_entry_with_review_status_and_provenance(client):
    project_response = client.post("/api/projects", json={"name": "Knowledge API Project"})
    project_id = project_response.json()["project"]["id"]
    sme_response = client.post(
        "/api/smes",
        json={
            "name": "Avery Analyst",
            "whatsapp_phone": "whatsapp:+15551110003",
            "email": "avery.analyst@example.com",
            "organization": "Penn Entertainment",
            "role_mode": "analytics",
            "vertical": "Data Strategy and Analytics",
            "expertise": "analytics and reporting latency",
        },
    )
    sme_id = sme_response.json()["profile"]["id"]
    session_response = client.post(
        "/api/sessions",
        json={"project_id": project_id, "title": "Analytics session", "sme_profile_id": sme_id},
    )
    session_id = session_response.json()["session"]["id"]
    document_response = client.post(
        f"/api/projects/{project_id}/documents",
        json={"title": "Report sample", "source_type": "report", "content": "Baseline data"},
    )
    document_id = document_response.json()["document"]["id"]

    response = client.post(
        "/api/knowledge",
        json={
            "project_id": project_id,
            "entry_type": "risk",
            "title": "Reporting latency risk",
            "content": "Need to confirm whether near-real-time reporting is required.",
            "source_session_id": session_id,
            "source_document_id": document_id,
            "source_sme_profile_id": sme_id,
            "review_status": "conflicting",
            "provenance_note": "Raised during analytics review.",
        },
    )

    assert response.status_code == 200
    workspace = client.get(f"/api/projects/{project_id}/workspace").json()
    assert workspace["knowledge"][0]["review_status"] == "conflicting"
    assert workspace["knowledge"][0]["source_document_title"] == "Report sample"


def test_add_knowledge_entry_rejects_cross_project_source_document(client):
    project_one = client.post("/api/projects", json={"name": "Project One"}).json()["project"]
    project_two = client.post("/api/projects", json={"name": "Project Two"}).json()["project"]
    foreign_document = client.post(
        f"/api/projects/{project_two['id']}/documents",
        json={"title": "Foreign source", "source_type": "notes", "content": "Other project source"},
    ).json()["document"]

    response = client.post(
        "/api/knowledge",
        json={
            "project_id": project_one["id"],
            "entry_type": "workflow",
            "title": "Scoped workflow",
            "source_document_id": foreign_document["id"],
        },
    )

    assert response.status_code == 400
    assert "same project" in response.json()["detail"].lower()


def test_save_session_rejects_cross_project_pre_read_artifact(client):
    project_one = client.post("/api/projects", json={"name": "Session Project One"}).json()["project"]
    project_two = client.post("/api/projects", json={"name": "Session Project Two"}).json()["project"]
    foreign_artifact = client.post(
        "/api/artifacts",
        json={"project_id": project_two["id"], "artifact_type": "prd", "title": "Foreign PRD"},
    ).json()["artifact"]

    response = client.post(
        "/api/sessions",
        json={
            "project_id": project_one["id"],
            "title": "Scoped session",
            "pre_read_artifact_id": foreign_artifact["id"],
        },
    )

    assert response.status_code == 400
    assert "same project" in response.json()["detail"].lower()


def test_artifact_refresh_and_review_endpoints(client):
    project_response = client.post(
        "/api/projects",
        json={"name": "Artifact Workflow Project", "description": "Refresh outputs from current knowledge."},
    )
    project_id = project_response.json()["project"]["id"]
    client.post(
        "/api/knowledge",
        json={
            "project_id": project_id,
            "entry_type": "workflow",
            "title": "Current workflow",
            "content": "Operators review alerts before approval.",
        },
    )
    artifact_response = client.post(
        "/api/artifacts",
        json={"project_id": project_id, "artifact_type": "brief", "title": "Product brief draft"},
    )
    artifact_id = artifact_response.json()["artifact"]["id"]

    refreshed = client.post(
        f"/api/artifacts/{artifact_id}/refresh",
        json={"refresh_note": "PM requested an updated brief."},
    )
    assert refreshed.status_code == 200
    refreshed_artifact = refreshed.json()["artifact"]
    assert refreshed_artifact["generation_status"] == "current"
    assert refreshed_artifact["review_status"] == "needs_review"
    assert "Current workflow" in refreshed_artifact["content"]


def test_seeded_end_to_end_project_workflow(client):
    project_response = client.post(
        "/api/projects",
        json={
            "name": "Pilot Regression Project",
            "project_type": "full_discovery",
            "description": "Validate an end-to-end discovery and delivery workflow.",
        },
    )
    assert project_response.status_code == 200
    project_id = project_response.json()["project"]["id"]

    ops_sme = client.post(
        "/api/smes",
        json={
            "name": "Taylor Cage Ops",
            "whatsapp_phone": "whatsapp:+15551110100",
            "email": "taylor.ops@example.com",
            "organization": "Caesars Entertainment",
            "role_mode": "cage_operations",
            "title": "Cage Operations Lead",
            "vertical": "Cage Solutions",
            "expertise": "cashier workflow, approvals, and exception handling",
        },
    )
    analytics_sme = client.post(
        "/api/smes",
        json={
            "name": "Jordan Analytics",
            "whatsapp_phone": "whatsapp:+15551110101",
            "email": "jordan.analytics@example.com",
            "organization": "Caesars Entertainment",
            "role_mode": "analytics",
            "title": "Analytics Manager",
            "vertical": "Data Strategy and Analytics",
            "expertise": "alerting thresholds, reporting latency, and operational dashboards",
        },
    )
    ops_sme_id = ops_sme.json()["profile"]["id"]
    analytics_sme_id = analytics_sme.json()["profile"]["id"]

    client.post(f"/api/projects/{project_id}/smes", json={"sme_profile_id": ops_sme_id, "scope": "cage workflow"})
    client.post(f"/api/projects/{project_id}/smes", json={"sme_profile_id": analytics_sme_id, "scope": "reporting and alerts"})

    async_session = client.post(
        "/api/sessions",
        json={
            "project_id": project_id,
            "sme_profile_id": ops_sme_id,
            "title": "Async cage intake",
            "interaction_mode": "async",
            "status": "paused",
            "topic": "cashier alert handling",
        },
    )
    facilitated_session = client.post(
        "/api/sessions",
        json={
            "project_id": project_id,
            "sme_profile_id": analytics_sme_id,
            "title": "Facilitated analytics review",
            "interaction_mode": "facilitated",
            "status": "submitted",
            "topic": "alert thresholds",
        },
    )
    async_session_id = async_session.json()["session"]["id"]
    facilitated_session_id = facilitated_session.json()["session"]["id"]
    main.session_store.add_session_message(async_session_id, "user", "Cashiers need clear alert visibility before approval.")
    main.session_store.add_session_message(facilitated_session_id, "user", "Analytics wants threshold exceptions logged for review.")

    document_response = client.post(
        f"/api/projects/{project_id}/documents",
        json={
            "title": "Cage SOP",
            "source_type": "sop",
            "content": "Cashiers must review exception alerts before final approval.",
        },
    )
    document_id = document_response.json()["document"]["id"]

    knowledge_payloads = [
        {
            "entry_type": "workflow",
            "title": "Cashier alert review",
            "content": "Cashiers review exception alerts before approving the transaction.",
            "source_session_id": async_session_id,
            "source_document_id": document_id,
            "source_sme_profile_id": ops_sme_id,
        },
        {
            "entry_type": "business_rule",
            "title": "Threshold exception logging",
            "content": "Every threshold override must be logged with approver identity and timestamp.",
            "source_session_id": facilitated_session_id,
            "source_sme_profile_id": analytics_sme_id,
        },
        {
            "entry_type": "constraint",
            "title": "Approval timing",
            "content": "Alert review cannot materially delay cashier throughput during peak periods.",
            "source_document_id": document_id,
        },
        {
            "entry_type": "dependency",
            "title": "Reporting integration",
            "content": "The workflow depends on nightly reporting and alert summaries.",
            "source_session_id": facilitated_session_id,
        },
    ]
    for payload in knowledge_payloads:
        response = client.post("/api/knowledge", json={"project_id": project_id, **payload})
        assert response.status_code == 200

    brief_artifact = client.post(
        "/api/artifacts",
        json={"project_id": project_id, "artifact_type": "brief", "title": "Pilot brief"},
    )
    prd_artifact = client.post(
        "/api/artifacts",
        json={"project_id": project_id, "artifact_type": "prd", "title": "Pilot PRD"},
    )
    brief_id = brief_artifact.json()["artifact"]["id"]
    prd_id = prd_artifact.json()["artifact"]["id"]

    refreshed_brief = client.post(
        f"/api/artifacts/{brief_id}/refresh",
        json={"refresh_note": "Pilot refresh"},
    )
    refreshed_prd = client.post(
        f"/api/artifacts/{prd_id}/refresh",
        json={"refresh_note": "Pilot refresh"},
    )
    assert refreshed_brief.status_code == 200
    assert refreshed_prd.status_code == 200

    decomposition = client.post(
        f"/api/projects/{project_id}/decomposition",
        json={"refresh_note": "Pilot decomposition"},
    )
    testing_package = client.post(
        f"/api/projects/{project_id}/testing-package",
        json={"refresh_note": "Pilot testing package"},
    )
    assert decomposition.status_code == 200
    assert testing_package.status_code == 200

    workspace = client.get(f"/api/projects/{project_id}/workspace")
    assert workspace.status_code == 200
    payload = workspace.json()

    assert payload["project"]["name"] == "Pilot Regression Project"
    assert len(payload["smes"]) == 2
    assert {session["interaction_mode"] for session in payload["sessions"]} == {"async", "facilitated"}
    assert {document["title"] for document in payload["documents"]} == {"Cage SOP"}
    assert len(payload["knowledge"]) >= 4
    artifact_types = {artifact["artifact_type"] for artifact in payload["artifacts"]}
    assert {"brief", "prd", "epics", "epics_stories_ac"} <= artifact_types
    assert "jira_hierarchy_csv" not in artifact_types
    assert {"test_scenarios", "test_cases", "traceability_matrix", "test_gaps"} <= artifact_types


def test_confluence_structural_fixture_workflow(client, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(
        main,
        "settings",
        RuntimeSettings(
            openai_api_key="",
            twilio_auth_token="",
            twilio_account_sid="",
            twilio_account_auth_token="",
            whatsapp_history_limit=18,
            frontend_dist_dir=main.settings.frontend_dist_dir,
            frontend_index_file=main.settings.frontend_index_file,
        ),
    )
    project_response = client.post(
        "/api/projects",
        json={
            "name": "Confluence Fixture Project",
            "description": "Validate Confluence source and output structural readiness.",
        },
    )
    project_id = project_response.json()["project"]["id"]

    confluence_url = "https://example.atlassian.net/wiki/spaces/PM/pages/123456/Pilot+Discovery+Source"
    source_response = client.post(
        f"/api/projects/{project_id}/documents",
        json={
            "title": "Confluence source page",
            "source_type": "confluence_page",
            "content": f"Confluence page URL: {confluence_url}\nSection: Current workflow\nSection: Business rules",
        },
    )
    document_id = source_response.json()["document"]["id"]

    knowledge_entries = [
        {
            "entry_type": "workflow",
            "title": "Customer enrollment workflow",
            "content": "Operators enroll the player before enabling the feature.",
        },
        {
            "entry_type": "business_rule",
            "title": "Eligibility rule",
            "content": "Only enrolled players with active status can proceed.",
        },
        {
            "entry_type": "constraint",
            "title": "Table-side timing",
            "content": "The interaction must not interrupt normal table pace.",
        },
    ]
    for entry in knowledge_entries:
        response = client.post(
            "/api/knowledge",
            json={
                "project_id": project_id,
                "source_document_id": document_id,
                "review_status": "confirmed",
                **entry,
            },
        )
        assert response.status_code == 200

    prd_artifact = client.post(
        "/api/artifacts",
        json={"project_id": project_id, "artifact_type": "prd", "title": "Confluence-ready PRD"},
    )
    artifact_id = prd_artifact.json()["artifact"]["id"]
    refreshed = client.post(
        f"/api/artifacts/{artifact_id}/refresh",
        json={"refresh_note": "Validate Confluence structure"},
    )
    assert refreshed.status_code == 200
    content = refreshed.json()["artifact"]["content"]

    assert "Confluence-ready PRD" not in content
    assert "# Confluence Fixture Project PRD" in content
    assert "## Business Context / Rationale" in content
    assert "## Functional Requirements" in content
    assert "## Configuration" in content
    assert "Customer enrollment workflow" in content
    assert "Eligibility rule" in content

    workspace = client.get(f"/api/projects/{project_id}/workspace").json()
    source_document = workspace["documents"][0]
    assert source_document["source_type"] == "confluence_page"
    assert confluence_url in source_document["content"]
    assert any(entry["source_document_title"] == "Confluence source page" for entry in workspace["knowledge"])


def test_architect_input_session_captures_structured_knowledge_and_developer_prompt(client, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(
        main,
        "settings",
        RuntimeSettings(
            openai_api_key="",
            twilio_auth_token="",
            twilio_account_sid="",
            twilio_account_auth_token="",
            whatsapp_history_limit=18,
            frontend_dist_dir=main.settings.frontend_dist_dir,
            frontend_index_file=main.settings.frontend_index_file,
        ),
    )
    project_response = client.post(
        "/api/projects",
        json={
            "name": "Architect Prompt Project",
            "description": "Turn PRD review into structured architect input and engineering handoff.",
        },
    )
    project_id = project_response.json()["project"]["id"]

    prd_artifact = client.post(
        "/api/artifacts",
        json={"project_id": project_id, "artifact_type": "prd", "title": "PRD draft"},
    ).json()["artifact"]
    client.post(
        f"/api/artifacts/{prd_artifact['id']}/refresh",
        json={"refresh_note": "Initial PRD"},
    )

    architect_session = client.post(
        "/api/sessions",
        json={
            "project_id": project_id,
            "session_type": "architect_input",
            "pre_read_artifact_id": prd_artifact["id"],
            "title": "Architecture input workshop",
            "interaction_mode": "facilitated",
            "participant_role": "architecture",
            "topic": "Architecture input for engineering handoff",
        },
    )
    assert architect_session.status_code == 200
    session_id = architect_session.json()["session"]["id"]

    response_text = (
        "The service must preserve the existing transaction API and event contracts. "
        "Response latency should stay under two seconds for standard approvals. "
        "This depends on the identity service and the nightly reporting feed. "
        "A key risk is partial approval state during retries. "
        "Handle the edge case where a duplicate request arrives after timeout. "
        "Success means engineering can implement without reopening architecture review."
    )
    session_message = client.post(
        f"/api/sessions/{session_id}/messages",
        json={"role": "user", "content": response_text},
    )
    assert session_message.status_code == 200

    workspace = client.get(f"/api/projects/{project_id}/workspace").json()
    architect_entries = [entry for entry in workspace["knowledge"] if entry["source_session_id"] == session_id]
    captured_types = {entry["entry_type"] for entry in architect_entries}
    assert {"functional_requirement", "non_functional_requirement", "dependency", "risk", "edge_case", "success_criterion"} <= captured_types

    prompt_artifact = client.post(
        "/api/artifacts",
        json={"project_id": project_id, "artifact_type": "developer_ready_prompt", "title": "Developer-ready prompt"},
    ).json()["artifact"]
    refreshed = client.post(
        f"/api/artifacts/{prompt_artifact['id']}/refresh",
        json={"refresh_note": "Generate developer handoff"},
    )
    assert refreshed.status_code == 200
    content = refreshed.json()["artifact"]["content"]

    assert "# Architect Prompt Project Developer-Ready Prompt" in content
    assert "## Source Traceability" in content
    assert "PRD pre-read: PRD draft" in content
    assert "Architect input session: Architecture input workshop" in content
    assert "## Functional Requirements" in content
    assert "## Non-Functional Requirements" in content
    assert "## Constraints" in content
    assert "## Dependencies" in content
    assert "## Risks" in content
    assert "## Edge Cases" in content
    assert "## Success Criteria" in content


def test_jira_structural_fixture_workflow(client):
    project_response = client.post(
        "/api/projects",
        json={
            "name": "Jira Fixture Project",
            "project_type": "change_request_discovery",
            "jira_project_key": "PROD",
            "description": "Clarify a small customer request for Jira intake.",
            "target_issue_id": "ABC-123",
        },
    )
    project_id = project_response.json()["project"]["id"]

    entries = [
        {
            "entry_type": "business_objective",
            "title": "Reduce operator rework",
            "content": "Support and customer success want a cleaner intake for a small feature request.",
        },
        {
            "entry_type": "workflow",
            "title": "Change request intake",
            "content": "Support captures the raw request and PM confirms business intent with the operator.",
        },
        {
            "entry_type": "constraint",
            "title": "Existing issue alignment",
            "content": "The output must fit the existing Jira issue without losing business context.",
        },
        {
            "entry_type": "dependency",
            "title": "Customer confirmation",
            "content": "Acceptance criteria depend on clarifying the expected operator workflow.",
        },
        {
            "entry_type": "open_question",
            "title": "Exception path",
            "content": "Need to confirm what happens when the operator skips required context fields.",
        },
    ]
    for entry in entries:
        response = client.post("/api/knowledge", json={"project_id": project_id, **entry})
        assert response.status_code == 200


    artifact_response = client.post(
        "/api/artifacts",
        json={"project_id": project_id, "artifact_type": "brief", "title": "Change request brief"},
    )
    artifact_id = artifact_response.json()["artifact"]["id"]
    refreshed = client.post(
        f"/api/artifacts/{artifact_id}/refresh",
        json={"refresh_note": "Validate Jira intake structure"},
    )
    assert refreshed.status_code == 200
    brief_content = refreshed.json()["artifact"]["content"]
    assert "Project type: change request discovery" in brief_content
    assert "Reduce operator rework" in brief_content or "Change request intake" in brief_content

    decomposition = client.post(
        f"/api/projects/{project_id}/decomposition",
        json={"refresh_note": "Jira fixture decomposition"},
    )
    assert decomposition.status_code == 200
    artifacts = {artifact["artifact_type"]: artifact["content"] for artifact in decomposition.json()["artifacts"]}

    assert "# Jira Fixture Project Epics + Stories + Acceptance Criteria" in artifacts["epics_stories_ac"]
    assert "as a business user, i want change request intake" in artifacts["epics_stories_ac"].lower()
    assert "The system supports change request intake." in artifacts["epics_stories_ac"]
    assert "Existing issue alignment" in artifacts["epics_stories_ac"]
    assert "Exception path" in artifacts["epics_stories_ac"]
    assert "Project Key,Issue Id,Issue Type,Summary,Description,Parent,Acceptance Criteria" in artifacts["jira_hierarchy_csv"]
    assert "PROD,100,Initiative,Jira Fixture Project" in artifacts["jira_hierarchy_csv"]

    workspace = client.get(f"/api/projects/{project_id}/workspace").json()
    assert workspace["project"]["target_issue_id"] == "ABC-123"


def test_project_update_by_id_persists_jira_project_key(client):
    create_response = client.post(
        "/api/projects",
        json={
            "name": "Persist Jira Key Project",
            "description": "Initial project payload.",
        },
    )
    assert create_response.status_code == 200
    created_project = create_response.json()["project"]

    update_response = client.post(
        "/api/projects",
        json={
            "id": created_project["id"],
            "name": "Persist Jira Key Project",
            "jira_project_key": "EA",
            "description": "Updated project payload.",
        },
    )
    assert update_response.status_code == 200
    updated_project = update_response.json()["project"]
    assert updated_project["jira_project_key"] == "EA"

    workspace_response = client.get(f"/api/projects/{created_project['id']}/workspace")
    assert workspace_response.status_code == 200
    assert workspace_response.json()["project"]["jira_project_key"] == "EA"


def test_create_jira_issues_from_csv_artifact_route(client, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(main, "JIRA_BASE_URL", "https://jira.example.test")
    monkeypatch.setattr(main, "JIRA_EMAIL", "pm@example.com")
    monkeypatch.setattr(main, "JIRA_API_TOKEN", "jira-token")
    async def fake_create_issues_from_jira_hierarchy_csv(**kwargs):
        return {
            "created_count": 2,
            "issues": [
                {"placeholder_id": "100", "issue_key": "PROD-101", "issue_type": "Epic", "summary": "Payments", "issue_url": "https://jira.example.test/browse/PROD-101"},
                {"placeholder_id": "200", "issue_key": "PROD-102", "issue_type": "Story", "summary": "Wallet launch", "issue_url": "https://jira.example.test/browse/PROD-102"},
            ],
        }
    monkeypatch.setattr(main, "create_issues_from_jira_hierarchy_csv", fake_create_issues_from_jira_hierarchy_csv)

    project = client.post(
        "/api/projects",
        json={"name": "Direct Jira Create Project", "jira_project_key": "PROD"},
    ).json()["project"]
    project_id = project["id"]
    client.post(
        "/api/knowledge",
        json={"project_id": project_id, "entry_type": "workflow", "title": "Wallet launch", "content": "Players launch wallet from table tap."},
    )

    decomposition = client.post(
        f"/api/projects/{project_id}/decomposition",
        json={"refresh_note": "Generate Jira hierarchy artifact"},
    ).json()["artifacts"]
    jira_artifact = next(artifact for artifact in decomposition if artifact["artifact_type"] == "jira_hierarchy_csv")

    response = client.post(f"/api/artifacts/{jira_artifact['id']}/create-jira", json={})
    assert response.status_code == 200
    payload = response.json()
    assert payload["created_count"] == 2
    assert payload["issues"][0]["issue_key"] == "PROD-101"


def test_project_context_query_endpoint(client):
    project_response = client.post(
        "/api/projects",
        json={"name": "Context Query Project", "description": "Find discovery context quickly."},
    )
    project_id = project_response.json()["project"]["id"]
    client.post(
        "/api/knowledge",
        json={
            "project_id": project_id,
            "entry_type": "workflow",
            "title": "Cage approval workflow",
            "content": "Cage managers approve exception requests after validation.",
        },
    )
    client.post(
        f"/api/projects/{project_id}/documents",
        json={"title": "SOP", "source_type": "sop", "content": "Approval and escalation guidance"},
    )

    manifest = client.get(f"/api/projects/{project_id}/context/manifest")
    query = client.post(
        f"/api/projects/{project_id}/context/query",
        json={"query": "approval workflow", "limit": 5},
    )

    assert manifest.status_code == 200
    assert "knowledge" in manifest.json()["available_scopes"]
    assert query.status_code == 200
    payload = query.json()
    assert payload["results"]
    assert any(result["scope"] == "knowledge" for result in payload["results"])


def test_project_decomposition_endpoint_generates_downstream_artifacts(client):
    project_response = client.post(
        "/api/projects",
        json={"name": "Decomposition Project", "description": "Turn discovery into delivery artifacts."},
    )
    project_id = project_response.json()["project"]["id"]
    client.post(
        "/api/knowledge",
        json={
            "project_id": project_id,
            "entry_type": "workflow",
            "title": "Approval workflow",
            "content": "Supervisors review requests before approval.",
        },
    )
    client.post(
        "/api/knowledge",
        json={
            "project_id": project_id,
            "entry_type": "constraint",
            "title": "Floor timing",
            "content": "No interruptions during live rounds.",
        },
    )

    response = client.post(
        f"/api/projects/{project_id}/decomposition",
        json={"refresh_note": "PM requested downstream planning outputs."},
    )

    assert response.status_code == 200
    payload = response.json()["artifacts"]
    artifact_types = {artifact["artifact_type"] for artifact in payload}
    assert {"epics", "epics_stories_ac"} <= artifact_types
    assert "jira_hierarchy_csv" not in artifact_types

    workspace = client.get(f"/api/projects/{project_id}/workspace").json()
    stored_types = {artifact["artifact_type"] for artifact in workspace["artifacts"]}
    assert {"epics", "epics_stories_ac"} <= stored_types
    assert "jira_hierarchy_csv" not in stored_types


def test_artifact_review_feedback_endpoints(client):
    project_response = client.post("/api/projects", json={"name": "Artifact Review API"})
    project_id = project_response.json()["project"]["id"]
    artifact_response = client.post(
        "/api/artifacts",
        json={"project_id": project_id, "artifact_type": "prd", "title": "PRD draft"},
    )
    artifact_id = artifact_response.json()["artifact"]["id"]

    initial = client.get(f"/api/artifacts/{artifact_id}/review-feedback")
    assert initial.status_code == 200
    assert "dimensions" in initial.json()["rubric"]
    assert initial.json()["feedback"] is None

    saved = client.post(
        f"/api/artifacts/{artifact_id}/review-feedback",
        json={
            "reviewer_name": "Stakeholder",
            "business_clarity": 4,
            "completeness": 3,
            "granularity": 4,
            "ambiguity": 2,
            "traceability": 5,
            "delivery_usefulness": 4,
            "qe_automation_readiness": 3,
            "notes": "Needs more detailed acceptance criteria.",
        },
    )
    assert saved.status_code == 200
    payload = saved.json()["feedback"]
    assert payload["reviewer_name"] == "Stakeholder"
    assert payload["qe_automation_readiness"] == 3


def test_project_testing_package_endpoint_generates_qe_artifacts(client):
    project_response = client.post(
        "/api/projects",
        json={"name": "Testing Package Project", "description": "Prepare QE automation outputs."},
    )
    project_id = project_response.json()["project"]["id"]
    client.post(
        "/api/knowledge",
        json={
            "project_id": project_id,
            "entry_type": "workflow",
            "title": "Alert review",
            "content": "Operators review alerts before approval.",
        },
    )
    client.post(
        "/api/knowledge",
        json={
            "project_id": project_id,
            "entry_type": "business_rule",
            "title": "Threshold control",
            "content": "Only supervisors can change thresholds.",
        },
    )
    client.post(
        f"/api/projects/{project_id}/decomposition",
        json={"refresh_note": "Prepare decomposition outputs first."},
    )

    response = client.post(
        f"/api/projects/{project_id}/testing-package",
        json={"refresh_note": "PM requested QE-ready outputs."},
    )

    assert response.status_code == 200
    payload = response.json()["artifacts"]
    artifact_types = {artifact["artifact_type"] for artifact in payload}
    assert {"test_scenarios", "test_cases", "traceability_matrix", "test_gaps"} <= artifact_types

    workspace = client.get(f"/api/projects/{project_id}/workspace").json()
    stored_types = {artifact["artifact_type"] for artifact in workspace["artifacts"]}
    assert {"test_scenarios", "test_cases", "traceability_matrix", "test_gaps"} <= stored_types


def test_upsert_sme_requires_core_fields(client):
    assert client.post("/api/smes", json={"name": "", "email": "x@example.com"}).status_code == 400
    assert client.post("/api/smes", json={"name": "Test", "email": "", "organization": "MGM Resorts"}).status_code == 400
    assert client.post("/api/smes", json={"name": "Test", "email": "x@example.com", "organization": ""}).status_code == 400
    assert client.post("/api/smes", json={"name": "Test", "email": "x@example.com", "organization": "MGM Resorts", "vertical": ""}).status_code == 400
    assert client.post("/api/smes", json={"name": "Test", "email": "x@example.com", "organization": "MGM Resorts", "vertical": "Platform", "expertise": ""}).status_code == 400


def test_chat_endpoint_returns_agent_reply(client, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(main.agent, "chat", lambda **_: "Agent reply")
    response = client.post(
        "/api/chat",
        json={
            "api_key": "secret",
            "participant_name": "Jamie",
            "participant_role": "product",
            "messages": [{"role": "user", "content": "Hello"}],
        },
    )
    assert response.status_code == 200
    assert response.json() == {"reply": "Agent reply"}


def test_test_key_success_and_failure(client, monkeypatch: pytest.MonkeyPatch):
    class GoodClient:
        def __init__(self, api_key: str):
            self.models = SimpleNamespace(list=lambda: [])

    monkeypatch.setattr(main, "OpenAI", GoodClient)
    ok_response = client.post("/api/test-key", json={"api_key": "secret"})
    assert ok_response.status_code == 200

    class BadClient:
        def __init__(self, api_key: str):
            self.models = SimpleNamespace(list=self._raise)

        def _raise(self):
            raise RuntimeError("bad key")

    monkeypatch.setattr(main, "OpenAI", BadClient)
    fail_response = client.post("/api/test-key", json={"api_key": "secret"})
    assert fail_response.status_code == 400


def test_test_twilio_success_and_validation(client, monkeypatch: pytest.MonkeyPatch):
    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return {"friendly_name": "Test Account"}

    class FakeAsyncClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return False

        async def get(self, url):
            return FakeResponse()

    monkeypatch.setattr(main.httpx, "AsyncClient", FakeAsyncClient)
    response = client.post("/api/test-twilio", json={"account_sid": "AC123", "auth_token": "token"})
    assert response.status_code == 200
    assert "Test Account" in response.json()["message"]

    missing = client.post("/api/test-twilio", json={"account_sid": "", "auth_token": ""})
    assert missing.status_code == 400


def test_extract_supports_text_and_docx(client, sample_docx_bytes):
    response = client.post(
        "/api/extract",
        files=[
            ("files", ("notes.txt", b"plain text", "text/plain")),
            ("files", ("profile.docx", sample_docx_bytes, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")),
        ],
        data={"api_key": "secret"},
    )
    assert response.status_code == 200
    payload = response.json()["files"]
    assert payload[0]["text"] == "plain text"
    assert "Hello from DOCX" in payload[1]["text"]


def test_extract_audio_requires_api_key(client):
    response = client.post(
        "/api/extract",
        files=[("files", ("audio.mp3", b"abc", "audio/mpeg"))],
        data={"api_key": ""},
    )
    assert response.status_code == 400


def test_extract_audio_success(client, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(main, "transcribe_audio_bytes", lambda **_: "audio transcript")
    response = client.post(
        "/api/extract",
        files=[("files", ("audio.mp3", b"abc", "audio/mpeg"))],
        data={"api_key": "secret"},
    )
    assert response.status_code == 200
    assert response.json()["files"][0]["text"] == "audio transcript"


def test_whatsapp_help_and_commands(client, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(main, "WHATSAPP_OPENAI_API_KEY", "secret")
    monkeypatch.setattr(main, "TWILIO_AUTH_TOKEN", "")

    help_response = client.post(
        "/webhooks/twilio/whatsapp",
        data={"From": "whatsapp:+15551112222", "Body": "help", "NumMedia": "0"},
    )
    assert help_response.status_code == 200
    assert "Useful commands" in help_response.text

    role_response = client.post(
        "/webhooks/twilio/whatsapp",
        data={"From": "whatsapp:+15551112222", "Body": "role: finance", "NumMedia": "0"},
    )
    assert "Role updated to finance" in role_response.text

    topic_response = client.post(
        "/webhooks/twilio/whatsapp",
        data={"From": "whatsapp:+15551112222", "Body": "topic: reconciliation", "NumMedia": "0"},
    )
    assert "reconciliation" in topic_response.text


def test_whatsapp_summary_and_chat_flow(client, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(main, "WHATSAPP_OPENAI_API_KEY", "secret")
    monkeypatch.setattr(main, "TWILIO_AUTH_TOKEN", "")
    monkeypatch.setattr(main.agent, "chat", lambda **_: "Synthesized reply")

    summary_response = client.post(
        "/webhooks/twilio/whatsapp",
        data={"From": "whatsapp:+15553334444", "Body": "summary", "NumMedia": "0"},
    )
    assert summary_response.status_code == 200
    assert "Synthesized reply" in summary_response.text

    message_response = client.post(
        "/webhooks/twilio/whatsapp",
        data={"From": "whatsapp:+15553334444", "Body": "We need better pit visibility", "NumMedia": "0"},
    )
    assert message_response.status_code == 200
    assert "Synthesized reply" in message_response.text


def test_whatsapp_audio_media_flow(client, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(main, "WHATSAPP_OPENAI_API_KEY", "secret")
    monkeypatch.setattr(main, "TWILIO_AUTH_TOKEN", "")
    monkeypatch.setattr(whatsapp, "download_twilio_media", lambda url, **_: b"voice-note")
    monkeypatch.setattr(whatsapp, "transcribe_audio_bytes", lambda **_: "voice note transcript")
    monkeypatch.setattr(main.agent, "chat", lambda **_: "Reply with media context")

    response = client.post(
        "/webhooks/twilio/whatsapp",
        data={
            "From": "whatsapp:+15556667777",
            "Body": "",
            "NumMedia": "1",
            "MediaUrl0": "https://example.com/media",
            "MediaContentType0": "audio/mpeg",
        },
    )
    assert response.status_code == 200
    assert "Reply with media context" in response.text
    exported = client.get("/api/whatsapp/session/whatsapp:+15556667777").json()
    assert "voice note transcript" in exported["session"]["supporting_context"]


def test_whatsapp_requires_openai_key(client, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(main, "WHATSAPP_OPENAI_API_KEY", "")
    monkeypatch.setattr(main, "TWILIO_AUTH_TOKEN", "")
    response = client.post(
        "/webhooks/twilio/whatsapp",
        data={"From": "whatsapp:+15550009999", "Body": "hello", "NumMedia": "0"},
    )
    assert response.status_code == 200
    assert "not configured yet" in response.text


def test_teams_invite_binds_async_session_and_preserves_whatsapp_support(client, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(main, "TEAMS_RELAY_URL", "https://teams-relay.example.test/messages")
    monkeypatch.setattr(main.agent, "chat", lambda **_: "What is the current workflow?")

    async def fake_send_teams_message(**kwargs):
        return {"status": "queued", "message_id": "teams-msg-1", "channel_key": kwargs["channel_key"]}

    monkeypatch.setattr(main, "send_teams_message", fake_send_teams_message)

    sme = client.post(
        "/api/smes",
        json={
            "name": "Taylor Teams",
            "whatsapp_phone": "whatsapp:+15559990000",
            "teams_upn": "taylor@example.com",
            "email": "taylor@example.com",
            "organization": "MGM Resorts",
            "role_mode": "product",
            "vertical": "Platform",
            "expertise": "async discovery",
        },
    ).json()["profile"]
    project = client.post("/api/projects", json={"name": "Teams Invite Project"}).json()["project"]
    session = client.post(
        "/api/sessions",
        json={
            "project_id": project["id"],
            "title": "Async Teams Session",
            "interaction_mode": "async",
            "sme_profile_id": sme["id"],
            "channel_type": "web",
        },
    ).json()["session"]

    response = client.post(f"/api/sessions/{session['id']}/teams/invite", json={"app_base_url": "https://app.example.test"})

    assert response.status_code == 200
    payload = response.json()
    assert payload["session"]["channel_type"] == "teams"
    assert payload["session"]["channel_key"] == "teams:upn:taylor@example.com"
    assert payload["invite"]["message_id"] == "teams-msg-1"
    assert payload["session"]["messages"][0]["content"] == "What is the current workflow?"


def test_teams_webhook_appends_sme_reply_and_sends_next_question(client, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(main, "WHATSAPP_OPENAI_API_KEY", "secret")
    monkeypatch.setattr(main, "TEAMS_RELAY_URL", "https://teams-relay.example.test/messages")
    monkeypatch.setattr(main, "TEAMS_WEBHOOK_SECRET", "teams-secret")
    monkeypatch.setattr(main.agent, "chat", lambda **_: "Can you walk me through the exception path?")

    deliveries: list[dict[str, object]] = []

    async def fake_send_teams_message(**kwargs):
        deliveries.append(kwargs)
        return {"status": "queued", "message_id": "teams-msg-2"}

    monkeypatch.setattr(teams, "send_teams_message", fake_send_teams_message)

    project = client.post("/api/projects", json={"name": "Teams Webhook Project"}).json()["project"]
    sme = client.post(
        "/api/smes",
        json={
            "name": "Jamie Teams",
            "whatsapp_phone": "contact:jamie@example.com",
            "teams_upn": "jamie@example.com",
            "email": "jamie@example.com",
            "organization": "Caesars Entertainment",
            "role_mode": "finance",
            "vertical": "Cage Solutions",
            "expertise": "controls and approvals",
        },
    ).json()["profile"]
    client.post(f"/api/projects/{project['id']}/smes", json={"sme_profile_id": sme["id"], "scope": "Treasury controls"})
    session = client.post(
        "/api/sessions",
        json={
            "project_id": project["id"],
            "title": "Teams Async Session",
            "interaction_mode": "async",
            "channel_type": "teams",
            "channel_key": "teams:upn:jamie@example.com",
            "sme_profile_id": sme["id"],
        },
    ).json()["session"]

    response = client.post(
        "/webhooks/teams/messages",
        json={
            "channel_key": "teams:upn:jamie@example.com",
            "project_id": project["id"],
            "message": "We currently escalate large variances manually.",
            "profile_name": "Jamie Teams",
            "teams_upn": "jamie@example.com",
        },
        headers={"X-Teams-Webhook-Secret": "teams-secret"},
    )

    assert response.status_code == 200
    assert response.json()["reply"] == "Can you walk me through the exception path?"
    detail = client.get(f"/api/sessions/{session['id']}").json()["session"]
    assert detail["messages"][-2]["content"] == "We currently escalate large variances manually."
    assert detail["messages"][-1]["content"] == "Can you walk me through the exception path?"
    assert deliveries[-1]["channel_key"] == "teams:upn:jamie@example.com"
