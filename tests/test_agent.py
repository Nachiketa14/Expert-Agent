from __future__ import annotations

from types import SimpleNamespace

import pytest

from app.agent import ExpertAgent, _section_from_heading


def test_section_from_heading_returns_expected_block():
    content = "## One\nalpha\n## Two\nbeta\n"
    assert _section_from_heading(content, "## Two") == "## Two\nbeta"


def test_build_system_prompt_includes_role_and_context():
    agent = ExpertAgent(model="gpt-4.1")

    prompt = agent.build_system_prompt(
        initiative_name="Progressive Refresh",
        participant_name="Jamie",
        participant_role="table_games",
        topic="Dealer workflow",
        supporting_context="Existing SOP says supervisors approve overrides.",
    )

    assert "Progressive Refresh" in prompt
    assert "Jamie" in prompt
    assert "Table games SME" in prompt
    assert "Existing SOP says supervisors approve overrides." in prompt


@pytest.mark.parametrize(
    ("role", "expected_snippet"),
    [
        ("game_designer", "player and operator"),
        ("table_games", "actually happens at the table"),
        ("cage_operations", "moves through the cage or treasury"),
        ("marketing", "trigger the offer or experience"),
    ],
)
def test_starter_questions_are_role_specific(role: str, expected_snippet: str):
    agent = ExpertAgent(model="gpt-4.1")
    questions = agent.starter_questions(role, "topic")
    assert any(expected_snippet in question for question in questions)


def test_export_session_manifest_lists_expected_roles():
    agent = ExpertAgent(model="gpt-4.1")
    manifest = agent.export_session_manifest()
    assert "table_games" in manifest["roles"]
    assert "sop" in manifest["source_types"]


def test_chat_uses_openai_responses(monkeypatch: pytest.MonkeyPatch):
    captured = {}

    class FakeResponses:
        def create(self, *, model, input):
            captured["model"] = model
            captured["input"] = input
            return SimpleNamespace(output_text="Hello from model")

    class FakeClient:
        def __init__(self, api_key: str):
            captured["api_key"] = api_key
            self.responses = FakeResponses()

    monkeypatch.setattr("app.agent.OpenAI", FakeClient)

    agent = ExpertAgent(model="gpt-4.1")
    reply = agent.chat(
        api_key="secret",
        initiative_name="Init",
        participant_name="Taylor",
        participant_role="product",
        topic="Goals",
        supporting_context="",
        messages=[{"role": "user", "content": "Hi"}],
    )

    assert reply == "Hello from model"
    assert captured["api_key"] == "secret"
    assert captured["model"] == "gpt-4.1"
    assert captured["input"][1]["role"] == "user"
