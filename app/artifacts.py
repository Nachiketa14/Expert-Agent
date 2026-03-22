from __future__ import annotations

from collections import defaultdict
import re
from typing import Any


def _render_sections(title: str, items: list[str]) -> str:
    if not items:
        return f"## {title}\n- No captured items yet."
    lines = "\n".join(f"- {item}" for item in items)
    return f"## {title}\n{lines}"


def _render_paragraph(title: str, text: str) -> str:
    value = text.strip()
    if not value:
        value = "No captured detail yet."
    return f"## {title}\n{value}"


def _compact_entry(entry: dict[str, Any]) -> str:
    title = str(entry.get("title", "")).strip()
    content = str(entry.get("content", "")).strip()
    if title and content:
      return f"{title}: {content}"
    return title or content or "Untitled item"


def _source_excerpt(document: dict[str, Any], limit: int = 220) -> str:
    content = str(document.get("content", "")).strip().replace("\n", " ")
    if len(content) > limit:
        content = f"{content[:limit].rstrip()}..."
    title = str(document.get("title", "Untitled source")).strip() or "Untitled source"
    source_type = str(document.get("source_type", "source")).strip() or "source"
    if content:
        return f"{title} ({source_type}): {content}"
    return f"{title} ({source_type})"


def _collect_document_insights(documents: list[dict[str, Any]]) -> list[str]:
    return [_source_excerpt(document) for document in documents[:6]]


def _document_fragments(content: str) -> list[str]:
    raw_parts = re.split(r"(?:\n{2,}|\.\s+|\u2022|\-\s+)", content)
    fragments: list[str] = []
    for part in raw_parts:
        cleaned = " ".join(part.split()).strip()
        if len(cleaned) < 30:
            continue
        fragments.append(cleaned)
    return fragments


def _extract_document_lines(
    documents: list[dict[str, Any]],
    *,
    keywords: list[str],
    fallback_count: int = 3,
    limit: int = 6,
) -> list[str]:
    results: list[str] = []
    lowered_keywords = [keyword.lower() for keyword in keywords]

    for document in documents:
        title = str(document.get("title", "Untitled source")).strip() or "Untitled source"
        content = str(document.get("content", "")).strip()
        if not content:
            continue
        fragments = _document_fragments(content)
        matches = [
            fragment
            for fragment in fragments
            if any(keyword in fragment.lower() for keyword in lowered_keywords)
        ]
        if not matches:
            matches = fragments[:fallback_count]
        for fragment in matches[:fallback_count]:
            clipped = fragment[:220].rstrip()
            if len(fragment) > 220:
                clipped += "..."
            results.append(f"{title}: {clipped}")
            if len(results) >= limit:
                return results
    return results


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

    if artifact_type in {"brief", "product_brief"}:
        sections = [
            f"# {project['name']} Product Brief",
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

    if artifact_type == "executive_summary":
        sections = [
            f"# {project['name']} Executive Summary",
            "",
            "## Initiative summary",
            project["description"] or "No initiative summary captured yet.",
            "",
            _render_sections(
                "Business value",
                [entry["title"] for entry in grouped_knowledge.get("business_objective", [])]
                or [entry["title"] for entry in grouped_knowledge.get("workflow", [])[:3]],
            ),
            "",
            _render_sections(
                "Key considerations",
                [entry["title"] for entry in grouped_knowledge.get("constraint", [])]
                + [entry["title"] for entry in grouped_knowledge.get("dependency", [])],
            ),
            "",
            _render_sections("Supporting evidence", session_lines + source_lines),
        ]
        return "\n".join(sections).strip()

    if artifact_type == "prd":
        problem_lines = (
            [entry["title"] for entry in grouped_knowledge.get("business_objective", [])]
            + _extract_document_lines(
                documents,
                keywords=["problem", "need", "issue", "pain", "context", "request", "scope baseline"],
            )
        )
        business_context_lines = (
            [entry["title"] for entry in grouped_knowledge.get("business_objective", [])]
            + [entry["title"] for entry in grouped_knowledge.get("risk", [])]
            + [entry["title"] for entry in grouped_knowledge.get("assumption", [])]
            + _extract_document_lines(
                documents,
                keywords=["business", "objective", "value", "outcome", "benefit", "why now"],
                fallback_count=2,
            )
        )
        objective_lines = (
            [entry["title"] for entry in grouped_knowledge.get("workflow", [])[:4]]
            + [entry["title"] for entry in grouped_knowledge.get("business_rule", [])[:4]]
            + _extract_document_lines(
                documents,
                keywords=["objective", "goal", "target", "should", "must enable"],
                fallback_count=2,
            )
        )
        persona_lines = []
        if project.get("organizations"):
            persona_lines.append(f"Primary organizations: {', '.join(project['organizations'])}")
        if project.get("verticals"):
            persona_lines.append(f"Primary vertical: {', '.join(project['verticals'])}")
        persona_lines.extend(
            [
                f"{session['participant_name'] or session['title']}: {session['participant_role'] or session['interaction_mode']}"
                for session in sessions[:5]
            ]
        )
        persona_lines.extend(
            _extract_document_lines(
                documents,
                keywords=["user", "operator", "cage", "dealer", "supervisor", "surveillance", "admin", "analyst"],
                fallback_count=1,
                limit=5,
            )
        )
        success_metric_lines = [
            _compact_entry(entry)
            for entry in grouped_knowledge.get("business_rule", [])[:5]
            + grouped_knowledge.get("constraint", [])[:5]
        ] + _extract_document_lines(
            documents,
            keywords=["metric", "success", "measure", "report", "visibility", "audit", "tracking"],
            fallback_count=2,
        )
        configuration_lines = [
            _compact_entry(entry)
            for entry in grouped_knowledge.get("constraint", [])
            + grouped_knowledge.get("dependency", [])
            + grouped_knowledge.get("assumption", [])
        ] + _extract_document_lines(
            documents,
            keywords=["configuration", "setting", "property", "template", "permission", "role", "metadata"],
            fallback_count=2,
        )
        functional_requirement_lines = [
            _compact_entry(entry)
            for entry in grouped_knowledge.get("workflow", [])
            + grouped_knowledge.get("business_rule", [])
        ] + _extract_document_lines(
            documents,
            keywords=["workflow", "screen", "module", "display", "action", "transaction", "process", "integration"],
            fallback_count=3,
            limit=8,
        )
        reporting_lines = _collect_document_insights(
            [document for document in documents if document.get("source_type") in {"confluence", "upload", "transcript", "notes"}]
        )
        question_lines = [
            _compact_entry(entry)
            for entry in grouped_knowledge.get("open_question", [])
            + grouped_knowledge.get("conflict", [])
        ] + _extract_document_lines(
            documents,
            keywords=["question", "open", "unknown", "tbd", "decision", "follow-up"],
            fallback_count=1,
        )
        sections = [
            f"# {project['name']} PRD",
            "",
            _render_paragraph("Business Context / Rationale", project["description"] or ""),
            "",
            _render_sections("Problem Statement", problem_lines),
            "",
            _render_sections("Objective", objective_lines),
            "",
            _render_sections("User Persona", persona_lines),
            "",
            _render_sections("Success Metrics", success_metric_lines),
            "",
            _render_sections("Configuration", configuration_lines),
            "",
            _render_sections("Functional Requirements", functional_requirement_lines),
            "",
            _render_sections("BI Application / Reports", reporting_lines),
            "",
            _render_sections(
                "Impact on Other Features",
                [_compact_entry(entry) for entry in grouped_knowledge.get("dependency", [])],
            ),
            "",
            _render_sections(
                "Future Scope",
                [_compact_entry(entry) for entry in grouped_knowledge.get("workflow", [])[5:10]],
            ),
            "",
            _render_sections("Notes for QA", session_lines + _collect_document_insights(documents[:3])),
            "",
            _render_sections("Questions", question_lines),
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

    if artifact_type == "confluence_page":
        sections = [
            f"# {project['name']} Confluence Page Draft",
            "",
            "## Summary",
            project["description"] or "No summary captured yet.",
            "",
            _render_sections(
                "Workflows",
                [f"{entry['title']}: {entry['content']}".strip(": ") for entry in grouped_knowledge.get("workflow", [])],
            ),
            "",
            _render_sections(
                "Business rules and constraints",
                [f"{entry['title']}: {entry['content']}".strip(": ")
                 for entry in grouped_knowledge.get("business_rule", []) + grouped_knowledge.get("constraint", [])],
            ),
            "",
            _render_sections("Referenced sources", source_lines),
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
