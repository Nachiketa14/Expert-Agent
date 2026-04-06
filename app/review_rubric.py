from __future__ import annotations


RUBRIC_DIMENSIONS = [
    {
        "key": "business_clarity",
        "label": "Business clarity",
        "description": "Does the artifact clearly explain the business problem, purpose, and expected value?",
    },
    {
        "key": "completeness",
        "label": "Completeness",
        "description": "Does the artifact cover the major elements expected for its type?",
    },
    {
        "key": "granularity",
        "label": "Granularity",
        "description": "Is the level of detail appropriate for the artifact’s purpose?",
    },
    {
        "key": "ambiguity",
        "label": "Ambiguity control",
        "description": "Is the content precise enough to reduce interpretation risk?",
    },
    {
        "key": "traceability",
        "label": "Traceability",
        "description": "Can the artifact be traced back to sessions, knowledge entries, and source materials?",
    },
    {
        "key": "delivery_usefulness",
        "label": "Delivery usefulness",
        "description": "Would engineering, product, and QE know what to do next from this artifact?",
    },
    {
        "key": "qe_automation_readiness",
        "label": "QE automation readiness",
        "description": "Is the artifact explicit enough to support automated test creation and execution?",
    },
]


ARTIFACT_REVIEW_GUIDANCE = {
    "brief": [
        "Does the brief state the business problem clearly?",
        "Is the strategic or operational value visible?",
        "Is the scope understandable at a high level?",
    ],
    "prd": [
        "Are workflows, rules, and scope boundaries explicit?",
        "Are assumptions, dependencies, and gaps visible?",
        "Would architecture and engineering know what to challenge or confirm?",
    ],
    "pm_x_file": [
        "Does it identify thin or missing evidence instead of restating the artifact?",
        "Are the suggested source-material additions concrete and usable by a PM or domain reviewer?",
        "Does it explain why the gap matters for downstream outputs such as PRD, decomposition, or QE handoff?",
    ],
    "epics": [
        "Does each epic represent a coherent delivery outcome?",
        "Are the epics aligned to workflows or rule groupings?",
        "Are they meaningful to both product and engineering?",
    ],
    "stories": [
        "Does each story describe a clear actor, action, and reason?",
        "Is the story decomposed enough for implementation?",
        "Would a team know what behavior needs to be built?",
    ],
    "acceptance_criteria": [
        "Are expected outcomes explicit and testable?",
        "Are important rules, thresholds, and exceptions included?",
        "Could QE derive executable automated checks from these criteria?",
    ],
    "quality_flags": [
        "Are assumptions, open questions, and conflicts clearly surfaced?",
        "Does the artifact expose what still needs discovery?",
        "Are obvious requirement risks visible rather than buried in prose?",
    ],
}


def rubric_payload() -> dict[str, object]:
    return {
        "dimensions": RUBRIC_DIMENSIONS,
        "artifact_guidance": ARTIFACT_REVIEW_GUIDANCE,
        "scale": {
            "1": "not usable",
            "2": "weak and incomplete",
            "3": "usable with significant editing",
            "4": "strong with minor edits",
            "5": "ready for downstream use",
        },
    }
