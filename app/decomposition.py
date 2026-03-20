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

    story_lines: list[str] = [f"# {project['name']} User Stories", ""]
    acceptance_lines: list[str] = [f"# {project['name']} Acceptance Criteria", ""]
    for index, entry in enumerate(epic_candidates):
        story_id = _story_slug(entry.get("title", "story"), index)
        story_lines.append(f"## {story_id}")
        story_lines.append(f"As a business user, I want {entry.get('title', 'the workflow clarified').lower()} so that operations can execute consistently.")
        if entry.get("content"):
            story_lines.append(f"Context: {entry['content']}")
        story_lines.append("")

        acceptance_lines.append(f"## {story_id}")
        acceptance_lines.append(f"- The system supports {entry.get('title', 'the requested capability').lower()}.")
        linked_constraints = constraint_entries[index:index + 1] + dependency_entries[index:index + 1]
        if linked_constraints:
            for constraint in linked_constraints:
                acceptance_lines.append(f"- {_entry_line(constraint)}")
        else:
            acceptance_lines.append("- Acceptance detail should be refined with additional SME review.")
        acceptance_lines.append("")

    quality_lines: list[str] = [f"# {project['name']} Requirement Quality Flags", ""]
    if assumption_entries:
        quality_lines.append("## Assumptions to validate")
        quality_lines.extend(f"- {_entry_line(entry)}" for entry in assumption_entries)
        quality_lines.append("")
    if question_entries:
        quality_lines.append("## Open questions or conflicts")
        quality_lines.extend(f"- {_entry_line(entry)}" for entry in question_entries)
        quality_lines.append("")
    if not assumption_entries and not question_entries:
        quality_lines.append("- No major requirement gaps were detected from the current knowledge model.")
        quality_lines.append("")
    if not workflow_entries:
        quality_lines.append("- Workflow coverage is thin. Add more operational flow detail before final handoff.")
    if not rule_entries:
        quality_lines.append("- Business rule coverage is thin. Capture more decision logic before story finalization.")

    return {
        "epics": "\n".join(epics_lines).strip(),
        "stories": "\n".join(story_lines).strip(),
        "acceptance_criteria": "\n".join(acceptance_lines).strip(),
        "quality_flags": "\n".join(quality_lines).strip(),
    }
