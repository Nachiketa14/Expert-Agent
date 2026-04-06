from __future__ import annotations

from app.session_store import SessionStore


def test_upsert_and_list_smes(tmp_path):
    store = SessionStore(tmp_path / "sessions.db")

    profile = store.upsert_sme(
        persona_key="persona-02-table-supervisor",
        name="Jane Doe",
        whatsapp_phone="whatsapp:+15551234567",
        teams_upn="jane.doe@example.com",
        email="jane@example.com",
        linkedin_content="Jane Doe profile summary from LinkedIn.",
        title="Director",
        organization="MGM Resorts",
        team="Game Studio",
        role_mode="game_designer",
        vertical="Game Studio",
        expertise="Progressives and live table gameplay",
        notes="Strong on operator experience",
    )

    assert profile["name"] == "Jane Doe"
    assert profile["email"] == "jane@example.com"
    assert profile["organization"] == "MGM Resorts"
    assert profile["persona_key"] == "persona-02-table-supervisor"
    assert profile["role_mode"] == "game_designer"
    assert profile["teams_upn"] == "jane.doe@example.com"
    assert "LinkedIn" in profile["linkedin_content"]

    profiles = store.list_smes()
    assert len(profiles) == 1
    assert profiles[0]["whatsapp_phone"] == "whatsapp:+15551234567"
    assert profiles[0]["teams_upn"] == "jane.doe@example.com"


def test_sme_persona_key_round_trips_in_project_membership(tmp_path):
    store = SessionStore(tmp_path / "sessions.db")
    project = store.upsert_project(name="Persona Project")
    profile = store.upsert_sme(
        persona_key="persona-04-cage-supervisor",
        name="Jordan Cage",
        whatsapp_phone="whatsapp:+15550000099",
        email="jordan@example.com",
        organization="MGM Resorts",
        role_mode="finance",
        vertical="Cage Solutions",
        expertise="settlement controls",
    )

    store.assign_sme_to_project(project_id=project["id"], sme_profile_id=profile["id"], scope="Variance approval")

    project_profiles = store.list_project_smes(project["id"])

    assert project_profiles[0]["persona_key"] == "persona-04-cage-supervisor"


def test_session_prefills_from_sme_profile(tmp_path):
    store = SessionStore(tmp_path / "sessions.db")
    store.upsert_sme(
        name="Pat Cage",
        whatsapp_phone="whatsapp:+15550000001",
        title="Treasury Lead",
        team="Cage",
        role_mode="cage_operations",
        vertical="Cage Solutions",
        expertise="Chip movement and fills",
        notes="Knows treasury workflow",
    )

    session = store.get_session("whatsapp:+15550000001")

    assert session["participant_name"] == "Pat Cage"
    assert session["participant_role"] == "cage_operations"
    assert "Treasury Lead" in session["supporting_context"]
    assert "Chip movement and fills" in session["supporting_context"]


def test_recommend_smes_scores_topic_overlap(tmp_path):
    store = SessionStore(tmp_path / "sessions.db")
    store.upsert_sme(
        name="Alex Progressive",
        whatsapp_phone="whatsapp:+15550000002",
        role_mode="game_designer",
        vertical="Game Studio",
        expertise="Progressives, jackpots, side bets",
    )
    store.upsert_sme(
        name="Casey Treasury",
        whatsapp_phone="whatsapp:+15550000003",
        role_mode="cage_operations",
        vertical="Cage Solutions",
        expertise="Treasury and cashier windows",
    )

    results = store.recommend_smes("next progressive jackpot flow for game studio", limit=2)

    assert results
    assert results[0]["name"] == "Alex Progressive"
    assert results[0]["match_score"] > 0


def test_project_scoped_smes_can_participate_in_multiple_projects(tmp_path):
    store = SessionStore(tmp_path / "sessions.db")
    project_one = store.upsert_project(name="Cage Intake")
    project_two = store.upsert_project(name="Progressive Refresh")
    sme = store.upsert_sme(
        name="Taylor Shared SME",
        whatsapp_phone="whatsapp:+15550000010",
        role_mode="finance",
        expertise="controls and reconciliation",
    )

    store.assign_sme_to_project(project_id=project_one["id"], sme_profile_id=sme["id"], scope="Cage controls")
    store.assign_sme_to_project(project_id=project_two["id"], sme_profile_id=sme["id"], scope="Progressive settlement")

    project_one_smes = store.list_project_smes(project_one["id"])
    project_two_smes = store.list_project_smes(project_two["id"])
    memberships = store.list_projects_for_sme(sme["id"])

    assert len(project_one_smes) == 1
    assert len(project_two_smes) == 1
    assert {project["name"] for project in memberships} == {"Cage Intake", "Progressive Refresh"}


def test_project_operating_areas_round_trip(tmp_path):
    store = SessionStore(tmp_path / "sessions.db")

    project = store.upsert_project(
        name="Operating Area Project",
        operating_areas=["Cage & Treasury", "Finance & Accounting"],
        primary_operating_area="Finance & Accounting",
    )

    loaded = store.get_project(project["id"])

    assert loaded is not None
    assert loaded["operating_areas"] == ["Cage & Treasury", "Finance & Accounting"]
    assert loaded["primary_operating_area"] == "Finance & Accounting"


def test_delete_project_removes_project_content_and_only_orphan_smes(tmp_path):
    store = SessionStore(tmp_path / "sessions.db")
    project_one = store.upsert_project(name="Delete Me")
    project_two = store.upsert_project(name="Keep Me")
    unique_sme = store.upsert_sme(
        name="Unique SME",
        whatsapp_phone="whatsapp:+15550000991",
        role_mode="finance",
    )
    shared_sme = store.upsert_sme(
        name="Shared SME",
        whatsapp_phone="whatsapp:+15550000992",
        role_mode="product",
    )

    store.assign_sme_to_project(project_id=project_one["id"], sme_profile_id=unique_sme["id"])
    store.assign_sme_to_project(project_id=project_one["id"], sme_profile_id=shared_sme["id"])
    store.assign_sme_to_project(project_id=project_two["id"], sme_profile_id=shared_sme["id"])

    session = store.upsert_discovery_session(project_id=project_one["id"], title="Delete session")
    store.add_session_message(session["id"], "user", "Delete this content")
    store.add_project_document(project_id=project_one["id"], title="Delete doc", source_type="notes", content="Delete")
    store.add_knowledge_entry(project_id=project_one["id"], entry_type="workflow", title="Delete knowledge")
    artifact = store.add_project_artifact(project_id=project_one["id"], artifact_type="brief", title="Delete artifact")
    store.upsert_artifact_review_feedback(artifact["id"], reviewer_name="Tester", business_clarity=4)

    result = store.delete_project(project_one["id"])

    assert result["deleted"] is True
    assert store.get_project(project_one["id"]) is None
    assert store.project_workspace(project_one["id"]) is None
    assert store.get_sme_by_id(unique_sme["id"]) is None
    assert store.get_sme_by_id(shared_sme["id"]) is not None
    assert store.list_project_smes(project_two["id"])[0]["name"] == "Shared SME"


def test_channel_session_uses_canonical_discovery_session(tmp_path):
    store = SessionStore(tmp_path / "sessions.db")
    project = store.upsert_project(name="Tables Discovery")
    profile = store.upsert_sme(
        name="Morgan Dealer",
        whatsapp_phone="whatsapp:+15550000011",
        role_mode="table_games",
        expertise="dealer workflow",
    )
    store.assign_sme_to_project(project_id=project["id"], sme_profile_id=profile["id"])

    session = store.get_channel_session("whatsapp:+15550000011", project_id=project["id"])
    store.add_session_message(session["id"], "user", "We need better visibility.")
    exported = store.export_session("whatsapp:+15550000011")
    sessions = store.list_discovery_sessions(project["id"])

    assert exported["session"]["id"] == session["id"]
    assert exported["messages"][0]["content"] == "We need better visibility."
    assert sessions[0]["channel_type"] == "whatsapp"
    assert sessions[0]["sme_name"] == "Morgan Dealer"


def test_teams_channel_session_resolves_from_sme_identity(tmp_path):
    store = SessionStore(tmp_path / "sessions.db")
    project = store.upsert_project(name="Teams Discovery")
    profile = store.upsert_sme(
        name="Taylor Teams",
        whatsapp_phone="contact:taylor@example.com",
        teams_upn="taylor@example.com",
        email="taylor@example.com",
        organization="MGM Resorts",
        role_mode="product",
        vertical="Platform",
        expertise="async stakeholder interviews",
    )
    store.assign_sme_to_project(project_id=project["id"], sme_profile_id=profile["id"])

    session = store.get_channel_session("teams:upn:taylor@example.com", channel_type="teams", project_id=project["id"])

    assert session["channel_type"] == "teams"
    assert session["channel_key"] == "teams:upn:taylor@example.com"
    assert session["participant_name"] == "Taylor Teams"
    assert session["sme_profile_id"] == profile["id"]


def test_knowledge_entries_capture_review_status_and_provenance(tmp_path):
    store = SessionStore(tmp_path / "sessions.db")
    project = store.upsert_project(name="Knowledge Project")
    sme = store.upsert_sme(
        name="Jamie SME",
        whatsapp_phone="whatsapp:+15550000012",
        role_mode="product",
    )
    document = store.add_project_document(
        project_id=project["id"],
        title="Workshop Notes",
        source_type="notes",
        content="Documented observations",
    )
    session = store.upsert_discovery_session(
        project_id=project["id"],
        sme_profile_id=sme["id"],
        title="Facilitated session",
        interaction_mode="facilitated",
    )

    entry = store.add_knowledge_entry(
        project_id=project["id"],
        entry_type="open_question",
        title="Outstanding approval path",
        content="Need to confirm who can approve threshold changes.",
        source_session_id=session["id"],
        source_document_id=document["id"],
        source_sme_profile_id=sme["id"],
        review_status="needs_review",
        provenance_note="Captured during PM follow-up.",
    )
    entries = store.list_knowledge_entries(project["id"])

    assert entry["review_status"] == "needs_review"
    assert entries[0]["source_session_title"] == "Facilitated session"
    assert entries[0]["source_document_title"] == "Workshop Notes"
    assert entries[0]["source_sme_name"] == "Jamie SME"
    assert entries[0]["provenance_note"] == "Captured during PM follow-up."


def test_project_type_and_target_issue_are_persisted(tmp_path):
    store = SessionStore(tmp_path / "sessions.db")
    project = store.upsert_project(
        name="Change Request Project",
        project_type="change_request_discovery",
        description="Clarify a smaller customer request.",
        target_issue_id="JIRA-123",
    )
    loaded = store.get_project(project["id"])

    assert loaded is not None
    assert loaded["project_type"] == "change_request_discovery"
    assert loaded["target_issue_id"] == "JIRA-123"


def test_project_artifact_refresh_and_review_fields_are_persisted(tmp_path):
    store = SessionStore(tmp_path / "sessions.db")
    project = store.upsert_project(name="Artifact Controls")
    artifact = store.add_project_artifact(
        project_id=project["id"],
        artifact_type="brief",
        title="Brief draft",
        content="Initial content",
    )

    refreshed = store.update_project_artifact(
        artifact["id"],
        content="Updated from current knowledge model",
        review_status="needs_review",
        generation_status="current",
        refresh_note="PM-triggered refresh",
        mark_generated=True,
    )
    reviewed = store.update_project_artifact(
        artifact["id"],
        review_status="confirmed",
        refresh_note="PM confirmed this output",
    )

    assert refreshed is not None
    assert refreshed["generation_status"] == "current"
    assert refreshed["last_generated_at"] is not None
    assert reviewed is not None
    assert reviewed["review_status"] == "confirmed"
    assert reviewed["refresh_note"] == "PM confirmed this output"


def test_artifact_review_feedback_is_persisted(tmp_path):
    store = SessionStore(tmp_path / "sessions.db")
    project = store.upsert_project(name="Rubric Review Project")
    artifact = store.add_project_artifact(
        project_id=project["id"],
        artifact_type="prd",
        title="PRD draft",
    )

    feedback = store.upsert_artifact_review_feedback(
        artifact["id"],
        reviewer_name="Carolyn",
        business_clarity=4,
        completeness=3,
        granularity=4,
        ambiguity=2,
        traceability=4,
        delivery_usefulness=4,
        qe_automation_readiness=3,
        notes="Needs sharper business rules and clearer acceptance detail.",
    )

    assert feedback is not None
    assert feedback["reviewer_name"] == "Carolyn"
    loaded = store.get_artifact_review_feedback(artifact["id"])
    assert loaded is not None
    assert loaded["ambiguity"] == 2
    assert "business rules" in loaded["notes"]


def test_get_discovery_session_detail_includes_messages(tmp_path):
    store = SessionStore(tmp_path / "sessions.db")
    project = store.upsert_project(name="Session Detail Project")
    session = store.upsert_discovery_session(
        project_id=project["id"],
        title="Async detail session",
        interaction_mode="async",
    )
    store.add_session_message(session["id"], "user", "Initial SME input")
    store.add_session_message(session["id"], "assistant", "Follow-up question")

    detail = store.get_discovery_session_detail(session["id"])

    assert detail is not None
    assert detail["title"] == "Async detail session"
    assert len(detail["messages"]) == 2
    assert detail["messages"][0]["content"] == "Initial SME input"


def test_architect_session_type_and_prd_pre_read_round_trip(tmp_path):
    store = SessionStore(tmp_path / "sessions.db")
    project = store.upsert_project(name="Architect Session Project")
    prd = store.add_project_artifact(
        project_id=project["id"],
        artifact_type="prd",
        title="PRD draft",
        content="PRD content",
    )

    session = store.upsert_discovery_session(
        project_id=project["id"],
        session_type="architect_input",
        pre_read_artifact_id=prd["id"],
        title="Architect input session",
        interaction_mode="facilitated",
        participant_role="architecture",
    )
    detail = store.get_discovery_session_detail(session["id"])
    listed = store.list_discovery_sessions(project["id"])[0]

    assert detail is not None
    assert detail["session_type"] == "architect_input"
    assert detail["pre_read_artifact_id"] == prd["id"]
    assert listed["pre_read_artifact_title"] == "PRD draft"


def test_reset_session_clears_messages_and_defaults(tmp_path):
    store = SessionStore(tmp_path / "sessions.db")
    store.get_session("whatsapp:+15550000004")
    store.update_session(
        "whatsapp:+15550000004",
        participant_name="Reset Me",
        participant_role="finance",
        initiative_name="Cash Audit",
        topic="Reconciliation",
        supporting_context="Some context",
    )
    store.add_message("whatsapp:+15550000004", "user", "Hello")

    store.reset_session("whatsapp:+15550000004")
    exported = store.export_session("whatsapp:+15550000004")

    assert exported["messages"] == []
    assert exported["session"]["participant_name"] == ""
    assert exported["session"]["participant_role"] == "product"
    assert exported["session"]["topic"] == ""
