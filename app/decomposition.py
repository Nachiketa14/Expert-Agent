from __future__ import annotations

from collections import defaultdict
import csv
from io import StringIO
import re
from typing import Any


def _story_slug(title: str, index: int) -> str:
    return f"ST-{index + 1:02d}"


def _entry_line(entry: dict[str, Any]) -> str:
    title = entry.get("title", "").strip()
    content = entry.get("content", "").strip()
    return f"{title}: {content}".strip(": ")


def _story_summary(entry: dict[str, Any]) -> str:
    return entry.get("title", "Clarify workflow").strip() or "Clarify workflow"


def _story_description(entry: dict[str, Any]) -> str:
    fragment = str(entry.get("content", "")).strip()
    normalized = _normalized_text(fragment)
    if normalized:
        if "nfc" in normalized and any(keyword in normalized for keyword in ("table", "seat", "context", "tap", "launch")):
            return "As a player, I want to launch TableTap from an NFC table position so the system can resolve my live table context immediately."
        if any(keyword in normalized for keyword in ("brand", "branding", "menu", "entitlement", "capability rules")):
            return "As a player, I want to see a branded action menu that only shows actions I am entitled to use at that property and moment."
        if any(keyword in normalized for keyword in ("identity", "linking", "loyalty", "club-desk", "cross casinos", "across casinos")):
            return "As a returning player, I want one TableTap identity and a durable property-linking flow so my loyalty context carries correctly across casinos."
        if any(keyword in normalized for keyword in ("wallet", "front money", "drink ordering", "cms", "integration")):
            return "As a player, I want TableTap actions to coordinate with connected casino systems so table-side transactions and services complete end to end."
        if any(keyword in normalized for keyword in ("universal link", "app clip", "app links", "passkeys")):
            return "As a player, I want TableTap to launch reliably across supported channels so entry is frictionless on the device I am using."
    title = _story_summary(entry)
    return f"As a business user, I want {title.lower()} so that operations can execute consistently."


def _story_row_summary(user_story: str, context: str, epic_title: str) -> str:
    normalized_story = " ".join(user_story.split()).strip()
    if normalized_story:
        match = re.search(
            r"I want\s+(.*?)(?:\s+so(?:\s+that)?\s+|$)",
            normalized_story,
            flags=re.IGNORECASE,
        )
        if match:
            candidate = match.group(1).strip(" .")
        else:
            candidate = re.sub(r"^As a .*?,\s*", "", normalized_story, flags=re.IGNORECASE).strip(" .")
        if candidate:
            candidate = re.sub(r"^to\s+", "", candidate, flags=re.IGNORECASE)
            candidate = candidate[:1].upper() + candidate[1:]
            return candidate[:120].rstrip()

    normalized_context = " ".join(context.split()).strip()
    if normalized_context:
        sentence = normalized_context.split(".")[0].strip(" -")
        if sentence:
            sentence = sentence[:1].upper() + sentence[1:]
            return sentence[:120].rstrip()

    return epic_title


def _normalized_text(value: str) -> str:
    return " ".join(value.split()).strip().lower()


def _distinct_description(summary: str, *candidates: str) -> str:
    normalized_summary = _normalized_text(summary)
    lines: list[str] = []
    seen: set[str] = set()
    for candidate in candidates:
        value = candidate.strip()
        normalized = _normalized_text(value)
        if not normalized or normalized == normalized_summary or normalized in seen:
            continue
        seen.add(normalized)
        lines.append(value)
    return "\n".join(lines)


def _acceptance_criteria_for_story(
    entry: dict[str, Any],
    *,
    index: int,
    rule_entries: list[dict[str, Any]],
    constraint_entries: list[dict[str, Any]],
    dependency_entries: list[dict[str, Any]],
    edge_case_entries: list[dict[str, Any]],
    success_entries: list[dict[str, Any]],
) -> list[str]:
    criteria = [
        f"The system supports {_story_summary(entry).lower()}.",
        f"The workflow for {_story_summary(entry).lower()} executes end to end.",
    ]
    if entry.get("content"):
        criteria.append(f"The delivered behavior reflects this scope detail: {entry['content'].strip()}")
    if entry.get("source_title"):
        criteria.append(f"Source evidence captured from {entry['source_title'].strip()}.")

    for source_entries, prefix in (
        (rule_entries[index:index + 1], "Business rule"),
        (constraint_entries[index:index + 1], "Constraint"),
        (dependency_entries[index:index + 1], "Dependency"),
        (edge_case_entries[index:index + 1], "Edge case"),
        (success_entries[index:index + 1], "Success criterion"),
    ):
        for source_entry in source_entries:
            criteria.append(f"{prefix}: {_entry_line(source_entry)}")

    if len(criteria) < 4:
        criteria.append("Validation covers the primary happy path, permissions, and field-level behavior.")
    if len(criteria) < 5:
        criteria.append("Validation covers failure, exception, or retry handling relevant to this workflow.")

    return criteria[:6]


def _to_csv(rows: list[dict[str, str]], fieldnames: list[str]) -> str:
    output = StringIO()
    writer = csv.DictWriter(output, fieldnames=fieldnames, lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({field: row.get(field, "") for field in fieldnames})
    return output.getvalue().strip()


def _subtask_summary(criterion: str) -> str:
    compact = criterion.strip().rstrip(".")
    if len(compact) <= 80:
        return compact
    return f"{compact[:77].rstrip()}..."


def _fallback_entry(title: str, content: str) -> dict[str, str]:
    return {
        "title": title.strip() or "Core delivery flow",
        "content": content.strip(),
        "source_kind": "fallback",
    }


def _is_low_signal_fragment(value: str) -> bool:
    normalized = " ".join(value.split()).strip().lower()
    if not normalized:
        return True
    if len(normalized) < 24:
        return True
    if normalized in {"created by s moore", "#name?", "n/a"}:
        return True
    if normalized.startswith("created by "):
        return True
    if normalized in {"the approved direction is:", "approved direction"}:
        return True
    return False


def _semantic_title(fragment: str) -> str:
    normalized = _normalized_text(fragment)
    if not normalized:
        return "Core delivery flow"
    if "nfc" in normalized and any(keyword in normalized for keyword in ("table", "seat", "context", "tap", "launch")):
        return "NFC launch and context resolution"
    if any(keyword in normalized for keyword in ("brand", "branding", "menu", "entitlement", "capability rules")):
        return "Entitlement-based branded action menu"
    if any(keyword in normalized for keyword in ("identity", "linking", "loyalty", "club-desk", "across casinos")):
        return "Cross-casino identity and loyalty linking"
    if any(keyword in normalized for keyword in ("wallet", "front money", "drink ordering", "cms", "integration")):
        return "External system integrations"
    if any(keyword in normalized for keyword in ("universal link", "app clip", "app links", "passkeys")):
        return "Cross-channel launch and authentication"
    if "server-driven" in normalized:
        return "Server-driven experience orchestration"
    words = re.findall(r"[A-Za-z0-9]+", fragment)
    meaningful = [word for word in words if len(word) > 2][:6]
    if not meaningful:
        return "Core delivery flow"
    return " ".join(word.capitalize() for word in meaningful)


def _requirement_fragments_from_text(value: str) -> list[str]:
    fragments: list[str] = []
    seen: set[str] = set()
    signal_terms = (
        "must",
        "should",
        "shall",
        "required",
        "needs to",
        "need to",
        "only",
        "cannot",
        "can not",
        "if ",
        "when ",
        "unless",
        "except",
        "approval",
        "permission",
        "role",
        "audit",
        "report",
        "workflow",
        "exception",
        "validate",
        "support",
        "allow",
        "prevent",
        "configure",
        "notify",
    )
    for candidate in re.split(r"\n+|(?<=[.!?])\s+", value.replace("\r", "\n")):
        fragment = candidate.strip(" -\t")
        normalized = _normalized_text(fragment)
        if _is_low_signal_fragment(fragment) or len(normalized) < 30:
            continue
        if not any(term in normalized for term in signal_terms):
            continue
        if normalized in seen:
            continue
        seen.add(normalized)
        fragments.append(fragment)
    return fragments[:12]


def _document_requirement_entries(documents: list[dict[str, Any]]) -> list[dict[str, str]]:
    entries: list[dict[str, str]] = []
    seen: set[str] = set()
    for document in documents:
        source_title = str(document.get("title", "")).strip() or "Source document"
        content = str(document.get("content", "")).strip()
        for fragment in _requirement_fragments_from_text(content):
            key = _normalized_text(fragment)
            if key in seen:
                continue
            seen.add(key)
            entries.append(
                {
                    "title": _semantic_title(fragment),
                    "content": fragment,
                    "source_kind": "document_requirement",
                    "source_title": source_title,
                }
            )
    return entries


def _fallback_epic_candidates(project: dict[str, Any], sessions: list[dict[str, Any]], documents: list[dict[str, Any]]) -> list[dict[str, str]]:
    candidates: list[dict[str, str]] = []
    project_summary = str(project.get("description", "")).strip()
    if project_summary:
        summary_parts = [part.strip() for part in re.split(r"(?<=[.!?])\s+|\n+", project_summary) if part.strip()]
        if summary_parts:
            for part in summary_parts[:3]:
                if _is_low_signal_fragment(part):
                    continue
                candidates.append(_fallback_entry(_semantic_title(part), part))

    platform_context = str(project.get("platform_context", "")).strip()
    if platform_context:
        platform_lines = [
            line.strip(" -\t")
            for line in platform_context.splitlines()
            if line.strip()
        ]
        for line in platform_lines[:5]:
            if _is_low_signal_fragment(line):
                continue
            candidates.append(_fallback_entry(_semantic_title(line), line))

    for session in sessions[:4]:
        summary = str(session.get("summary", "")).strip()
        topic = str(session.get("topic", "")).strip()
        title = str(session.get("title", "")).strip()
        basis = summary or topic or title
        if not basis or _is_low_signal_fragment(basis):
            continue
        detail = topic if topic and topic != basis else ""
        if not detail:
            detail = title if title and title != basis else ""
        content = detail or basis
        if _is_low_signal_fragment(content):
            continue
        candidates.append(_fallback_entry(_semantic_title(content), content))

    for document in documents[:3]:
        title = str(document.get("title", "")).strip()
        content = str(document.get("content", "")).strip()
        if not title and not content:
            continue
        snippet = " ".join(content.split())
        if len(snippet) > 220:
            snippet = f"{snippet[:217].rstrip()}..."
        if _is_low_signal_fragment(snippet):
            continue
        candidates.append(_fallback_entry(_semantic_title(snippet or title), snippet))

    deduped: list[dict[str, str]] = []
    seen: set[str] = set()
    for candidate in candidates:
        key = f"{candidate['title'].strip().lower()}|{candidate['content'].strip().lower()}"
        if not key.strip("|") or key in seen:
            continue
        seen.add(key)
        deduped.append(candidate)
    return deduped[:5]


def _parse_epics_stories_ac(content: str) -> list[dict[str, Any]]:
    stories: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    section: str | None = None

    for raw_line in content.splitlines():
        line = raw_line.rstrip()
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith("## ST-"):
            if current:
                stories.append(current)
            current = {"story_id": stripped[3:].strip(), "epic": "", "user_story": "", "context": "", "acceptance_criteria": []}
            section = None
            continue
        if current is None:
            continue
        if stripped.startswith("## "):
            break
        if stripped.startswith("Epic:"):
            current["epic"] = stripped.split(":", 1)[1].strip()
            section = None
            continue
        if stripped == "### User story":
            section = "user_story"
            continue
        if stripped == "### Acceptance criteria":
            section = "acceptance_criteria"
            continue
        if stripped.startswith("Context:"):
            current["context"] = stripped.split(":", 1)[1].strip()
            continue
        if section == "user_story":
            current["user_story"] = f"{current['user_story']} {stripped}".strip()
            continue
        if section == "acceptance_criteria":
            match = re.match(r"^\d+\.\s+(.*)$", stripped)
            if match:
                current["acceptance_criteria"].append(match.group(1).strip())
            continue

    if current:
        stories.append(current)
    return [story for story in stories if story.get("epic")]


def _build_jira_rows_from_story_records(
    project: dict[str, Any],
    jira_project_key: str,
    story_records: list[dict[str, Any]],
    *,
    include_acceptance_criteria: bool,
) -> list[dict[str, str]]:
    jira_rows: list[dict[str, str]] = []
    next_issue_id = 100
    initiative_id = str(next_issue_id)
    next_issue_id += 100
    jira_rows.append(
        {
            "Project Key": jira_project_key,
            "Issue Id": initiative_id,
            "Issue Type": "Initiative",
            "Summary": project["name"],
            "Description": project.get("description", "").strip(),
            "Parent": "",
            "Acceptance Criteria": "",
        }
    )

    epic_id_by_title: dict[str, str] = {}
    for story in story_records:
        epic_title = str(story.get("epic", "")).strip()
        user_story = str(story.get("user_story", "")).strip()
        context = str(story.get("context", "")).strip()
        if not epic_title:
            continue
        if _is_low_signal_fragment(context) and _normalized_text(user_story) == _normalized_text(_story_description({"title": epic_title})):
            continue
        if epic_title not in epic_id_by_title:
            epic_id = str(next_issue_id)
            next_issue_id += 100
            epic_id_by_title[epic_title] = epic_id
            jira_rows.append(
                {
                    "Project Key": jira_project_key,
                    "Issue Id": epic_id,
                    "Issue Type": "Epic",
                    "Summary": epic_title,
                    "Description": _distinct_description(epic_title, context),
                    "Parent": initiative_id,
                    "Acceptance Criteria": "",
                }
            )

        jira_rows.append(
            {
                "Project Key": jira_project_key,
                "Issue Id": str(next_issue_id),
                "Issue Type": "Story",
                "Summary": _story_row_summary(user_story, context, epic_title),
                "Description": _distinct_description(
                    _story_row_summary(user_story, context, epic_title),
                    user_story,
                    context,
                ),
                "Parent": epic_id_by_title[epic_title],
                "Acceptance Criteria": "\n".join(
                    f"- {criterion}"
                    for criterion in story.get("acceptance_criteria", [])
                    if _is_meaningful_acceptance_criterion(str(criterion))
                ) if include_acceptance_criteria else "",
            }
        )
        next_issue_id += 100

    return jira_rows


def _is_meaningful_acceptance_criterion(criterion: str) -> bool:
    normalized = _normalized_text(criterion)
    if not normalized:
        return False
    generic_prefixes = (
        "the system supports ",
        "the workflow for ",
        "the delivered behavior reflects this scope detail:",
        "validation covers the primary happy path",
        "validation covers failure, exception, or retry handling",
    )
    return not any(normalized.startswith(prefix) for prefix in generic_prefixes)


def build_jira_csv_from_epics_stories_ac(project: dict[str, Any], content: str) -> str:
    jira_project_key = str(project.get("jira_project_key", "")).strip()
    if not jira_project_key:
        return ""
    story_records = _parse_epics_stories_ac(content)
    include_acceptance_criteria = any(
        any(_is_meaningful_acceptance_criterion(str(criterion)) for criterion in story.get("acceptance_criteria", []))
        for story in story_records
    )
    jira_rows = _build_jira_rows_from_story_records(
        project,
        jira_project_key,
        story_records,
        include_acceptance_criteria=include_acceptance_criteria,
    )
    return _to_csv(
        jira_rows,
        ["Project Key", "Issue Id", "Issue Type", "Summary", "Description", "Parent", "Acceptance Criteria"],
    )


def build_decomposition_package(workspace: dict[str, Any]) -> dict[str, str]:
    project = workspace["project"]
    jira_project_key = str(project.get("jira_project_key", "")).strip()
    knowledge = workspace["knowledge"]
    sessions = workspace.get("sessions", [])
    documents = workspace.get("documents", [])
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for entry in knowledge:
        grouped[entry["entry_type"]].append(entry)

    workflow_entries = grouped.get("workflow", [])
    rule_entries = grouped.get("business_rule", [])
    constraint_entries = grouped.get("constraint", [])
    dependency_entries = grouped.get("dependency", [])
    edge_case_entries = grouped.get("edge_case", [])
    success_entries = grouped.get("success_criterion", [])
    assumption_entries = grouped.get("assumption", [])
    question_entries = grouped.get("open_question", []) + grouped.get("conflict", [])
    document_requirement_entries = _document_requirement_entries(documents)

    epic_candidates = workflow_entries + rule_entries + document_requirement_entries
    if not epic_candidates:
        epic_candidates = knowledge[:3]
    if not epic_candidates:
        epic_candidates = _fallback_epic_candidates(project, sessions, documents)

    epics_lines: list[str] = [f"# {project['name']} Epics", ""]
    for index, entry in enumerate(epic_candidates, start=1):
        epics_lines.append(f"## Epic {index}")
        epics_lines.append(f"Title: {entry.get('title', 'Unspecified discovery area')}")
        epics_lines.append(f"Summary: {entry.get('content', 'Add more discovery detail before delivery.')}")
        epics_lines.append("")

    bundle_lines: list[str] = [f"# {project['name']} Epics + Stories + Acceptance Criteria", ""]
    for index, entry in enumerate(epic_candidates):
        story_id = _story_slug(entry.get("title", "story"), index)
        epic_title = _story_summary(entry)
        acceptance_criteria = _acceptance_criteria_for_story(
            entry,
            index=index,
            rule_entries=rule_entries,
            constraint_entries=constraint_entries,
            dependency_entries=dependency_entries,
            edge_case_entries=edge_case_entries,
            success_entries=success_entries,
        )
        bundle_lines.append(f"## {story_id}")
        bundle_lines.append(f"Epic: {epic_title}")
        bundle_lines.append("### User story")
        bundle_lines.append(_story_description(entry))
        if entry.get("content"):
            bundle_lines.append(f"Context: {entry['content']}")
        bundle_lines.append("")
        bundle_lines.append("### Acceptance criteria")
        for criterion_index, criterion in enumerate(acceptance_criteria, start=1):
            bundle_lines.append(f"{criterion_index}. {criterion}")
        bundle_lines.append("")

    if assumption_entries or question_entries or not workflow_entries or not rule_entries or (documents and not document_requirement_entries):
        bundle_lines.append("## Follow-up items")
        if assumption_entries:
            bundle_lines.extend(f"- Assumption to validate: {_entry_line(entry)}" for entry in assumption_entries)
        if question_entries:
            bundle_lines.extend(f"- Open question: {_entry_line(entry)}" for entry in question_entries)
        if not workflow_entries:
            bundle_lines.append("- Workflow coverage is thin. Add more operational flow detail before final handoff.")
        if not rule_entries:
            bundle_lines.append("- Business rule coverage is thin. Capture more decision logic before story finalization.")
        if documents and not document_requirement_entries:
            bundle_lines.append("- Source document requirements were not explicit enough to decompose automatically. Add clearer requirement statements or normalize them into knowledge entries.")

    bundle_text = "\n".join(bundle_lines).strip()
    package = {
        "epics": "\n".join(epics_lines).strip(),
        "epics_stories_ac": bundle_text,
    }
    if jira_project_key:
        package["jira_hierarchy_csv"] = build_jira_csv_from_epics_stories_ac(project, bundle_text)
    return package
