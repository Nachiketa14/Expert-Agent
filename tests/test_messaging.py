from __future__ import annotations

from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app import teams, whatsapp


class DummyRequest:
    def __init__(self, payload=None, form_data=None, headers=None, url: str = "https://example.test/webhook"):
        self._payload = payload or {}
        self._form_data = form_data or {}
        self.headers = headers or {}
        self.url = url

    async def json(self):
        return self._payload

    async def form(self):
        return self._form_data


class FakeSessionStore:
    def __init__(self):
        self.session = {
            "id": 1,
            "title": "Discovery Session",
            "participant_name": "",
            "participant_role": "product",
            "initiative_name": "",
            "topic": "",
            "supporting_context": "",
            "status": "in_progress",
        }
        self.messages: list[dict[str, str]] = []

    def get_channel_session(self, *args, **kwargs):
        return dict(self.session)

    def update_channel_session(self, *args, **kwargs):
        self.session.update({key: value for key, value in kwargs.items() if value is not None})
        return dict(self.session)

    def reset_channel_session(self, *args, **kwargs):
        self.messages = []
        self.session.update({"status": "in_progress", "topic": "", "initiative_name": ""})

    def get_session(self, *_args, **_kwargs):
        return dict(self.session)

    def update_session(self, *_args, **kwargs):
        self.session.update(kwargs)
        return dict(self.session)

    def reset_session(self, *_args, **_kwargs):
        self.messages = []

    def add_session_message(self, _session_id, role, content):
        self.messages.append({"role": role, "content": content})

    def get_session_messages(self, _session_id, limit=24):
        return self.messages[-limit:]

    def add_message(self, _from_number, role, content):
        self.messages.append({"role": role, "content": content})

    def get_messages(self, _from_number, limit=24):
        return self.messages[-limit:]


class FakeAgent:
    def __init__(self, reply: str = "Agent reply"):
        self.reply = reply
        self.calls: list[dict[str, object]] = []

    def chat(self, **kwargs):
        self.calls.append(kwargs)
        return self.reply


@pytest.mark.anyio
async def test_teams_message_helpers_and_webhook_paths(monkeypatch: pytest.MonkeyPatch):
    assert teams.parse_teams_command("topic: approvals") == ("topic", "approvals")
    assert "pause" in teams.format_teams_help()
    assert teams.teams_request_valid(DummyRequest(headers={"X-Teams-Webhook-Secret": "secret"}), "secret") is True

    store = FakeSessionStore()
    agent = FakeAgent("Teams follow-up")
    sent_messages: list[str] = []

    async def fake_send(**kwargs):
        sent_messages.append(kwargs["body"])
        return {"status": "accepted"}

    monkeypatch.setattr(teams, "send_teams_message", fake_send)

    help_response = await teams.handle_teams_webhook(
        request=DummyRequest(payload={"message": "help", "channel_key": "teams:upn:test@example.com"}),
        session_store=store,
        agent=agent,
        openai_api_key="key",
        teams_webhook_secret="",
        teams_relay_url="https://relay.example.com",
        history_limit=5,
    )
    assert help_response.status_code == 200
    assert "Useful commands" in sent_messages[-1]

    topic_response = await teams.handle_teams_webhook(
        request=DummyRequest(payload={"message": "topic: architecture review", "channel_key": "teams:upn:test@example.com"}),
        session_store=store,
        agent=agent,
        openai_api_key="key",
        teams_webhook_secret="",
        teams_relay_url="https://relay.example.com",
        history_limit=5,
    )
    assert topic_response.status_code == 200
    assert store.session["topic"] == "architecture review"

    summary_response = await teams.handle_teams_webhook(
        request=DummyRequest(payload={"message": "summary", "channel_key": "teams:upn:test@example.com"}),
        session_store=store,
        agent=agent,
        openai_api_key="key",
        teams_webhook_secret="",
        teams_relay_url="https://relay.example.com",
        history_limit=5,
    )
    assert summary_response.status_code == 200
    assert store.messages[-1]["content"] == "Teams follow-up"

    store.session["status"] = "paused"
    paused_response = await teams.handle_teams_webhook(
        request=DummyRequest(payload={"message": "Real answer", "channel_key": "teams:upn:test@example.com"}),
        session_store=store,
        agent=agent,
        openai_api_key="key",
        teams_webhook_secret="",
        teams_relay_url="https://relay.example.com",
        history_limit=5,
    )
    assert paused_response.status_code == 200
    assert "paused" in sent_messages[-1].lower()

    with pytest.raises(HTTPException):
        await teams.handle_teams_webhook(
            request=DummyRequest(payload={"message": "hi"}),
            session_store=store,
            agent=agent,
            openai_api_key="key",
            teams_webhook_secret="",
            teams_relay_url="https://relay.example.com",
            history_limit=5,
        )


@pytest.mark.anyio
async def test_whatsapp_helper_and_webhook_paths(monkeypatch: pytest.MonkeyPatch):
    assert whatsapp.parse_whatsapp_command("role: architecture") == ("role", "architecture")
    assert "summary" in whatsapp.format_whatsapp_help()
    monkeypatch.setattr(whatsapp.RequestValidator, "validate", lambda self, url, form_data, signature: True)
    assert whatsapp.twilio_request_valid(DummyRequest(headers={"X-Twilio-Signature": "sig"}), {"Body": "hi"}, "token") is True

    class FakeTwilioClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return False

        async def get(self, url):
            return SimpleNamespace(content=b"audio-bytes", raise_for_status=lambda: None)

        async def post(self, url, data):
            return SimpleNamespace(json=lambda: {"sid": "SM123"}, raise_for_status=lambda: None)

    monkeypatch.setattr(whatsapp.httpx, "AsyncClient", FakeTwilioClient)
    send_result = await whatsapp.send_whatsapp_message(
        account_sid="AC123",
        auth_token="secret",
        from_number="+10000000000",
        to_number="+12223334444",
        body="Hello",
    )
    assert send_result["sid"] == "SM123"

    store = FakeSessionStore()
    agent = FakeAgent("WhatsApp follow-up")
    form_data = {"From": "whatsapp:+12223334444", "Body": "topic: cages", "NumMedia": "0"}

    topic_response = await whatsapp.handle_whatsapp_webhook(
        request=DummyRequest(form_data=form_data, headers={"X-Twilio-Signature": "sig"}),
        session_store=store,
        agent=agent,
        openai_api_key="key",
        twilio_auth_token="token",
        twilio_account_sid="AC123",
        twilio_account_auth_token="secret",
        history_limit=5,
    )
    assert topic_response.status_code == 200
    assert store.session["topic"] == "cages"

    media_response = await whatsapp.handle_whatsapp_webhook(
        request=DummyRequest(
            form_data={
                "From": "whatsapp:+12223334444",
                "Body": "",
                "NumMedia": "1",
                "MediaUrl0": "https://media.example.com/file",
                "MediaContentType0": "audio/mp3",
            },
            headers={"X-Twilio-Signature": "sig"},
        ),
        session_store=store,
        agent=agent,
        openai_api_key="key",
        twilio_auth_token="token",
        twilio_account_sid="AC123",
        twilio_account_auth_token="secret",
        history_limit=5,
        media_downloader=lambda *_args, **_kwargs: b"audio-bytes",
        audio_transcriber=lambda **_kwargs: "transcribed audio",
    )
    assert media_response.status_code == 200
    assert "transcribed audio" in store.session["supporting_context"]

    summary_response = await whatsapp.handle_whatsapp_webhook(
        request=DummyRequest(
            form_data={"From": "whatsapp:+12223334444", "Body": "summary", "NumMedia": "0"},
            headers={"X-Twilio-Signature": "sig"},
        ),
        session_store=store,
        agent=agent,
        openai_api_key="key",
        twilio_auth_token="token",
        twilio_account_sid="AC123",
        twilio_account_auth_token="secret",
        history_limit=5,
    )
    assert summary_response.status_code == 200
    assert store.messages[-1]["content"] == "WhatsApp follow-up"
