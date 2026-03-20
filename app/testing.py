from __future__ import annotations

from collections import defaultdict
from typing import Any


def _line(entry: dict[str, Any]) -> str:
    title = entry.get("title", "").strip()
    content = entry.get("content", "").strip()
    return f"{title}: {content}".strip(": ")


def build_testing_package(workspace: dict[str, Any]) -> dict[str, str]:
    project = workspace["project"]
    knowledge = workspace["knowledge"]
    artifacts = workspace["artifacts"]
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for entry in knowledge:
        grouped[entry["entry_type"]].append(entry)

    workflow_entries = grouped.get("workflow", [])
    rule_entries = grouped.get("business_rule", [])
    constraint_entries = grouped.get("constraint", [])
    dependency_entries = grouped.get("dependency", [])
    question_entries = grouped.get("open_question", []) + grouped.get("conflict", []) + grouped.get("assumption", [])

    story_artifact = next((artifact for artifact in artifacts if artifact["artifact_type"] == "stories"), None)
    acceptance_artifact = next((artifact for artifact in artifacts if artifact["artifact_type"] == "acceptance_criteria"), None)

    base_items = workflow_entries + rule_entries
    if not base_items:
        base_items = knowledge[:3]

    scenario_lines: list[str] = [f"# {project['name']} Test Scenarios", ""]
    case_lines: list[str] = [f"# {project['name']} Test Cases", ""]
    trace_lines: list[str] = [f"# {project['name']} Requirement to Test Traceability", ""]
    gap_lines: list[str] = [f"# {project['name']} Test Readiness Gaps", ""]

    for index, entry in enumerate(base_items, start=1):
        test_id = f"TC-{index:02d}"
        scenario_lines.append(f"## Scenario {index}")
        scenario_lines.append(f"Target behavior: {entry.get('title', 'Unspecified behavior')}")
        scenario_lines.append(f"Expected outcome: {entry.get('content', 'Expected result still needs clarification.')}")
        if constraint_entries[index - 1:index]:
            scenario_lines.append(f"Constraint coverage: {_line(constraint_entries[index - 1])}")
        scenario_lines.append("")

        case_lines.append(f"## {test_id}")
        case_lines.append(f"Precondition: Relevant project setup exists for {entry.get('title', 'this workflow')}.")
        case_lines.append(f"Step 1: Trigger or execute {entry.get('title', 'the target behavior').lower()}.")
        case_lines.append(f"Expected: {entry.get('content', 'The system responds as defined in the requirement.')}")
        if dependency_entries[index - 1:index]:
            case_lines.append(f"Dependency note: {_line(dependency_entries[index - 1])}")
        case_lines.append("")

        trace_lines.append(f"## {test_id}")
        trace_lines.append(f"Requirement source: {entry.get('entry_type', 'knowledge')} - {entry.get('title', 'Unknown source')}")
        trace_lines.append(f"Test objective: Validate {entry.get('title', 'the requirement').lower()}.")
        trace_lines.append("")

    if story_artifact:
        trace_lines.append("## Story source artifact")
        trace_lines.append(story_artifact["title"])
        trace_lines.append("")
    if acceptance_artifact:
        trace_lines.append("## Acceptance criteria source artifact")
        trace_lines.append(acceptance_artifact["title"])
        trace_lines.append("")

    if question_entries:
        gap_lines.append("## Discovery and testability gaps")
        gap_lines.extend(f"- {_line(entry)}" for entry in question_entries)
        gap_lines.append("")
    if not acceptance_artifact:
        gap_lines.append("- Acceptance criteria artifact has not been generated or reviewed yet.")
    if not story_artifact:
        gap_lines.append("- User stories artifact has not been generated or reviewed yet.")
    if not workflow_entries:
        gap_lines.append("- Workflow coverage is too thin for confident automated test generation.")
    if not rule_entries:
        gap_lines.append("- Business rule detail is thin; negative and exception-path automation may be incomplete.")

    return {
        "test_scenarios": "\n".join(scenario_lines).strip(),
        "test_cases": "\n".join(case_lines).strip(),
        "traceability_matrix": "\n".join(trace_lines).strip(),
        "test_gaps": "\n".join(gap_lines).strip(),
    }
