from __future__ import annotations

from collections import defaultdict
import re
from typing import Any

from app.decomposition import build_decomposition_package


PM_X_FILE_MODELS: dict[str, list[dict[str, Any]]] = {
    "default": [
        {
            "name": "Business objective and rationale",
            "artifact_areas": ["Executive summary", "Product brief", "PRD business context"],
            "knowledge_types": ["business_objective", "assumption", "risk"],
            "keywords": ["objective", "goal", "value", "benefit", "outcome", "why now", "problem"],
            "recommended_sources": [
                "PM summary of business problem and expected value",
                "Source note that explains why now, who is affected, and what changes if this is not delivered",
            ],
            "pm_questions": [
                "What specific business problem are we solving?",
                "Why does this matter now rather than later?",
            ],
            "knowledge_to_add": [
                "Business objective entry with measurable value",
                "Assumption or risk entry if the rationale still depends on unknowns",
            ],
        },
        {
            "name": "Actors and operating roles",
            "artifact_areas": ["PRD impacted users", "Workflow sections", "Stories and acceptance criteria"],
            "knowledge_types": ["workflow", "business_rule"],
            "keywords": ["user", "operator", "manager", "cashier", "dealer", "supervisor", "admin", "team"],
            "recommended_sources": [
                "Role-based SOP excerpt or SME notes naming the primary actors",
                "Annotated workflow or transcript snippet showing handoffs between roles",
            ],
            "pm_questions": [
                "Who performs each step and who approves exceptions?",
                "Which teams are affected even if they do not use the screen directly?",
            ],
            "knowledge_to_add": [
                "Workflow entry naming the actor and handoff",
                "Business rule entry naming approvals or control ownership",
            ],
        },
        {
            "name": "Core workflow and happy path",
            "artifact_areas": ["PRD workflows", "Epics", "Stories", "QE scenarios"],
            "knowledge_types": ["workflow", "functional_requirement"],
            "keywords": ["workflow", "process", "step", "submit", "approve", "review", "screen", "transaction"],
            "recommended_sources": [
                "Step-by-step workflow notes with start, decision points, and end state",
                "Screenshots or SOP sequence for the current flow",
            ],
            "pm_questions": [
                "What is the exact happy path from start to finish?",
                "Where does the user begin, what decisions occur, and what is the successful end state?",
            ],
            "knowledge_to_add": [
                "Workflow entry per major step or transition",
                "Functional requirement entry for required system behavior in the flow",
            ],
        },
        {
            "name": "Exceptions and edge cases",
            "artifact_areas": ["PRD exceptions", "Acceptance criteria", "QE negative paths"],
            "knowledge_types": ["open_question", "conflict", "edge_case", "risk"],
            "keywords": ["exception", "error", "fail", "retry", "duplicate", "timeout", "override", "cancel"],
            "recommended_sources": [
                "Incident examples or support notes showing failure scenarios",
                "SME notes describing what happens when the normal path breaks",
            ],
            "pm_questions": [
                "What breaks most often or requires manual intervention?",
                "What should happen on retries, duplicates, failures, or overrides?",
            ],
            "knowledge_to_add": [
                "Edge case entries for failure or alternate paths",
                "Open question entries where exception handling is not settled",
            ],
        },
        {
            "name": "Business rules and controls",
            "artifact_areas": ["PRD business rules", "Acceptance criteria", "QE automation checks"],
            "knowledge_types": ["business_rule", "constraint", "compliance_requirement"],
            "keywords": ["must", "rule", "control", "limit", "approval", "threshold", "policy", "audit"],
            "recommended_sources": [
                "Policy or SOP excerpt with explicit rules, thresholds, and approvals",
                "Examples of decision logic the system must enforce",
            ],
            "pm_questions": [
                "Which rules are non-negotiable and which are configurable?",
                "What approvals, thresholds, or controls must the system enforce?",
            ],
            "knowledge_to_add": [
                "Business rule entries for explicit decision logic",
                "Constraint entries for non-negotiable control boundaries",
            ],
        },
        {
            "name": "Configuration and permissions",
            "artifact_areas": ["PRD configuration", "Admin setup guidance", "Role-based behavior"],
            "knowledge_types": ["constraint", "dependency", "assumption"],
            "keywords": ["configuration", "setting", "permission", "role", "template", "metadata", "toggle"],
            "recommended_sources": [
                "Admin/setup notes covering configurable fields, permissions, and ownership",
                "Screenshot or reference page for configuration surfaces",
            ],
            "pm_questions": [
                "What can be configured, by whom, and where?",
                "Which permissions or role boundaries change the behavior?",
            ],
            "knowledge_to_add": [
                "Constraint entries for permission or setup limits",
                "Dependency or assumption entries for admin-owned setup prerequisites",
            ],
        },
        {
            "name": "Dependencies and integrations",
            "artifact_areas": ["PRD dependencies", "Delivery planning", "Risk and rollout sections"],
            "knowledge_types": ["dependency", "constraint", "assumption"],
            "keywords": ["integration", "dependency", "service", "upstream", "downstream", "api", "feed", "data"],
            "recommended_sources": [
                "Architecture notes or interface references for connected systems",
                "Data ownership notes showing which team or system provides required inputs",
            ],
            "pm_questions": [
                "Which systems, teams, or data feeds must be available for this to work?",
                "What breaks if a dependency is missing or late?",
            ],
            "knowledge_to_add": [
                "Dependency entries for upstream and downstream reliance",
                "Risk entries where dependency timing or ownership is unresolved",
            ],
        },
        {
            "name": "Success metrics and reporting",
            "artifact_areas": ["Executive summary value statement", "PRD success metrics", "Reporting and compliance"],
            "knowledge_types": ["success_criterion", "business_objective", "business_rule"],
            "keywords": ["metric", "measure", "report", "dashboard", "success", "visibility", "tracking"],
            "recommended_sources": [
                "Metric definitions or report examples tied to the initiative",
                "PM or SME notes explaining how success will be judged after release",
            ],
            "pm_questions": [
                "How will the PM or customer know this solved the problem?",
                "Which report, metric, or audit signal should improve after delivery?",
            ],
            "knowledge_to_add": [
                "Success criterion entries with observable outcomes",
                "Business rule or objective entries tied to reporting needs",
            ],
        },
    ],
    "cage & treasury": [
        {
            "name": "Cash handling controls",
            "artifact_areas": ["Operational controls", "PRD rules", "QE negative paths"],
            "knowledge_types": ["business_rule", "constraint", "risk"],
            "keywords": ["cash", "chip", "fill", "credit", "drawer", "inventory", "variance", "reconcile"],
            "recommended_sources": [
                "Cage or chip bank SOP with approvals, reconciliation steps, and handoff controls",
                "Examples of fill, credit, or variance handling from live operations",
            ],
            "pm_questions": [
                "Which cash or chip controls cannot be bypassed?",
                "Which approvals or reconciliations protect the operation here?",
            ],
            "knowledge_to_add": [
                "Business rule entries for fill, credit, variance, or approval logic",
                "Risk entries for control failures or reconciliation gaps",
            ],
        },
        {
            "name": "Shift and reconciliation flow",
            "artifact_areas": ["Workflow completeness", "End-of-day logic", "Acceptance criteria"],
            "knowledge_types": ["workflow", "business_rule"],
            "keywords": ["shift", "close", "open", "reconcile", "count", "window", "gaming day"],
            "recommended_sources": [
                "Opening/closing checklist or reconciliation worksheet",
                "SME walkthrough of the gaming-day transition flow",
            ],
            "pm_questions": [
                "What changes at open, close, shift handoff, or gaming-day roll?",
                "What must be reconciled before the flow is considered complete?",
            ],
            "knowledge_to_add": [
                "Workflow entries for open, close, and reconciliation steps",
                "Business rule entries for shift or gaming-day controls",
            ],
        },
    ],
    "table games operations": [
        {
            "name": "Table-side operational flow",
            "artifact_areas": ["Actor workflow clarity", "Stories", "Operational scenarios"],
            "knowledge_types": ["workflow", "business_rule"],
            "keywords": ["table", "dealer", "pit", "rating", "marker", "player", "session"],
            "recommended_sources": [
                "Pit or dealer workflow notes with table-side decisions and escalations",
                "Annotated examples of current table operations or screen usage",
            ],
            "pm_questions": [
                "What happens at the table, in order, during the real operating flow?",
                "Where do dealer, supervisor, or pit roles need different behavior?",
            ],
            "knowledge_to_add": [
                "Workflow entries for table-side steps and handoffs",
                "Business rule entries for role-specific decisions",
            ],
        },
        {
            "name": "Supervisor intervention and approvals",
            "artifact_areas": ["Exception handling", "Approvals", "Controls"],
            "knowledge_types": ["business_rule", "constraint", "risk"],
            "keywords": ["supervisor", "approval", "override", "manual", "dispute", "exception"],
            "recommended_sources": [
                "Supervisor SOP covering intervention points and manual overrides",
                "Examples of exception handling that require pit or floor approval",
            ],
            "pm_questions": [
                "When does a supervisor step in?",
                "What overrides or manual approvals need to be captured explicitly?",
            ],
            "knowledge_to_add": [
                "Business rule entries for intervention triggers",
                "Risk or edge case entries for override paths",
            ],
        },
    ],
    "finance & accounting": [
        {
            "name": "Posting and reconciliation requirements",
            "artifact_areas": ["Financial controls", "Reporting", "Dependencies"],
            "knowledge_types": ["business_rule", "dependency", "constraint"],
            "keywords": ["gl", "posting", "reconcile", "journal", "settlement", "balance", "ledger"],
            "recommended_sources": [
                "Accounting process notes or reconciliation reference material",
                "Examples of expected postings, reports, or month-end controls",
            ],
            "pm_questions": [
                "What must post, reconcile, or balance correctly?",
                "Which reports or financial outputs confirm the change worked?",
            ],
            "knowledge_to_add": [
                "Business rule entries for posting logic",
                "Dependency entries for finance systems or reporting outputs",
            ],
        },
    ],
    "compliance & aml": [
        {
            "name": "Regulatory and audit evidence",
            "artifact_areas": ["Compliance sections", "Controls", "Auditability"],
            "knowledge_types": ["business_rule", "constraint", "risk"],
            "keywords": ["aml", "compliance", "regulatory", "audit", "sar", "ctr", "evidence", "monitor"],
            "recommended_sources": [
                "Compliance policy excerpt or control matrix relevant to the change",
                "Sample audit evidence or reporting expectations for the workflow",
            ],
            "pm_questions": [
                "Which compliance obligations must be evidenced, not just implemented?",
                "What audit trail or reporting proof is required?",
            ],
            "knowledge_to_add": [
                "Constraint entries for regulatory boundaries",
                "Business rule or risk entries for audit evidence requirements",
            ],
        },
    ],
}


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


def _dedupe_lines(items: list[str]) -> list[str]:
    seen: set[str] = set()
    results: list[str] = []
    for item in items:
        normalized = " ".join(str(item).split()).strip()
        if not normalized:
            continue
        key = normalized.lower()
        if key in seen:
            continue
        seen.add(key)
        results.append(normalized)
    return results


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


def _pm_x_file_models(project: dict[str, Any]) -> list[dict[str, Any]]:
    selected: list[dict[str, Any]] = list(PM_X_FILE_MODELS["default"])
    area_keys = list(project.get("operating_areas", []))
    if project.get("primary_operating_area"):
        area_keys.insert(0, project["primary_operating_area"])
    for key in area_keys + list(project.get("verticals", [])):
        normalized = str(key or "").strip().lower()
        if not normalized:
            continue
        selected.extend(PM_X_FILE_MODELS.get(normalized, []))
    deduped: list[dict[str, Any]] = []
    seen: set[str] = set()
    for expectation in selected:
        key = str(expectation.get("name", "")).strip().lower()
        if not key or key in seen:
            continue
        seen.add(key)
        deduped.append(expectation)
    return deduped


def _pm_x_file_impact(expectation_name: str) -> str:
    lowered = expectation_name.lower()
    if "workflow" in lowered:
        return "PRD, decomposition, and QE outputs will stay too generic until the flow is captured step by step."
    if "rule" in lowered or "control" in lowered:
        return "Business logic, approvals, and negative-path behavior may be inferred instead of evidenced."
    if "exception" in lowered or "edge" in lowered:
        return "Engineering and QE will miss failure handling, override paths, and recovery behavior."
    if "configuration" in lowered or "permission" in lowered:
        return "Outputs may miss who can change what, which settings matter, and where setup detail belongs."
    if "dependenc" in lowered or "integration" in lowered:
        return "Delivery planning may miss upstream inputs, downstream impacts, and ownership boundaries."
    if "metric" in lowered or "report" in lowered:
        return "Success criteria and reporting sections will read as placeholders instead of decision-ready content."
    if "actor" in lowered or "role" in lowered:
        return "Artifacts may hide who performs each action, who approves it, and where handoffs occur."
    return "Downstream outputs will be weaker until this area is backed by clearer evidence."


def _pm_x_file_action_priority(score: int, knowledge_match_count: int, document_match_count: int) -> str:
    if score == 0:
        return "High"
    if knowledge_match_count == 0 or document_match_count == 0:
        return "High"
    return "Medium"


def _evidence_hits(expectation: dict[str, Any], workspace: dict[str, Any]) -> tuple[list[str], int, int, int]:
    knowledge = workspace.get("knowledge", [])
    documents = workspace.get("documents", [])
    keywords = [str(keyword).lower() for keyword in expectation.get("keywords", [])]
    expected_types = {str(value) for value in expectation.get("knowledge_types", [])}
    hits: list[str] = []
    score = 0
    knowledge_match_count = 0
    document_match_count = 0

    for entry in knowledge:
        entry_type = str(entry.get("entry_type", ""))
        compact = _compact_entry(entry)
        text = compact.lower()
        type_match = entry_type in expected_types
        keyword_match = any(keyword in text for keyword in keywords)
        if type_match:
            score += 2
        if keyword_match:
            score += 1
        if type_match or keyword_match:
            knowledge_match_count += 1
            hits.append(f"Knowledge - {entry_type}: {compact}")

    for document in documents:
        title = str(document.get("title", "Untitled source")).strip() or "Untitled source"
        for fragment in _document_fragments(str(document.get("content", ""))):
            if any(keyword in fragment.lower() for keyword in keywords):
                clipped = fragment[:220].rstrip()
                if len(fragment) > 220:
                    clipped += "..."
                hits.append(f"Source - {title}: {clipped}")
                score += 1
                document_match_count += 1
                if len(hits) >= 4:
                    break
        if len(hits) >= 4:
            break

    return _dedupe_lines(hits)[:4], score, knowledge_match_count, document_match_count


def _pm_x_file_content(workspace: dict[str, Any]) -> str:
    project = workspace["project"]
    knowledge = workspace.get("knowledge", [])
    documents = workspace.get("documents", [])
    models = _pm_x_file_models(project)
    thin_findings: list[dict[str, Any]] = []

    for expectation in models:
        evidence_lines, score, knowledge_match_count, document_match_count = _evidence_hits(expectation, workspace)
        if score >= 5 and document_match_count > 0 and knowledge_match_count > 0:
            continue
        suggested_sources = [str(item) for item in expectation.get("recommended_sources", [])]
        knowledge_additions = [str(item) for item in expectation.get("knowledge_to_add", [])]
        pm_questions = [str(item) for item in expectation.get("pm_questions", [])]
        artifact_areas = [str(item) for item in expectation.get("artifact_areas", [])]
        priority = _pm_x_file_action_priority(score, knowledge_match_count, document_match_count)
        if score == 0:
            status = "No evidence found"
        elif document_match_count == 0:
            status = "Knowledge exists, but source evidence is thin"
        elif knowledge_match_count == 0:
            status = "Source evidence exists, but structured knowledge is thin"
        else:
            status = "Evidence is present but thin"
        thin_findings.append(
            {
                "name": expectation["name"],
                "status": status,
                "evidence": evidence_lines,
                "suggestions": suggested_sources,
                "knowledge_additions": knowledge_additions,
                "pm_questions": pm_questions,
                "artifact_areas": artifact_areas,
                "impact": _pm_x_file_impact(expectation["name"]),
                "priority": priority,
            }
        )

    if not thin_findings:
        coverage_lines = ["- No major completeness gaps detected from the current evidence set."]
    else:
        coverage_lines = []
        for finding in thin_findings:
            coverage_lines.append(f"### {finding['name']}")
            coverage_lines.append(f"- Priority: {finding['priority']}")
            coverage_lines.append(f"- Gap: {finding['status']}")
            coverage_lines.append(
                f"- Weakens: {', '.join(finding['artifact_areas']) if finding['artifact_areas'] else 'Downstream outputs'}"
            )
            if finding["evidence"]:
                coverage_lines.append(f"- Evidence: {' | '.join(finding['evidence'])}")
            else:
                coverage_lines.append("- Evidence: No directly supporting knowledge entries or source excerpts were found.")
            coverage_lines.append(f"- Impact: {finding['impact']}")
            coverage_lines.append(f"- Questions: {' | '.join(finding['pm_questions'])}")
            coverage_lines.append(f"- Sources: {' | '.join(finding['suggestions'])}")
            coverage_lines.append(f"- Knowledge: {' | '.join(finding['knowledge_additions'])}")
            coverage_lines.append("")

    sections = [
        f"# {project['name']} PM X-File",
        "",
        "## PM Completeness Gaps",
        *coverage_lines,
    ]
    return "\n".join(section for section in sections if section is not None).strip()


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
    if artifact_type in {"epics", "epics_stories_ac", "jira_hierarchy_csv"}:
        return build_decomposition_package(workspace).get(artifact_type, "")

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

    if artifact_type == "pm_x_file":
        return _pm_x_file_content(workspace)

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

    if artifact_type == "developer_ready_prompt":
        prd_artifact = next((artifact for artifact in workspace.get("artifacts", []) if artifact.get("artifact_type") == "prd"), None)
        architect_sessions = [
            session
            for session in sessions
            if session.get("session_type") == "architect_input" or session.get("participant_role") == "architecture"
        ]
        latest_architect_session = architect_sessions[0] if architect_sessions else None
        architect_session_id = latest_architect_session.get("id") if latest_architect_session else None
        architect_entries = [
            entry
            for entry in knowledge
            if architect_session_id is not None and entry.get("source_session_id") == architect_session_id
        ]

        def entry_lines(entry_type: str) -> list[str]:
            base = [_compact_entry(entry) for entry in architect_entries if entry.get("entry_type") == entry_type]
            if entry_type == "functional_requirement":
                base.extend(_compact_entry(entry) for entry in grouped_knowledge.get("workflow", [])[:6])
                base.extend(_compact_entry(entry) for entry in grouped_knowledge.get("business_rule", [])[:6])
            return _dedupe_lines(base)

        functional_lines = entry_lines("functional_requirement")
        non_functional_lines = entry_lines("non_functional_requirement")
        constraint_lines = _dedupe_lines(entry_lines("constraint") + [_compact_entry(entry) for entry in grouped_knowledge.get("constraint", [])[:6]])
        dependency_lines = _dedupe_lines(entry_lines("dependency") + [_compact_entry(entry) for entry in grouped_knowledge.get("dependency", [])[:6]])
        risk_lines = _dedupe_lines(entry_lines("risk") + [_compact_entry(entry) for entry in grouped_knowledge.get("risk", [])[:6]])
        edge_case_lines = _dedupe_lines(entry_lines("edge_case") + [_compact_entry(entry) for entry in grouped_knowledge.get("open_question", [])[:6]])
        success_lines = _dedupe_lines(entry_lines("success_criterion") + entry_lines("non_functional_requirement"))

        prompt_lines = [
            f"# {project['name']} Developer-Ready Prompt",
            "",
            "## Prompt",
            f"You are implementing {project['name']} within the existing product and platform boundaries.",
            "Use the PRD and architect input below as the authoritative handoff context.",
            "Prefer extending existing patterns and integrations over creating disconnected new flows.",
            "",
            _render_sections(
                "Source Traceability",
                _dedupe_lines(
                    [
                        f"PRD pre-read: {prd_artifact['title']}" if prd_artifact else "",
                        f"Architect input session: {latest_architect_session['title']}" if latest_architect_session else "",
                        (
                            "Architect session grounded the implementation by turning the PRD into technical requirements, constraints, dependencies, and delivery risks."
                            if latest_architect_session
                            else "No architect input session has been captured yet."
                        ),
                    ]
                ),
            ),
            "",
            _render_sections("Functional Requirements", functional_lines),
            "",
            _render_sections("Non-Functional Requirements", non_functional_lines),
            "",
            _render_sections("Constraints", constraint_lines),
            "",
            _render_sections("Dependencies", dependency_lines),
            "",
            _render_sections("Risks", risk_lines),
            "",
            _render_sections("Edge Cases", edge_case_lines),
            "",
            _render_sections("Success Criteria", success_lines),
            "",
            _render_sections(
                "Delivery Notes",
                _dedupe_lines(
                    [
                        project.get("platform_context", ""),
                        f"Project summary: {project.get('description', '')}" if project.get("description") else "",
                        f"PRD source content is available in artifact: {prd_artifact['title']}" if prd_artifact else "",
                        (
                            f"Architect session status: {latest_architect_session.get('status', 'in_progress')}"
                            if latest_architect_session
                            else ""
                        ),
                    ]
                ),
            ),
        ]
        return "\n".join(prompt_lines).strip()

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
