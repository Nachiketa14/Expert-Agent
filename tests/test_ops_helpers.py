from __future__ import annotations

from pathlib import Path

import pytest

from app import cpr
from app.retrieval import project_context_manifest, query_project_context


def test_project_context_query_respects_scopes_and_empty_query():
    workspace = {
        "project": {
            "id": 1,
            "name": "Progressive Refresh",
            "description": "Clarify progressive operator workflow",
            "platform_context": "Perfect Pay platform",
            "project_type": "full_discovery",
            "target_issue_id": "ABC-1",
        },
        "smes": [{"id": 10, "name": "Taylor Ops", "title": "Ops Lead", "team": "Tables", "vertical": "Table Solutions", "expertise": "progressive workflow", "role_mode": "table_games"}],
        "sessions": [{"id": 20, "title": "Async session", "summary": "Discussed progressive alert workflow", "interaction_mode": "async", "status": "in_progress", "sme_name": "Taylor Ops", "sme_role": "table_games"}],
        "knowledge": [{"id": 30, "entry_type": "workflow", "title": "Progressive alert review", "content": "Operators review alert thresholds before approval.", "review_status": "draft", "source_session_title": "Async session", "source_document_title": "", "source_sme_name": "Taylor Ops"}],
        "artifacts": [{"id": 50, "artifact_type": "prd", "title": "PRD", "content": "threshold workflow", "review_status": "draft", "generation_status": "current"}],
        "documents": [{"id": 40, "title": "Ops SOP", "source_type": "sop", "content": "Progressive approvals and escalation steps"}],
    }

    manifest = project_context_manifest(workspace)
    assert manifest["counts"]["artifacts"] == 1

    scoped = query_project_context(workspace, "threshold", scopes=["knowledge", "artifacts"], limit=3)
    assert {result["scope"] for result in scoped["results"]} <= {"knowledge", "artifacts"}

    everything = query_project_context(workspace, "", scopes=[], limit=10)
    assert len(everything["results"]) <= 10


def test_cpr_helpers_and_run(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    rollback_file = tmp_path / "rollback.md"
    monkeypatch.setattr(cpr, "ROLLBACK_FILE", rollback_file)

    calls: list[tuple[str, ...]] = []
    outputs = {
        ("status", "--short"): " M app/main.py",
        ("add", "."): "",
        ("commit", "-m", "CPR checkpoint - coverage"): "",
        ("rev-parse", "--short", "HEAD"): "abc1234",
        ("status", "--short", "rollback.md"): " M rollback.md",
        ("add", "rollback.md"): "",
        ("commit", "--amend", "--no-edit"): "",
        ("branch", "--show-current"): "main",
        ("push", "-u", "origin", "main"): "",
    }

    def fake_run_git(*args: str) -> str:
        calls.append(args)
        return outputs.get(args, "")

    monkeypatch.setattr(cpr, "_run_git", fake_run_git)
    monkeypatch.setattr(cpr, "ROOT", tmp_path)

    noop_status = []

    def fake_noop(*args: str) -> str:
        noop_status.append(args)
        return "" if args == ("status", "--short") else outputs.get(args, "")

    assert "CPR checkpoint - coverage" == cpr._latest_title("coverage", "")
    assert cpr._latest_title("", "Initiative") == "CPR checkpoint - Initiative"

    result = cpr.run_cpr(topic="coverage")
    assert result["status"] == "ok"
    assert "abc1234" in rollback_file.read_text(encoding="utf-8")
    assert ("push", "-u", "origin", "main") in calls

    monkeypatch.setattr(cpr, "_run_git", fake_noop)
    assert cpr.run_cpr(topic="coverage")["status"] == "noop"
