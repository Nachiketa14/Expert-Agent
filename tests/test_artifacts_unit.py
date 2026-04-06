from __future__ import annotations

from types import SimpleNamespace

import pytest

from app.agent import ExpertAgent
from app.artifacts import build_artifact_content


def sample_workspace():
    return {
        "project": {
            "id": 1,
            "name": "Coverage Project",
            "project_type": "full_discovery",
            "description": "Improve approval workflow traceability.",
            "platform_context": "Perfect Pay platform context.",
            "organizations": ["BCLC"],
            "verticals": ["Cage Solutions"],
            "operating_areas": ["Cage & Treasury"],
            "primary_operating_area": "Cage & Treasury",
        },
        "sessions": [
            {
                "id": 11,
                "title": "Product review",
                "interaction_mode": "facilitated",
                "status": "submitted",
                "participant_name": "Jamie",
                "participant_role": "product",
                "summary": "Reviewed operator approval flow",
                "supporting_context": "Baseline context",
            },
            {
                "id": 12,
                "title": "Architecture input workshop",
                "interaction_mode": "facilitated",
                "status": "in_progress",
                "participant_name": "Pat Architect",
                "participant_role": "architecture",
                "session_type": "architect_input",
            },
        ],
        "knowledge": [
            {"id": 21, "entry_type": "business_objective", "title": "Reduce approval rework", "content": "Cut repeated approvals."},
            {"id": 22, "entry_type": "workflow", "title": "Approval workflow", "content": "Operator submits approval request."},
            {"id": 23, "entry_type": "business_rule", "title": "Manager approval", "content": "Manager must approve high-value changes."},
            {"id": 24, "entry_type": "constraint", "title": "Latency constraint", "content": "Response within two seconds."},
            {"id": 25, "entry_type": "dependency", "title": "Identity service", "content": "Relies on identity verification."},
            {"id": 26, "entry_type": "open_question", "title": "Duplicate retry", "content": "Need duplicate handling."},
            {"id": 27, "entry_type": "risk", "title": "Partial approval state", "content": "Retries can create inconsistent state."},
            {"id": 28, "entry_type": "functional_requirement", "title": "Preserve existing API", "content": "Keep transaction contract stable.", "source_session_id": 12},
            {"id": 29, "entry_type": "non_functional_requirement", "title": "Two second response", "content": "Stay under two seconds.", "source_session_id": 12},
            {"id": 30, "entry_type": "edge_case", "title": "Duplicate request", "content": "Handle duplicate request after timeout.", "source_session_id": 12},
            {"id": 31, "entry_type": "success_criterion", "title": "Ready for implementation", "content": "Engineering can build without reopening architecture.", "source_session_id": 12},
        ],
        "documents": [
            {"id": 41, "title": "PRD notes", "source_type": "notes", "content": "Business objective and workflow context. User needs clear approvals and audit."},
            {"id": 42, "title": "SOP", "source_type": "sop", "content": "Configuration and permission details for operator roles."},
        ],
        "artifacts": [
            {"id": 51, "artifact_type": "prd", "title": "PRD draft", "content": "# PRD\nCurrent requirements"},
        ],
    }


@pytest.mark.parametrize(
    "artifact_type, heading",
    [
        ("brief", "# Coverage Project Product Brief"),
        ("product_brief", "# Coverage Project Product Brief"),
        ("executive_summary", "# Coverage Project Executive Summary"),
        ("pm_x_file", "# Coverage Project PM X-File"),
        ("prd", "# Coverage Project PRD"),
        ("developer_ready_prompt", "# Coverage Project Developer-Ready Prompt"),
        ("sow", "# Coverage Project SOW Draft"),
        ("discovery_summary", "# Coverage Project Discovery Summary"),
        ("change_request_summary", "# Coverage Project Change Request Summary"),
        ("confluence_page", "# Coverage Project Confluence Page Draft"),
        ("epics", "# Coverage Project Epics"),
        ("unknown_type", "# Coverage Project Unknown Type"),
    ],
)
def test_build_artifact_content_covers_supported_types(artifact_type: str, heading: str):
    content = build_artifact_content(sample_workspace(), artifact_type)
    assert heading in content


def test_developer_ready_prompt_includes_traceability_sections():
    content = build_artifact_content(sample_workspace(), "developer_ready_prompt")
    assert "PRD pre-read: PRD draft" in content
    assert "Architect input session: Architecture input workshop" in content
    assert "## Functional Requirements" in content
    assert "## Non-Functional Requirements" in content
    assert "## Success Criteria" in content


def test_pm_x_file_surfaces_thin_content_and_source_additions():
    content = build_artifact_content(sample_workspace(), "pm_x_file")

    assert "## PM Completeness Gaps" in content
    assert "Shift and reconciliation flow" in content
    assert "- Knowledge:" in content
    assert "- Questions:" in content
    assert "- Sources:" in content
    assert "Opening/closing checklist or reconciliation worksheet" in content
    assert "## PM Completeness Goal" not in content
    assert "## PM Next Actions" not in content
    assert "## Source Materials To Add" not in content
    assert "## Knowledge Entries To Add" not in content
    assert "## PM Questions To Ask Next" not in content
    assert "## Cross-Cutting Gaps" not in content
    assert "PM should ask next" not in content
    assert "Add to source materials" not in content


def test_agent_synthesis_methods_use_openai(monkeypatch: pytest.MonkeyPatch):
    captured: dict[str, object] = {}

    class FakeResponses:
        def create(self, *, model, input):
            captured["model"] = model
            captured["input"] = input
            return SimpleNamespace(output_text="# Output\n\n## Section\nValue")

    class FakeClient:
        def __init__(self, api_key: str):
            captured["api_key"] = api_key
            self.responses = FakeResponses()

    monkeypatch.setattr("app.agent.OpenAI", FakeClient)

    agent = ExpertAgent(model="gpt-4.1")
    workspace = sample_workspace()
    artifact_output = agent.synthesize_artifact(api_key="secret", artifact_type="developer_ready_prompt", workspace=workspace)
    jpd_output = agent.synthesize_jpd_change_description(api_key="secret", workspace=workspace)

    assert artifact_output.startswith("# Output")
    assert jpd_output.startswith("# Output")
    assert captured["api_key"] == "secret"
    assert captured["model"] == "gpt-4.1"
