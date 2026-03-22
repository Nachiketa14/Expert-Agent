from __future__ import annotations

from app.decomposition import build_decomposition_package


def test_build_decomposition_package_generates_expected_sections():
    workspace = {
        "project": {
            "id": 1,
            "name": "Progressive Refresh",
            "description": "Clarify operator workflow and game rules.",
        },
        "knowledge": [
            {"entry_type": "workflow", "title": "Alert review", "content": "Operators review alerts before approval."},
            {"entry_type": "business_rule", "title": "Threshold control", "content": "Only supervisors can change thresholds."},
            {"entry_type": "constraint", "title": "Live floor timing", "content": "Do not interrupt active rounds."},
            {"entry_type": "assumption", "title": "Config ownership", "content": "Operations owns runtime values."},
        ],
    }

    package = build_decomposition_package(workspace)

    assert "Alert review" in package["epics"]
    assert "ST-01" in package["epics_stories_ac"]
    assert "Only supervisors can change thresholds." in package["epics_stories_ac"] or "Threshold control" in package["epics_stories_ac"]
    assert "Live floor timing" in package["epics_stories_ac"]
    assert "Config ownership" in package["epics_stories_ac"]
