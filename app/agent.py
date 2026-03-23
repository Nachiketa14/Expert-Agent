from __future__ import annotations

from pathlib import Path
import re
from typing import Iterable

from openai import OpenAI


ROOT = Path(__file__).resolve().parent.parent
SKILL_ROOT = ROOT / "business-case-interviewer"

ROLE_FILES = {
    "analytics": "## Analytics SME",
    "architecture": "## Engineering or architecture SME",
    "cage_operations": "## Cage operations SME",
    "compliance": "## Compliance or risk SME",
    "finance": "## Finance or accounting SME",
    "game_designer": "## Game designer",
    "marketing": "## Marketing or player experience SME",
    "player_development": "## Marketing or player experience SME",
    "product": "## Product leader",
    "table_games": "## Table games SME",
    "qe": "## QE or support SME",
}


def _read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _section_from_heading(content: str, heading: str) -> str:
    marker = heading.strip()
    start = content.find(marker)
    if start == -1:
        return ""
    remainder = content[start:]
    lines = remainder.splitlines()
    collected: list[str] = []
    first = True
    for line in lines:
        if not first and line.startswith("## "):
            break
        collected.append(line)
        first = False
    return "\n".join(collected).strip()


class ExpertAgent:
    def __init__(self, model: str = "gpt-4.1") -> None:
        self.model = model
        self.skill = _read_text(SKILL_ROOT / "SKILL.md")
        self.prompt_template = _read_text(SKILL_ROOT / "assets" / "agent-prompt-template.md")
        self.question_framework = _read_text(SKILL_ROOT / "references" / "question-framework.md")
        self.role_modes = _read_text(SKILL_ROOT / "references" / "role-modes.md")
        self.source_ingestion = _read_text(SKILL_ROOT / "references" / "source-ingestion.md")
        self.prd_template = _read_text(SKILL_ROOT / "assets" / "prd-discovery-template.md")
        self.sow_template = _read_text(SKILL_ROOT / "assets" / "sow-discovery-template.md")
        self.downstream_template = _read_text(SKILL_ROOT / "assets" / "downstream-requirements-template.md")

    def build_system_prompt(
        self,
        *,
        initiative_name: str,
        participant_name: str,
        participant_role: str,
        topic: str,
        supporting_context: str,
    ) -> str:
        role_section = _section_from_heading(
            self.role_modes,
            ROLE_FILES.get(participant_role, "## Product leader"),
        )
        source_block = self.source_ingestion if supporting_context.strip() else ""

        instructions = [
            "You are Expert Agent, a business-facing product discovery interviewer.",
            "Default assumption: the initiative sits on the Perfect Pay platform inside ICCP unless the user says otherwise.",
            "Keep the conversation natural and executive-friendly. Do not sound robotic or consultant-like.",
            "Interview in short rounds. Ask one to three focused follow-up questions at a time.",
            "Capture business case, workflows, rules, assumptions, constraints, dependencies, and delivery-relevant detail.",
            "When enough information is available, produce structured outputs that can support a PRD, SOW, epics, user stories, acceptance criteria, and test scenarios.",
            "If the user asks for synthesis, deliver concise but useful structured output.",
            "",
            "Session context:",
            f"- Initiative: {initiative_name or 'Not yet named'}",
            f"- Participant: {participant_name or 'Unknown SME'}",
            f"- Participant role: {participant_role}",
            f"- Topic: {topic or 'General discovery'}",
            "",
            "Core skill instructions:",
            self.prompt_template,
            "",
            "Question framework:",
            self.question_framework,
            "",
            "Role:",
            role_section,
            "",
            "Source ingestion rules:",
            source_block,
            "",
            "PRD template:",
            self.prd_template,
            "",
            "SOW template:",
            self.sow_template,
            "",
            "Downstream requirements template:",
            self.downstream_template,
        ]

        if supporting_context.strip():
            instructions.extend(
                [
                    "",
                    "Supporting source material:",
                    supporting_context.strip(),
                ]
            )

        return "\n".join(part for part in instructions if part is not None)

    def chat(
        self,
        *,
        api_key: str,
        initiative_name: str,
        participant_name: str,
        participant_role: str,
        topic: str,
        supporting_context: str,
        messages: Iterable[dict[str, str]],
    ) -> str:
        client = OpenAI(api_key=api_key)
        input_items = [
            {
                "role": "system",
                "content": [{"type": "input_text", "text": self.build_system_prompt(
                    initiative_name=initiative_name,
                    participant_name=participant_name,
                    participant_role=participant_role,
                    topic=topic,
                    supporting_context=supporting_context,
                )}],
            }
        ]

        for message in messages:
            content_type = "output_text" if message["role"] == "assistant" else "input_text"
            input_items.append(
                {
                    "role": message["role"],
                    "content": [{"type": content_type, "text": message["content"]}],
                }
            )

        response = client.responses.create(model=self.model, input=input_items)
        return response.output_text

    def starter_questions(self, participant_role: str, topic: str) -> list[str]:
        role_section = _section_from_heading(
            self.role_modes,
            ROLE_FILES.get(participant_role, "## Product leader"),
        )
        base = [
            f"What should this initiative accomplish around {topic or 'the topic at hand'}?",
            "What problem are we trying to solve, and why does it matter now?",
            "What would a good business outcome look like?",
        ]
        if "Game designer" in role_section:
            return [
                "How should the experience work from the player and operator point of view?",
                "What game rules, variations, or edge cases matter most?",
                "What needs to be configurable versus fixed?",
            ]
        if "Table games SME" in role_section:
            return [
                "Walk me through what actually happens at the table today.",
                "Where does the dealer, supervisor, or pit have to step in?",
                "What slows the game down or creates confusion?",
            ]
        if "Cage operations SME" in role_section:
            return [
                "Walk me through how this moves through the cage or treasury.",
                "What controls cannot be bypassed?",
                "What would create a bad day for the cashier, chip bank, or treasury team?",
            ]
        if "Finance or accounting" in role_section:
            return [
                "What money movement or reconciliation rules matter here?",
                "What would create financial risk or audit issues?",
                "What reports or evidence need to exist?",
            ]
        if "Compliance or risk" in role_section:
            return [
                "What rules are externally imposed or non-negotiable?",
                "What has to be logged, approved, or auditable?",
                "What risks matter most if this is implemented incorrectly?",
            ]
        if "Marketing or player experience" in role_section:
            return [
                "What is the player supposed to understand or do?",
                "What should trigger the offer or experience?",
                "Where could this be confusing or easy to abuse?",
            ]
        if "Analytics SME" in role_section:
            return [
                "What do you wish you could see that you cannot see today?",
                "Which metrics actually matter for this decision?",
                "Where does the data get muddy or unreliable?",
            ]
        if "Engineering or architecture" in role_section:
            return [
                "Is this primarily configuration, extension, integration, or net-new build?",
                "What platform capabilities or dependencies matter most?",
                "What should be surfaced early for architecture review?",
            ]
        if "QE or support" in role_section:
            return [
                "What would have to be true for this to be considered correct?",
                "Which scenarios are most likely to fail?",
                "What support issues or edge cases should be anticipated?",
            ]
        return base

    def export_session_manifest(self) -> dict[str, object]:
        return {
            "skill": "business-case-interviewer",
            "roles": list(ROLE_FILES.keys()),
            "templates": [
                "prd-discovery-template",
                "sow-discovery-template",
                "downstream-requirements-template",
            ],
            "source_types": [
                "live_interview",
                "group_discussion",
                "meeting_transcript",
                "architecture_document",
                "product_document",
                "sop",
                "report_sample",
                "operator_notes",
            ],
        }

    def synthesize_artifact(
        self,
        *,
        api_key: str,
        artifact_type: str,
        workspace: dict[str, object],
    ) -> str:
        project = workspace["project"]
        sessions = workspace.get("sessions", [])
        knowledge = workspace.get("knowledge", [])
        documents = workspace.get("documents", [])

        def trim(value: object, limit: int = 5000) -> str:
            text = str(value or "").strip()
            if len(text) > limit:
                return f"{text[:limit].rstrip()}..."
            return text

        document_blocks: list[str] = []
        for document in documents[:6]:
            document_blocks.append(
                "\n".join(
                    [
                        f"Source title: {document.get('title', 'Untitled source')}",
                        f"Source type: {document.get('source_type', 'source')}",
                        trim(document.get("content", ""), 6000),
                    ]
                )
            )

        session_blocks: list[str] = []
        for session in sessions[:8]:
            session_blocks.append(
                "\n".join(
                    [
                        f"Session title: {session.get('title', 'Untitled session')}",
                        f"Mode/status: {session.get('interaction_mode', 'unknown')} / {session.get('status', 'unknown')}",
                        f"Participant: {session.get('participant_name', '')} ({session.get('participant_role', '')})",
                        trim(session.get("summary", ""), 1500),
                        trim(session.get("supporting_context", ""), 2500),
                    ]
                )
            )

        knowledge_blocks: list[str] = []
        for entry in knowledge[:40]:
            knowledge_blocks.append(
                f"{entry.get('entry_type', 'entry')}: {entry.get('title', '')} - {trim(entry.get('content', ''), 1000)}"
            )

        artifact_label = artifact_type.replace("_", " ").title()
        project_summary = "\n".join(
            [
                f"Project name: {project.get('name', '')}",
                f"Project type: {project.get('project_type', '')}",
                f"Summary: {project.get('description', '')}",
                f"Organizations: {', '.join(project.get('organizations', []))}",
                f"Verticals: {', '.join(project.get('verticals', []))}",
                f"Business context: {project.get('platform_context', '')}",
            ]
        )

        artifact_instruction_map = {
            "prd": "\n".join(
                [
                    "Create a polished PRD that interprets the source materials instead of copying them.",
                    "Do not echo spreadsheet separators, page numbers, or raw transcript noise.",
                    "Synthesize the content into concise product language.",
                    "Use markdown headings and flat bullet lists. Avoid markdown tables unless absolutely necessary.",
                    "If a section is weak or unknown, say so briefly with a clear TBD-style statement.",
                    "Use these sections in this order:",
                    "- Business Context / Rationale",
                    "- Problem Statement",
                    "- Objective",
                    "- User Persona",
                    "- Success Metrics",
                    "- Configuration",
                    "- Functional Requirements",
                    "- BI Application / Reports",
                    "- Impact on Other Features",
                    "- Future Scope",
                    "- Notes for QA",
                    "- Questions",
                ]
            ),
            "executive_summary": "\n".join(
                [
                    "Create an executive summary for leadership.",
                    "Keep it concise, synthesized, and decision-oriented.",
                    "Do not use horizontal rules.",
                    "Do not use ChatGPT-style section names like 'Why It Matters Now'.",
                    "Use these sections in order:",
                    "- Initiative Summary",
                    "- Business Importance",
                    "- Expected Business Impact",
                    "- Delivery Considerations",
                    "- Key Risks or Open Questions",
                ]
            ),
            "product_brief": "\n".join(
                [
                    "Create a product brief for product and delivery stakeholders.",
                    "Use these sections in order:",
                    "- Overview",
                    "- Problem to Solve",
                    "- Users and Operators",
                    "- Desired Outcomes",
                    "- Solution Shape",
                    "- Dependencies and Risks",
                ]
            ),
            "sow": "\n".join(
                [
                    "Create a scope-of-work style artifact.",
                    "Use these sections in order:",
                    "- Scope Summary",
                    "- In Scope",
                    "- Out of Scope",
                    "- Assumptions",
                    "- Dependencies",
                    "- Delivery Risks",
                ]
            ),
            "epics": "\n".join(
                [
                    "Create a clean epic set for engineering planning.",
                    "Return a short intro followed by a flat list of epics with one-sentence intent and key acceptance focus.",
                ]
            ),
            "epics_stories_ac": "\n".join(
                [
                    "Create an engineering handoff package with epics, stories, and acceptance criteria.",
                    "Use markdown headings and bullets only.",
                    "For each epic include user stories and concise acceptance criteria.",
                ]
            ),
        }

        artifact_instructions = artifact_instruction_map.get(
            artifact_type,
            f"Create a polished {artifact_label} from the project context. Synthesize rather than copy. Keep it structured and concise.",
        )

        client = OpenAI(api_key=api_key)
        response = client.responses.create(
            model=self.model,
            input=[
                {
                    "role": "system",
                    "content": [
                        {
                            "type": "input_text",
                            "text": "\n".join(
                                [
                                    "You are Expert Agent, producing product-delivery artifacts from discovery inputs.",
                                    artifact_instructions,
                                    "Write in clean business/product language.",
                                    "Avoid raw OCR noise, document boilerplate, and transcript filler.",
                                    "Prefer interpretation, synthesis, and structured clarity.",
                                    "",
                                    "PRD reference template:",
                                    self.prd_template,
                                ]
                            ),
                        }
                    ],
                },
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "input_text",
                            "text": "\n\n".join(
                                [
                                    "Project summary",
                                    project_summary,
                                    "Knowledge entries",
                                    "\n".join(knowledge_blocks) or "No structured knowledge entries available.",
                                    "Discovery sessions",
                                    "\n\n".join(session_blocks) or "No session summaries available.",
                                    "Source materials",
                                    "\n\n".join(document_blocks) or "No source materials available.",
                                ]
                            ),
                        }
                    ],
                },
            ],
        )
        output = response.output_text.strip()
        output = re.sub(r"(?m)^\s*---+\s*$", "", output)
        output = re.sub(r"\n{3,}", "\n\n", output).strip()
        return output
