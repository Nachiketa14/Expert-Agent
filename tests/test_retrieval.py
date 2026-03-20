from __future__ import annotations

from app.retrieval import project_context_manifest, query_project_context


def test_query_project_context_returns_project_scoped_matches():
    workspace = {
        "project": {
            "id": 1,
            "name": "Progressive Refresh",
            "description": "Clarify progressive operator workflow",
            "platform_context": "Perfect Pay platform",
            "project_type": "full_discovery",
            "target_issue_id": "",
        },
        "smes": [
            {"id": 10, "name": "Taylor Ops", "title": "Ops Lead", "team": "Tables", "vertical": "Table Solutions", "expertise": "progressive workflow", "role_mode": "table_games"},
        ],
        "sessions": [
            {"id": 20, "title": "Async session", "summary": "Discussed progressive alert workflow", "interaction_mode": "async", "status": "in_progress", "sme_name": "Taylor Ops", "sme_role": "table_games"},
        ],
        "knowledge": [
            {"id": 30, "entry_type": "workflow", "title": "Progressive alert review", "content": "Operators review alert thresholds before approval.", "review_status": "draft", "source_session_title": "Async session", "source_document_title": "", "source_sme_name": "Taylor Ops"},
        ],
        "artifacts": [],
        "documents": [
            {"id": 40, "title": "Ops SOP", "source_type": "sop", "content": "Progressive approvals and escalation steps"},
        ],
    }

    response = query_project_context(workspace, "progressive workflow approval")

    assert response["results"]
    assert response["results"][0]["scope"] in {"knowledge", "sessions", "smes", "documents", "project"}
    assert response["manifest"]["counts"]["knowledge"] == 1


def test_project_context_manifest_lists_available_scopes():
    manifest = project_context_manifest(
        {
            "project": {"id": 1, "name": "Cage Discovery"},
            "smes": [],
            "sessions": [],
            "knowledge": [],
            "artifacts": [],
            "documents": [],
        }
    )

    assert "knowledge" in manifest["available_scopes"]
    assert manifest["counts"]["documents"] == 0
