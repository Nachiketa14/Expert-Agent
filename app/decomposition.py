from __future__ import annotations

from collections import defaultdict
from typing import Any


def _story_slug(title: str, index: int) -> str:
    return f"ST-{index + 1:02d}"


def _entry_line(entry: dict[str, Any]) -> str:
    title = entry.get("title", "").strip()
    content = entry.get("content", "").strip()
    return f"{title}: {content}".strip(": ")


def build_decomposition_package(workspace: dict[str, Any]) -> dict[str, str]:
    project = workspace["project"]
    knowledge = workspace["knowledge"]
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for entry in knowledge:
        grouped[entry["entry_type"]].append(entry)

    workflow_entries = grouped.get("workflow", [])
    rule_entries = grouped.get("business_rule", [])
    constraint_entries = grouped.get("constraint", [])
    dependency_entries = grouped.get("dependency", [])
    assumption_entries = grouped.get("assumption", [])
    question_entries = grouped.get("open_question", []) + grouped.get("conflict", [])

    epic_candidates = workflow_entries + rule_entries
    if not epic_candidates:
        epic_candidates = knowledge[:3]

    epics_lines: list[str] = [f"# {project['name']} Epics", ""]
    for index, entry in enumerate(epic_candidates, start=1):
        epics_lines.append(f"## Epic {index}")
        epics_lines.append(f"Outcome: {entry.get('title', 'Unspecified discovery area')}")
        epics_lines.append(f"Notes: {entry.get('content', 'Add more discovery detail before delivery.')}")
        epics_lines.append("")

    bundle_lines: list[str] = [f"# {project['name']} Epics + Stories + Acceptance Criteria", ""]
    for index, entry in enumerate(epic_candidates):
        story_id = _story_slug(entry.get("title", "story"), index)
        bundle_lines.append(f"## {story_id}")
        bundle_lines.append("### User story")
        bundle_lines.append(f"As a business user, I want {entry.get('title', 'the workflow clarified').lower()} so that operations can execute consistently.")
        if entry.get("content"):
            bundle_lines.append(f"Context: {entry['content']}")
        bundle_lines.append("")
        bundle_lines.append("### Acceptance criteria")
        bundle_lines.append(f"- The system supports {entry.get('title', 'the requested capability').lower()}.")
        linked_constraints = constraint_entries[index:index + 1] + dependency_entries[index:index + 1]
        if linked_constraints:
            for constraint in linked_constraints:
                bundle_lines.append(f"- {_entry_line(constraint)}")
        else:
            bundle_lines.append("- Acceptance detail should be refined with additional SME review.")
        bundle_lines.append("")

    if assumption_entries or question_entries or not workflow_entries or not rule_entries:
        bundle_lines.append("## Follow-up items")
        if assumption_entries:
            bundle_lines.extend(f"- Assumption to validate: {_entry_line(entry)}" for entry in assumption_entries)
        if question_entries:
            bundle_lines.extend(f"- Open question: {_entry_line(entry)}" for entry in question_entries)
        if not workflow_entries:
            bundle_lines.append("- Workflow coverage is thin. Add more operational flow detail before final handoff.")
        if not rule_entries:
            bundle_lines.append("- Business rule coverage is thin. Capture more decision logic before story finalization.")

    return {
        "epics": "\n".join(epics_lines).strip(),
        "epics_stories_ac": "\n".join(bundle_lines).strip(),
    }
