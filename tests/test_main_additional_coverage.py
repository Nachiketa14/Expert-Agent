from __future__ import annotations

import asyncio
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest
from fastapi import UploadFile
from starlette.datastructures import Headers
from starlette.requests import Request

from app import main
from app.config import RuntimeSettings


def _request(method: str = "POST", path: str = "/api/test") -> Request:
    return Request(
        {
            "type": "http",
            "method": method,
            "path": path,
            "headers": [],
            "query_string": b"",
            "scheme": "http",
            "server": ("testserver", 80),
            "client": ("testclient", 50000),
        }
    )


def test_readable_html_parser_and_fetch_website_source(monkeypatch: pytest.MonkeyPatch):
    html = """
    <html>
      <head>
        <title>Architecture Review Notes</title>
        <style>.ignore { color: red; }</style>
      </head>
      <body>
        <script>console.log("ignore me")</script>
        <section><h1>Overview</h1><p>Capture technical constraints.</p></section>
      </body>
    </html>
    """

    class FakeResponse:
        text = html
        url = "https://example.com/reviews/architecture"

        def raise_for_status(self):
            return None

    class FakeAsyncClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return False

        async def get(self, url, headers):
            assert headers["User-Agent"] == "ExpertAgent/1.0"
            return FakeResponse()

    monkeypatch.setattr(main.httpx, "AsyncClient", FakeAsyncClient)

    source = asyncio.run(main.fetch_website_source(" https://example.com/reviews/architecture "))

    assert source["title"] == "Architecture Review Notes"
    assert source["url"] == "https://example.com/reviews/architecture"
    assert "Capture technical constraints." in source["content"]
    assert "console.log" not in source["content"]


def test_fetch_website_source_rejects_blank_and_unreadable(monkeypatch: pytest.MonkeyPatch):
    with pytest.raises(ValueError, match="Website URL is required"):
        asyncio.run(main.fetch_website_source(" "))

    class EmptyResponse:
        text = "<html><head><title>Empty</title></head><body><script>ignored</script></body></html>"
        url = "https://example.com/empty"

        def raise_for_status(self):
            return None

    class FakeAsyncClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return False

        async def get(self, url, headers):
            return EmptyResponse()

    monkeypatch.setattr(main.httpx, "AsyncClient", FakeAsyncClient)

    with pytest.raises(ValueError, match="could not be converted"):
        asyncio.run(main.fetch_website_source("https://example.com/empty"))


def test_store_and_remove_document_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(main, "UPLOADS_DIR", tmp_path / "uploads")

    upload = UploadFile(
        filename="architecture.txt",
        file=BytesIO(b"structured input"),
        headers=Headers({"content-type": "text/plain"}),
    )

    file_name, mime_type, storage_path = main._store_upload_file(upload)

    assert file_name == "architecture.txt"
    assert mime_type == "text/plain"
    assert Path(storage_path).read_text() == "structured input"

    main._remove_document_file({"storage_path": storage_path})
    assert not Path(storage_path).exists()
    main._remove_document_file(None)
    main._remove_document_file({"storage_path": ""})


def test_async_session_helpers_seed_and_record_question(
    isolated_store, monkeypatch: pytest.MonkeyPatch
):
    project = isolated_store.upsert_project(name="Async Seed Project")
    session = isolated_store.upsert_discovery_session(
        project_id=project["id"],
        title="Async architecture session",
        interaction_mode="async",
        participant_name="Avery Architect",
        supporting_context="Use the PRD as pre-read.",
    )
    workspace = isolated_store.project_workspace(project["id"])
    assert workspace is not None

    monkeypatch.setattr(
        main,
        "settings",
        RuntimeSettings(
            openai_api_key="seed-key",
            twilio_auth_token="",
            twilio_account_sid="",
            twilio_account_auth_token="",
            teams_relay_url="",
            teams_webhook_secret="",
            whatsapp_history_limit=18,
            frontend_dist_dir=main.settings.frontend_dist_dir,
            frontend_index_file=main.settings.frontend_index_file,
        ),
    )
    monkeypatch.setattr(main, "WHATSAPP_OPENAI_API_KEY", "")
    monkeypatch.setattr(main.agent, "chat", lambda **_: "What constraints should engineering preserve?")

    seeded = main._seed_async_session_question(session, workspace, actor_name="PM")

    assert seeded == "What constraints should engineering preserve?"
    assert isolated_store.get_session_messages(session["id"], limit=5)[0]["content"] == seeded
    assert "Use the PRD as pre-read." in main._build_async_session_context(session, workspace)
    assert main._seed_async_session_question(session, workspace, actor_name="PM") == ""


def test_seed_async_session_question_returns_empty_on_failure(
    isolated_store, monkeypatch: pytest.MonkeyPatch
):
    project = isolated_store.upsert_project(name="Async Failure Project")
    session = isolated_store.upsert_discovery_session(project_id=project["id"], title="Failure session")
    workspace = isolated_store.project_workspace(project["id"])
    assert workspace is not None

    monkeypatch.setattr(
        main,
        "settings",
        RuntimeSettings(
            openai_api_key="seed-key",
            twilio_auth_token="",
            twilio_account_sid="",
            twilio_account_auth_token="",
            teams_relay_url="",
            teams_webhook_secret="",
            whatsapp_history_limit=18,
            frontend_dist_dir=main.settings.frontend_dist_dir,
            frontend_index_file=main.settings.frontend_index_file,
        ),
    )

    def raise_chat(**kwargs):
        raise RuntimeError("network issue")

    monkeypatch.setattr(main.agent, "chat", raise_chat)

    assert main._seed_async_session_question(session, workspace) == ""


def test_channel_delivery_helpers_cover_whatsapp_and_teams(monkeypatch: pytest.MonkeyPatch):
    deliveries: list[tuple[str, str]] = []

    async def fake_whatsapp_message(**kwargs):
        deliveries.append(("whatsapp", kwargs["to_number"]))
        return {"status": "queued"}

    async def fake_teams_message(**kwargs):
        deliveries.append(("teams", kwargs["channel_key"]))
        return {"status": "queued"}

    monkeypatch.setattr(main, "TWILIO_ACCOUNT_SID", "AC123")
    monkeypatch.setattr(main, "TWILIO_ACCOUNT_AUTH_TOKEN", "token")
    monkeypatch.setattr(main, "TWILIO_WHATSAPP_FROM", "+15550001111")
    monkeypatch.setattr(main, "TEAMS_RELAY_URL", "https://relay.example.test")
    monkeypatch.setattr(main, "send_whatsapp_message", fake_whatsapp_message)
    monkeypatch.setattr(main, "send_teams_message", fake_teams_message)

    asyncio.run(main._deliver_channel_message({"channel_type": "whatsapp", "channel_key": "whatsapp:+15551112222"}, "Hello"))
    asyncio.run(
        main._deliver_channel_message(
            {"channel_type": "teams", "channel_key": "teams:upn:architect@example.com"},
            "Hello",
            recipient={"teams_upn": "architect@example.com"},
        )
    )
    asyncio.run(main._deliver_channel_message({"channel_type": "", "channel_key": ""}, "Ignored"))

    assert deliveries == [("whatsapp", "whatsapp:+15551112222"), ("teams", "teams:upn:architect@example.com")]
    assert main._resolve_teams_contact({"teams_upn": "Architect@Example.com"}, SimpleNamespace(teams_upn="")) == (
        "teams:upn:architect@example.com",
        {"teams_upn": "architect@example.com"},
    )


def test_artifact_and_jpd_helpers_create_and_update_records(
    isolated_store, monkeypatch: pytest.MonkeyPatch
):
    project = isolated_store.upsert_project(
        name="Change Request Coverage",
        project_type="change_request_discovery",
        description="Clarify downstream engineering handoff.",
        organizations=["MGM Resorts"],
        verticals=["Platform"],
    )
    workspace = isolated_store.project_workspace(project["id"])
    assert workspace is not None

    monkeypatch.setattr(main, "settings", SimpleNamespace(openai_api_key=""))
    fallback_content = main._build_artifact_content("brief", workspace, "")
    fallback_jpd = main._build_jpd_change_description(workspace)
    assert "Change Request Coverage" in fallback_content
    assert "## Customer Value" in fallback_jpd

    monkeypatch.setattr(main, "settings", SimpleNamespace(openai_api_key="model-key"))
    monkeypatch.setattr(main.agent, "synthesize_artifact", lambda **_: "Synthesized artifact")
    monkeypatch.setattr(main.agent, "synthesize_jpd_change_description", lambda **_: "Synthesized JPD")

    assert main._build_artifact_content("brief", workspace, "") == "Synthesized artifact"
    pm_x_file_content = main._build_artifact_content("pm_x_file", workspace, "")
    assert "## PM Completeness Gaps" in pm_x_file_content
    assert "Synthesized artifact" not in pm_x_file_content
    assert main._build_jpd_change_description(workspace) == "Synthesized JPD"

    created = main._upsert_project_artifact_by_type(
        project_id=project["id"],
        workspace=workspace,
        artifact_type="developer_ready_prompt",
        title="Developer prompt",
        content="Initial prompt",
        actor_name="PM",
    )
    refreshed_workspace = isolated_store.project_workspace(project["id"])
    assert refreshed_workspace is not None
    updated = main._upsert_project_artifact_by_type(
        project_id=project["id"],
        workspace=refreshed_workspace,
        artifact_type="developer_ready_prompt",
        title="Developer prompt",
        content="Updated prompt",
        actor_name="PM",
    )

    assert created["content"] == "Initial prompt"
    assert updated["content"] == "Updated prompt"


def test_frontend_asset_guard_allows_safe_assets_only(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    dist_dir = tmp_path / "dist"
    dist_dir.mkdir()
    asset = dist_dir / "assets" / "app.js"
    asset.parent.mkdir()
    asset.write_text("console.log('ok')")
    (dist_dir / "index.html").write_text("<html>frontend</html>")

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
            frontend_index_file=dist_dir / "index.html",
        ),
    )

    assert main.safe_frontend_asset("assets/app.js") == asset
    assert main.safe_frontend_asset("../secrets.txt") is None
    assert main.safe_frontend_asset("") is None


def test_uploaded_document_endpoints_cover_create_update_download_and_delete(
    client, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(main, "UPLOADS_DIR", tmp_path / "uploads")
    monkeypatch.setattr(main, "extract_upload_text", lambda upload: "Extracted upload text")

    project = client.post("/api/projects", json={"name": "Upload Coverage Project"}).json()["project"]
    created = client.post(
        f"/api/projects/{project['id']}/documents/upload",
        files={"file": ("architecture.txt", b"raw upload", "text/plain")},
        data={"source_type": "uploaded_document"},
    )
    assert created.status_code == 200
    document = created.json()["document"]
    assert document["content"] == "Extracted upload text"

    downloaded = client.get(f"/api/documents/{document['id']}/file")
    assert downloaded.status_code == 200
    assert downloaded.content == b"raw upload"

    updated = client.post(
        f"/api/projects/{project['id']}/documents/upload",
        files={"file": ("architecture-v2.txt", b"new upload", "text/plain")},
        data={"document_id": str(document["id"]), "title": "Architect notes v2", "content": "Explicit content"},
    )
    assert updated.status_code == 200
    assert updated.json()["document"]["title"] == "Architect notes v2"
    assert updated.json()["document"]["content"] == "Explicit content"

    deleted = client.delete(f"/api/documents/{document['id']}")
    assert deleted.status_code == 200
    assert client.get(f"/api/documents/{document['id']}/file").status_code == 404


def test_website_and_jira_document_import_endpoints(client, monkeypatch: pytest.MonkeyPatch):
    project = client.post(
        "/api/projects",
        json={"name": "Import Coverage Project", "project_type": "full_discovery"},
    ).json()["project"]

    async def fake_fetch_website_source(url: str):
        return {"title": "Architecture page", "url": url, "content": "Base architecture content"}

    async def fake_fetch_jira_issue_source(**kwargs):
        return {
            "issue_key": "ARCH-42",
            "issue_url": "https://jira.example.test/browse/ARCH-42",
            "title": "Architect issue",
            "content": "Functional requirement: capture constraints",
        }

    monkeypatch.setattr(main, "fetch_website_source", fake_fetch_website_source)
    monkeypatch.setattr(main, "fetch_jira_issue_source", fake_fetch_jira_issue_source)
    monkeypatch.setattr(main, "JIRA_BASE_URL", "https://jira.example.test")
    monkeypatch.setattr(main, "JIRA_EMAIL", "pm@example.com")
    monkeypatch.setattr(main, "JIRA_API_TOKEN", "jira-token")

    website = client.post(
        f"/api/projects/{project['id']}/documents/import-website",
        json={"url": "https://example.com/architecture", "notes": "Attach PM notes"},
    )
    assert website.status_code == 200
    assert "PM notes" in website.json()["document"]["content"]

    jira_import = client.post(
        f"/api/projects/{project['id']}/documents/import-jira",
        json={"issue_values": ["ARCH-42"]},
    )
    assert jira_import.status_code == 200
    assert jira_import.json()["documents"][0]["external_key"] == "ARCH-42"

    refreshed = client.post(
        f"/api/documents/{jira_import.json()['documents'][0]['id']}/refresh-jira",
        json={"issue_values": ["ignored"]},
    )
    assert refreshed.status_code == 200
    assert refreshed.json()["document"]["title"] == "Architect issue"


def test_website_and_jira_import_endpoints_handle_validation_errors(client, monkeypatch: pytest.MonkeyPatch):
    standard_project = client.post(
        "/api/projects",
        json={"name": "Standard Project", "project_type": "change_request_discovery"},
    ).json()["project"]
    full_project = client.post(
        "/api/projects",
        json={"name": "Full Project", "project_type": "full_discovery"},
    ).json()["project"]
    non_jira_document = client.post(
        f"/api/projects/{full_project['id']}/documents",
        json={"title": "Notes", "source_type": "notes", "content": "Manual notes"},
    ).json()["document"]

    async def fail_fetch_website_source(url: str):
        raise ValueError("boom")

    monkeypatch.setattr(main, "fetch_website_source", fail_fetch_website_source)

    website_fail = client.post(
        f"/api/projects/{full_project['id']}/documents/import-website",
        json={"url": "https://example.com/fail"},
    )
    wrong_type = client.post(
        f"/api/projects/{standard_project['id']}/documents/import-jira",
        json={"issue_values": ["ARCH-9"]},
    )
    refresh_fail = client.post(
        f"/api/documents/{non_jira_document['id']}/refresh-jira",
        json={"issue_values": ["ARCH-9"]},
    )

    assert website_fail.status_code == 400
    assert wrong_type.status_code == 400
    assert refresh_fail.status_code == 400


def test_session_interview_message_update_delete_and_whatsapp_invite(client, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(main, "WHATSAPP_OPENAI_API_KEY", "seed-key")
    monkeypatch.setattr(main, "TWILIO_ACCOUNT_SID", "AC123")
    monkeypatch.setattr(main, "TWILIO_ACCOUNT_AUTH_TOKEN", "token")
    monkeypatch.setattr(main, "TWILIO_WHATSAPP_FROM", "+15550001111")

    def fake_chat(**kwargs):
        messages = kwargs["messages"]
        return "What dependency should engineering validate next?" if len(messages) == 1 else "Thanks, noted."

    async def fake_send_whatsapp_message(**kwargs):
        return {"sid": "SM123", "status": "queued"}

    monkeypatch.setattr(main.agent, "chat", fake_chat)
    monkeypatch.setattr(main, "send_whatsapp_message", fake_send_whatsapp_message)

    project = client.post("/api/projects", json={"name": "Session Coverage Project"}).json()["project"]
    prd = client.post(
        "/api/artifacts",
        json={"project_id": project["id"], "artifact_type": "prd", "title": "PRD", "content": "PRD pre-read"},
    ).json()["artifact"]
    sme = client.post(
        "/api/smes",
        json={
            "name": "Jordan Architect",
            "whatsapp_phone": "+15551112222",
            "email": "jordan@example.com",
            "organization": "MGM Resorts",
            "role_mode": "architecture",
            "vertical": "Platform",
            "expertise": "platform architecture",
        },
    ).json()["profile"]
    session = client.post(
        "/api/sessions",
        json={
            "project_id": project["id"],
            "title": "Architect interview",
            "interaction_mode": "async",
            "session_type": "architect_input",
            "participant_role": "architecture",
            "pre_read_artifact_id": prd["id"],
            "sme_profile_id": sme["id"],
        },
    ).json()["session"]

    interviewed = client.post(
        f"/api/sessions/{session['id']}/interview",
        json={"api_key": "secret", "message": "Dependency: use the existing identity service."},
    )
    assert interviewed.status_code == 200
    assert interviewed.json()["reply"] == "What dependency should engineering validate next?"

    added = client.post(
        f"/api/sessions/{session['id']}/messages",
        json={"role": "user", "content": "Risk: latency during live rounds."},
    )
    assert added.status_code == 200

    message_id = added.json()["session"]["messages"][-1]["id"]
    patched = client.patch(
        f"/api/session-messages/{message_id}",
        json={"content": "Risk: latency spikes during live rounds."},
    )
    invited = client.post(
        f"/api/sessions/{session['id']}/whatsapp/invite",
        json={"app_base_url": "https://app.example.test"},
    )
    deleted = client.delete(f"/api/sessions/{session['id']}")

    assert patched.status_code == 200
    assert invited.status_code == 200
    assert invited.json()["invite"]["message_sid"] == "SM123"
    assert invited.json()["session"]["channel_type"] == "whatsapp"
    assert deleted.status_code == 200
    assert client.patch("/api/session-messages/99999", json={"content": "Missing"}).status_code == 404


def test_publish_and_validate_endpoints_cover_confluence_and_jpd(client, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(main, "CONFLUENCE_BASE_URL", "https://wiki.example.test")
    monkeypatch.setattr(main, "CONFLUENCE_EMAIL", "pm@example.com")
    monkeypatch.setattr(main, "CONFLUENCE_API_TOKEN", "conf-token")
    monkeypatch.setattr(main, "JIRA_BASE_URL", "https://jira.example.test")
    monkeypatch.setattr(main, "JIRA_EMAIL", "pm@example.com")
    monkeypatch.setattr(main, "JIRA_API_TOKEN", "jira-token")

    async def fake_publish_artifact(**kwargs):
        return {"page_url": kwargs["page_url"], "status": "updated"}

    async def fake_create_artifact_page(**kwargs):
        return {"page_url": "https://wiki.example.test/pages/generated", "status": "created"}

    async def fake_publish_change_request(**kwargs):
        return {"issue_url": "https://jira.example.test/browse/CR-77", "issue_key": "CR-77", "status": "updated"}

    async def fake_validate_issue_access(**kwargs):
        return {"ok": True, "issue_key": "CR-77"}

    monkeypatch.setattr(main, "publish_artifact_to_confluence", fake_publish_artifact)
    monkeypatch.setattr(main, "create_artifact_page_in_confluence", fake_create_artifact_page)
    monkeypatch.setattr(main, "publish_change_request_to_jira", fake_publish_change_request)
    monkeypatch.setattr(main, "validate_jira_issue_access", fake_validate_issue_access)
    monkeypatch.setattr(main, "extract_confluence_target", lambda url: ("page", "123") if "/pages/" in url else ("space", "SPACE"))
    monkeypatch.setattr(main, "_build_artifact_content", lambda artifact_type, workspace, api_key: f"{artifact_type} content")
    monkeypatch.setattr(main, "_build_jpd_change_description", lambda workspace: "JPD change description")

    project = client.post(
        "/api/projects",
        json={
            "name": "Publish Coverage Project",
            "project_type": "change_request_discovery",
            "target_issue_id": "CR-77",
            "description": "Publish coverage flows.",
        },
    ).json()["project"]
    artifact = client.post(
        "/api/artifacts",
        json={"project_id": project["id"], "artifact_type": "brief", "title": "Brief"},
    ).json()["artifact"]

    target_saved = client.post(
        f"/api/artifacts/{artifact['id']}/target-url",
        json={"target_url": "https://wiki.example.test/spaces/SPACE/overview"},
    )
    confluence_created = client.post(
        f"/api/artifacts/{artifact['id']}/publish/confluence",
        json={"page_url": "https://wiki.example.test/spaces/SPACE/overview"},
    )
    client.post(
        f"/api/artifacts/{artifact['id']}/target-url",
        json={"target_url": "https://wiki.example.test/pages/123"},
    )
    confluence_updated = client.post(
        f"/api/artifacts/{artifact['id']}/publish/confluence",
        json={"page_url": "https://wiki.example.test/spaces/SPACE/overview"},
    )
    validated = client.post(f"/api/projects/{project['id']}/validate/jpd", json={})
    published = client.post(f"/api/projects/{project['id']}/publish/jpd", json={})

    assert target_saved.status_code == 200
    assert confluence_created.status_code == 200
    assert confluence_created.json()["publish_result"]["status"] == "created"
    assert confluence_updated.status_code == 200
    assert confluence_updated.json()["publish_result"]["status"] == "updated"
    assert validated.status_code == 200
    assert published.status_code == 200
    assert published.json()["artifact"]["artifact_type"] == "change_request_summary"


def test_publish_endpoints_translate_upstream_http_errors(client, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(main, "CONFLUENCE_BASE_URL", "https://wiki.example.test")
    monkeypatch.setattr(main, "CONFLUENCE_EMAIL", "pm@example.com")
    monkeypatch.setattr(main, "CONFLUENCE_API_TOKEN", "conf-token")
    monkeypatch.setattr(main, "JIRA_BASE_URL", "https://jira.example.test")
    monkeypatch.setattr(main, "JIRA_EMAIL", "pm@example.com")
    monkeypatch.setattr(main, "JIRA_API_TOKEN", "jira-token")
    monkeypatch.setattr(main, "extract_confluence_target", lambda url: ("page", "123"))
    monkeypatch.setattr(main, "_build_artifact_content", lambda artifact_type, workspace, api_key: "content")

    request = httpx.Request("POST", "https://example.test")
    response = httpx.Response(400, request=request, text="upstream failure")

    async def fail_confluence(**kwargs):
        raise httpx.HTTPStatusError("bad request", request=request, response=response)

    async def fail_validate(**kwargs):
        raise httpx.HTTPStatusError("bad request", request=request, response=response)

    monkeypatch.setattr(main, "publish_artifact_to_confluence", fail_confluence)
    monkeypatch.setattr(main, "validate_jira_issue_access", fail_validate)

    project = client.post(
        "/api/projects",
        json={
            "name": "Publish Error Project",
            "project_type": "change_request_discovery",
            "target_issue_id": "CR-88",
        },
    ).json()["project"]
    artifact = client.post(
        "/api/artifacts",
        json={"project_id": project["id"], "artifact_type": "brief", "title": "Brief"},
    ).json()["artifact"]

    confluence = client.post(
        f"/api/artifacts/{artifact['id']}/publish/confluence",
        json={"page_url": "https://wiki.example.test/pages/123"},
    )
    validation = client.post(f"/api/projects/{project['id']}/validate/jpd", json={})

    assert confluence.status_code == 400
    assert "Confluence publish failed" in confluence.json()["detail"]
    assert validation.status_code == 400
    assert "Jira validation failed" in validation.json()["detail"]
