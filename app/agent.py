from __future__ import annotations

from pathlib import Path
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
            input_items.append(
                {
                    "role": message["role"],
                    "content": [{"type": "input_text", "text": message["content"]}],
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
