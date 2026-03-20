from __future__ import annotations

from app.testing import build_testing_package


def test_build_testing_package_generates_qe_outputs():
    workspace = {
        "project": {
            "id": 1,
            "name": "Progressive Refresh",
        },
        "knowledge": [
            {"entry_type": "workflow", "title": "Alert review", "content": "Operators review alerts before approval."},
            {"entry_type": "business_rule", "title": "Threshold control", "content": "Only supervisors can change thresholds."},
            {"entry_type": "constraint", "title": "Live floor timing", "content": "Do not interrupt active rounds."},
            {"entry_type": "assumption", "title": "Acceptance gap", "content": "Need clearer exception handling."},
        ],
        "artifacts": [
            {"artifact_type": "stories", "title": "User stories"},
            {"artifact_type": "acceptance_criteria", "title": "Acceptance criteria"},
        ],
    }

    package = build_testing_package(workspace)

    assert "Test Scenarios" in package["test_scenarios"]
    assert "TC-01" in package["test_cases"]
    assert "Requirement to Test Traceability" in package["traceability_matrix"]
    assert "Acceptance gap" in package["test_gaps"]
