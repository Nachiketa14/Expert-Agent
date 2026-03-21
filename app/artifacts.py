from __future__ import annotations

from collections import defaultdict
from typing import Any


def _render_sections(title: str, items: list[str]) -> str:
    if not items:
        return f"## {title}\n- No captured items yet."
    lines = "\n".join(f"- {item}" for item in items)
    return f"## {title}\n{lines}"


def build_artifact_content(workspace: dict[str, Any], artifact_type: str) -> str:
    project = workspace["project"]
    sessions = workspace["sessions"]
    knowledge = workspace["knowledge"]
    documents = workspace["documents"]

    grouped_knowledge: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for entry in knowledge:
        grouped_knowledge[entry["entry_type"]].append(entry)

    session_lines = [
        f"{session['title']} ({session['interaction_mode']}, {session['status']})"
        for session in sessions[:5]
    ]
    source_lines = [
        f"{document['title']} ({document['source_type']})"
        for document in documents[:5]
    ]

    artifact_type = artifact_type.strip() or "brief"

    if artifact_type == "brief":
        sections = [
            f"# {project['name']} Brief",
            f"Project type: {project['project_type'].replace('_', ' ')}",
            "",
            "## Current focus",
            project["description"] or "No project description captured yet.",
            "",
            _render_sections(
                "Business objectives",
                [entry["title"] for entry in grouped_knowledge.get("business_objective", [])]
                or [entry["title"] for entry in grouped_knowledge.get("workflow", [])[:3]],
            ),
            "",
            _render_sections(
                "Key constraints and dependencies",
                [entry["title"] for entry in grouped_knowledge.get("constraint", [])]
                + [entry["title"] for entry in grouped_knowledge.get("dependency", [])],
            ),
            "",
            _render_sections("Discovery evidence", session_lines + source_lines),
        ]
        return "\n".join(sections).strip()

    if artifact_type == "prd":
        sections = [
            f"# {project['name']} PRD Draft",
            "",
            "## Scope statement",
            project["description"] or "No scope statement captured yet.",
            "",
            _render_sections(
                "Workflows",
                [
                    f"{entry['title']}: {entry['content']}".strip(": ")
                    for entry in grouped_knowledge.get("workflow", [])
                ],
            ),
            "",
            _render_sections(
                "Business rules",
                [
                    f"{entry['title']}: {entry['content']}".strip(": ")
                    for entry in grouped_knowledge.get("business_rule", [])
                ],
            ),
            "",
            _render_sections(
                "Constraints and assumptions",
                [
                    f"{entry['title']}: {entry['content']}".strip(": ")
                    for entry in grouped_knowledge.get("constraint", [])
                    + grouped_knowledge.get("assumption", [])
                ],
            ),
            "",
            _render_sections(
                "Open questions and conflicts",
                [
                    f"{entry['title']}: {entry['content']}".strip(": ")
                    for entry in grouped_knowledge.get("open_question", [])
                    + grouped_knowledge.get("conflict", [])
                ],
            ),
        ]
        return "\n".join(sections).strip()

    if artifact_type == "sow":
        sections = [
            f"# {project['name']} SOW Draft",
            "",
            "## Scope overview",
            project["description"] or "No scope statement captured yet.",
            "",
            _render_sections(
                "Requested scope",
                [entry["title"] for entry in grouped_knowledge.get("workflow", [])]
                + [entry["title"] for entry in grouped_knowledge.get("business_rule", [])],
            ),
            "",
            _render_sections(
                "Constraints and dependencies",
                [entry["title"] for entry in grouped_knowledge.get("constraint", [])]
                + [entry["title"] for entry in grouped_knowledge.get("dependency", [])],
            ),
            "",
            _render_sections("Discovery evidence", session_lines + source_lines),
        ]
        return "\n".join(sections).strip()

    if artifact_type == "discovery_summary":
        sections = [
            f"# {project['name']} Discovery Summary",
            "",
            "## Project summary",
            project["description"] or "No discovery summary captured yet.",
            "",
            _render_sections("Sessions completed", session_lines),
            "",
            _render_sections(
                "Key findings",
                [f"{entry['entry_type']}: {entry['title']}" for entry in knowledge[:8]],
            ),
            "",
            _render_sections("Source materials", source_lines),
        ]
        return "\n".join(sections).strip()

    if artifact_type == "change_request_summary":
        sections = [
            f"# {project['name']} Change Request Summary",
            "",
            "## Business need",
            project["description"] or "No business need captured yet.",
            "",
            "## Target issue",
            project.get("target_issue_id") or "No target issue ID captured.",
            "",
            _render_sections(
                "Requested change",
                [f"{entry['title']}: {entry['content']}".strip(": ") for entry in grouped_knowledge.get("workflow", [])],
            ),
            "",
            _render_sections(
                "Constraints and dependencies",
                [f"{entry['title']}: {entry['content']}".strip(": ")
                 for entry in grouped_knowledge.get("constraint", []) + grouped_knowledge.get("dependency", [])],
            ),
            "",
            _render_sections(
                "Acceptance and open questions",
                [f"{entry['title']}: {entry['content']}".strip(": ")
                 for entry in grouped_knowledge.get("business_rule", []) + grouped_knowledge.get("open_question", [])],
            ),
        ]
        return "\n".join(sections).strip()

    if artifact_type == "epics":
        epic_lines = [
            f"Epic candidate: {entry['title']}"
            for entry in grouped_knowledge.get("workflow", []) + grouped_knowledge.get("business_rule", [])
        ]
        acceptance_lines = [
            f"{entry['title']}: {entry['content']}".strip(": ")
            for entry in grouped_knowledge.get("constraint", []) + grouped_knowledge.get("dependency", [])
        ]
        sections = [
            f"# {project['name']} Epics and Stories",
            "",
            _render_sections("Epic candidates", epic_lines),
            "",
            _render_sections("Acceptance and handoff considerations", acceptance_lines),
            "",
            _render_sections("Discovery inputs used", session_lines + source_lines),
        ]
        return "\n".join(sections).strip()

    sections = [
        f"# {project['name']} {artifact_type.replace('_', ' ').title()}",
        "",
        "## Current knowledge snapshot",
        project["description"] or "No project description captured yet.",
        "",
        _render_sections(
            "Knowledge entries",
            [f"{entry['entry_type']}: {entry['title']}" for entry in knowledge[:10]],
        ),
    ]
    return "\n".join(sections).strip()
