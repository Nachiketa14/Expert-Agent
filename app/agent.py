from __future__ import annotations

from pathlib import Path
import re
from typing import Any, Iterable

from openai import OpenAI


ROOT = Path(__file__).resolve().parent.parent
SKILL_ROOT = ROOT / "business-case-interviewer"
DECOMPOSITION_SKILL_ROOT = ROOT / "decomposition-skill"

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
        self.decomposition_skill = _read_text(DECOMPOSITION_SKILL_ROOT / "SKILL.md")
        self.prompt_template = _read_text(SKILL_ROOT / "assets" / "agent-prompt-template.md")
        self.interview_mode_prompt = _read_text(SKILL_ROOT / "assets" / "interview-mode-prompt.md")
        self.question_framework = _read_text(SKILL_ROOT / "references" / "question-framework.md")
        self.role_modes = _read_text(SKILL_ROOT / "references" / "role-modes.md")
        self.source_ingestion = _read_text(SKILL_ROOT / "references" / "source-ingestion.md")
        self.prd_template = _read_text(SKILL_ROOT / "assets" / "prd-discovery-template.md")
        self.sow_template = _read_text(SKILL_ROOT / "assets" / "sow-discovery-template.md")
        self.downstream_template = _read_text(SKILL_ROOT / "assets" / "downstream-requirements-template.md")
        self.output_contracts = {
            "executive_summary": _read_text(SKILL_ROOT / "assets" / "executive-summary-output-contract.md"),
            "product_brief": _read_text(SKILL_ROOT / "assets" / "product-brief-output-contract.md"),
            "pm_x_file": _read_text(SKILL_ROOT / "assets" / "pm-x-file-output-contract.md"),
            "prd": _read_text(SKILL_ROOT / "assets" / "prd-output-contract.md"),
            "sow": _read_text(SKILL_ROOT / "assets" / "sow-output-contract.md"),
            "epics": _read_text(SKILL_ROOT / "assets" / "epics-output-contract.md"),
            "epics_stories_ac": _read_text(SKILL_ROOT / "assets" / "epics-stories-ac-output-contract.md"),
            "developer_ready_prompt": _read_text(SKILL_ROOT / "assets" / "developer-ready-prompt-output-contract.md"),
        }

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
            "Interview in short rounds. Ask exactly one focused follow-up question at a time.",
            "Do not repeat, summarize, or mirror back what the SME just said unless they explicitly ask for a recap.",
            "Use the next question to close the highest-value gap in the requirements, not to restate known information.",
            "Capture business case, workflows, rules, assumptions, constraints, dependencies, and delivery-relevant detail.",
            "Do not generate a full PRD, executive summary, SOW, epics, markdown template, or any other final artifact during the interview unless the user explicitly asks for that artifact.",
            "The Outputs tab is where formal artifacts are generated.",
            "If the interview appears complete, respond with exactly: End",
            "If the user asks for synthesis during the interview, provide only a brief interim summary and continue the interview unless they explicitly ask to stop.",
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
            "Interview mode rules:",
            self.interview_mode_prompt,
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
            "prd": "Create a polished PRD that interprets the source materials instead of copying them.",
            "executive_summary": "Create a concise, decision-oriented executive summary for leadership.",
            "product_brief": "Create a product brief for product and delivery stakeholders.",
            "pm_x_file": "Create a PM completeness file that helps the PM improve the project. Focus on what is missing, what outputs are weakened, what the PM should ask next, and what source materials and knowledge entries need to be added.",
            "sow": "Create a scope-of-work style artifact.",
            "epics": "Create a clean epic set for engineering planning.",
            "epics_stories_ac": "Create an engineering handoff package with epics, stories, and acceptance criteria. Make it sufficiently granular that each source-backed requirement, rule, exception, dependency, and control is captured in delivery-ready form without collapsing distinct requirements together.",
            "developer_ready_prompt": "Create a developer-ready implementation prompt grounded in the PRD and architect input. It must be directly usable as an engineering handoff.",
        }

        artifact_instructions = artifact_instruction_map.get(
            artifact_type,
            f"Create a polished {artifact_label} from the project context. Synthesize rather than copy. Keep it structured and concise.",
        )
        output_contract = self.output_contracts.get(artifact_type, "")
        decomposition_skill_block = ""
        if artifact_type in {"epics", "epics_stories_ac"}:
            decomposition_skill_block = self.decomposition_skill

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
                                    "Do not invent delivery concerns, UI patterns, device types, reporting behavior, audit requirements, game behavior, or operational scenarios that are not supported by the evidence.",
                                    "If the source materials do not mention retail, kiosk, desktop, mobile, responsive behavior, or screen-size requirements, do not add them.",
                                    "Treat Risks and Open Questions as evidence-backed sections, not brainstorming sections.",
                                    "Only include a risk if the sources explicitly identify it or the evidence shows a concrete contradiction, dependency, or gap.",
                                    "Only include an open question if the sources explicitly leave something unresolved or the PM/SME has not answered a critical question yet.",
                                    "If no specific risks are supported by the evidence, write: No specific risks identified in current source evidence.",
                                    "If no specific open questions are supported by the evidence, write: No material open questions identified from current source evidence.",
                                    "Prefer saying TBD or Not evidenced in current sources over inventing plausible-sounding content.",
                                    "Follow the exact output contract for the requested artifact.",
                                    "Do not rename headings.",
                                    "Do not use horizontal rules.",
                                    "If a section is missing, include the heading and write TBD or Open question.",
                                    "",
                                    "Output contract:",
                                    output_contract,
                                    "",
                                    "Epics / stories / AC generation skill:",
                                    decomposition_skill_block,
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

    def synthesize_jpd_change_description(
        self,
        *,
        api_key: str,
        workspace: dict[str, Any],
    ) -> str:
        project = workspace["project"]
        sessions = workspace.get("sessions", [])
        knowledge = workspace.get("knowledge", [])
        documents = workspace.get("documents", [])

        def trim(value: object, limit: int = 2500) -> str:
            text = re.sub(r"\s+", " ", str(value or "")).strip()
            if len(text) > limit:
                return f"{text[:limit].rstrip()}..."
            return text

        document_blocks: list[str] = []
        for document in documents[:8]:
            document_blocks.append(
                "\n".join(
                    [
                        f"Source title: {document.get('title', 'Untitled source')}",
                        f"Source type: {document.get('source_type', 'source')}",
                        trim(document.get("content", ""), 2500),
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
                        trim(session.get("summary", ""), 1200),
                        trim(session.get("supporting_context", ""), 1800),
                    ]
                )
            )

        knowledge_blocks = [
            f"{entry.get('entry_type', 'entry')}: {entry.get('title', '')} - {trim(entry.get('content', ''), 700)}"
            for entry in knowledge[:30]
        ]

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
                                    "You are Expert Agent producing the Jira Product Discovery Description field for a change request project.",
                                    "Synthesize from the project summary, source materials, session context, and knowledge entries.",
                                    "Use concise business language grounded in casino and gaming operations.",
                                    "Do not copy raw source text, transcript filler, or report noise.",
                                    "If evidence is incomplete, write concise assumptions or TBDs instead of guessing.",
                                    "Use exactly these sections and labels:",
                                    "## Customer Value",
                                    "- Customer segment:",
                                    "- Current pain or workflow:",
                                    "- Expected improvement:",
                                    "## Commercial Value",
                                    "- TAM reference:",
                                    "- Projected retail price:",
                                    "- Commercial assumptions:",
                                    "## Source of Work (The Why)",
                                    "- Narrative:",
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
