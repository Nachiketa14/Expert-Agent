from __future__ import annotations

import csv
from io import StringIO

from app.decomposition import build_decomposition_package


def test_build_decomposition_package_generates_expected_sections():
    workspace = {
        "project": {
            "id": 1,
            "name": "Progressive Refresh",
            "jira_project_key": "PROD",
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
    assert "Business case" not in package["epics"]
    assert "ST-01" in package["epics_stories_ac"]
    assert "Only supervisors can change thresholds." in package["epics_stories_ac"] or "Threshold control" in package["epics_stories_ac"]
    assert "Live floor timing" in package["epics_stories_ac"]
    assert "Config ownership" in package["epics_stories_ac"]
    assert "Project Key,Issue Id,Issue Type,Summary,Description,Parent,Acceptance Criteria" in package["jira_hierarchy_csv"]
    assert "PROD,100,Initiative,Progressive Refresh" in package["jira_hierarchy_csv"]
    assert ",Epic,Alert review," in package["jira_hierarchy_csv"]
    assert ",Story,Alert review," in package["jira_hierarchy_csv"]
    assert ",Sub-task," not in package["jira_hierarchy_csv"]
    assert "1. the system supports alert review." in package["epics_stories_ac"].lower()


def test_build_decomposition_package_uses_project_summary_fallback_for_jira_csv():
    workspace = {
        "project": {
            "id": 35,
            "name": "TableTap Mobile Player Solution",
            "jira_project_key": "PROD",
            "description": "Launch a mobile player flow from casino table-game NFC tags. Support branded entry, entitlement checks, and a durable player-to-casino linking journey.",
        },
        "knowledge": [],
        "documents": [],
    }

    package = build_decomposition_package(workspace)

    assert "PROD,100,Initiative,TableTap Mobile Player Solution" in package["jira_hierarchy_csv"]
    assert ",Epic,NFC launch and context resolution," in package["jira_hierarchy_csv"]
    assert ",Story,Launch TableTap from an NFC table position," in package["jira_hierarchy_csv"]
    assert ",Story,NFC launch and context resolution," not in package["jira_hierarchy_csv"]


def test_jira_csv_descriptions_do_not_duplicate_summary():
    workspace = {
        "project": {
            "id": 7,
            "name": "Description Quality",
            "jira_project_key": "PROD",
            "description": "Keep Jira CSV descriptions concise and distinct.",
        },
        "knowledge": [
            {"entry_type": "workflow", "title": "Alert review", "content": "Alert review"},
        ],
        "documents": [],
    }

    package = build_decomposition_package(workspace)

    assert "PROD,200,Epic,Alert review,Alert review" not in package["jira_hierarchy_csv"]
    assert "PROD,300,Story,Alert review,Alert review" not in package["jira_hierarchy_csv"]


def test_jira_csv_leaves_acceptance_criteria_blank_without_evidence_backing():
    workspace = {
        "project": {
            "id": 35,
            "name": "TableTap Mobile Player Solution",
            "jira_project_key": "PROD",
            "description": "TableTap launches from NFC tags at table positions.",
            "platform_context": "- one TableTap identity across casinos\n- server-driven menu rendering and entitlement checks",
        },
        "knowledge": [],
        "sessions": [
            {"title": "Group Discussion", "summary": "Frictionless guest experience", "topic": "CMS and wallet integrations"},
        ],
        "documents": [
            {"title": "Table Tap Mobile Master Brief", "content": "Created by S Moore"},
        ],
    }

    package = build_decomposition_package(workspace)

    assert "#Name?" not in package["jira_hierarchy_csv"]
    assert "Created by S Moore" not in package["jira_hierarchy_csv"]
    assert "CMS and wallet integrations" in package["jira_hierarchy_csv"]
    rows = list(csv.DictReader(StringIO(package["jira_hierarchy_csv"])))
    story_row = next(row for row in rows if row["Issue Type"] == "Story")
    assert story_row["Acceptance Criteria"] == ""
    assert story_row["Summary"] != story_row["Parent"]


def test_build_decomposition_package_decomposes_explicit_source_document_requirements():
    workspace = {
        "project": {
            "id": 51,
            "name": "Source Driven Granularity",
            "jira_project_key": "PROD",
            "description": "Capture detailed requirements directly from source documents.",
        },
        "knowledge": [],
        "documents": [
            {
                "title": "Operator Requirements",
                "content": (
                    "Supervisors must approve threshold changes before they take effect. "
                    "The system should log an audit record for every threshold change. "
                    "When the approval is rejected, the prior threshold must remain active."
                ),
            }
        ],
    }

    package = build_decomposition_package(workspace)

    assert "Supervisors must approve threshold changes before they take effect." in package["epics_stories_ac"]
    assert "The system should log an audit record for every threshold change." in package["epics_stories_ac"]
    assert "When the approval is rejected, the prior threshold must remain active." in package["epics_stories_ac"]
    assert "Source evidence captured from Operator Requirements." in package["epics_stories_ac"]
    rows = list(csv.DictReader(StringIO(package["jira_hierarchy_csv"])))
    story_rows = [row for row in rows if row["Issue Type"] == "Story"]
    assert len(story_rows) >= 3
