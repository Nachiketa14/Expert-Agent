from __future__ import annotations

from typing import Any, Optional, Tuple

import httpx
from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse, Response


def teams_request_valid(request: Request, shared_secret: str) -> bool:
    if not shared_secret:
        return True
    return request.headers.get("X-Teams-Webhook-Secret", "").strip() == shared_secret.strip()


def format_teams_help() -> str:
    return (
        "Expert Agent is ready. You can reply in plain language.\n\n"
        "Useful commands:\n"
        "pause\n"
        "resume\n"
        "role: table_games | cage_operations | game_designer | finance | compliance | marketing | analytics | architecture | qe | product\n"
        "topic: <what we are discussing>\n"
        "initiative: <initiative name>\n"
        "summary\n"
        "reset"
    )


def parse_teams_command(body: str) -> Tuple[Optional[str], Optional[str]]:
    if ":" not in body:
        return None, None
    command, value = body.split(":", 1)
    return command.strip().lower(), value.strip()


async def send_teams_message(
    *,
    relay_url: str,
    channel_key: str,
    body: str,
    recipient: Optional[dict[str, str]] = None,
) -> dict[str, object]:
    if not relay_url.strip():
        raise HTTPException(status_code=400, detail="Teams messaging is not configured on the server.")
    payload = {
        "channel_key": channel_key.strip(),
        "body": body,
        "recipient": recipient or {},
    }
    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(relay_url.strip(), json=payload)
        response.raise_for_status()
        result = response.json()
    return result if isinstance(result, dict) else {"status": "accepted"}


async def handle_teams_webhook(
    *,
    request: Request,
    session_store,
    agent,
    openai_api_key: str,
    teams_webhook_secret: str,
    teams_relay_url: str,
    history_limit: int,
) -> Response:
    if not teams_request_valid(request, teams_webhook_secret):
        raise HTTPException(status_code=403, detail="Invalid Teams webhook secret.")

    payload = await request.json()
    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail="Invalid Teams webhook payload.")

    message = str(payload.get("message") or payload.get("text") or "").strip()
    profile_name = str(payload.get("profile_name") or payload.get("from_name") or "").strip()
    teams_upn = str(payload.get("teams_upn") or payload.get("from_upn") or "").strip().lower()
    channel_key = str(payload.get("channel_key") or "").strip()

    if not channel_key:
        if teams_upn:
            channel_key = f"teams:upn:{teams_upn}"

    if not channel_key:
        raise HTTPException(status_code=400, detail="Missing Teams channel identity.")

    project_id_value = payload.get("project_id")
    project_id: int | None = None
    if isinstance(project_id_value, (int, str)) and str(project_id_value).strip().isdigit():
        project_id = int(str(project_id_value).strip())
    session = session_store.get_channel_session(channel_key, channel_type="teams", project_id=project_id)

    if profile_name and not session.get("participant_name"):
        session = session_store.update_channel_session(channel_key, channel_type="teams", participant_name=profile_name, project_id=project_id)

    if not openai_api_key:
        return JSONResponse({"ok": True, "reply": "Teams interviewing is not configured yet. Set OPENAI_API_KEY on the server first."})

    lower_message = message.lower()
    command, value = parse_teams_command(message)

    if lower_message in {"help", "menu", "start", "/start"}:
        reply = format_teams_help()
        await send_teams_message(relay_url=teams_relay_url, channel_key=channel_key, body=reply)
        return JSONResponse({"ok": True, "reply": reply})

    if lower_message in {"reset", "/reset"}:
        session_store.reset_channel_session(channel_key, channel_type="teams")
        reply = "Session reset. Send 'role: ...' and 'topic: ...' when you're ready, or just start talking."
        await send_teams_message(relay_url=teams_relay_url, channel_key=channel_key, body=reply)
        return JSONResponse({"ok": True, "reply": reply})

    if lower_message in {"pause", "/pause"}:
        session = session_store.update_channel_session(channel_key, channel_type="teams", status="paused", project_id=project_id)
        reply = f"{session.get('title', 'Session')} is paused. Send resume when you're ready to continue."
        await send_teams_message(relay_url=teams_relay_url, channel_key=channel_key, body=reply)
        return JSONResponse({"ok": True, "reply": reply})

    if lower_message in {"resume", "/resume"}:
        session = session_store.update_channel_session(channel_key, channel_type="teams", status="in_progress", project_id=project_id)
        reply = f"{session.get('title', 'Session')} resumed. Reply in plain language to continue."
        await send_teams_message(relay_url=teams_relay_url, channel_key=channel_key, body=reply)
        return JSONResponse({"ok": True, "reply": reply})

    if lower_message in {"summary", "/summary"}:
        prompt = (
            "Please synthesize this session so far into a concise discovery summary with "
            "business case, workflows, risks, assumptions, dependencies, and the most important gaps."
        )
        history = session_store.get_session_messages(int(session["id"]), limit=history_limit)
        reply = agent.chat(
            api_key=openai_api_key,
            initiative_name=session.get("initiative_name", ""),
            participant_name=session.get("participant_name", ""),
            participant_role=session.get("participant_role", "product"),
            topic=session.get("topic", ""),
            supporting_context=session.get("supporting_context", ""),
            messages=history + [{"role": "user", "content": prompt}],
        )
        session_store.add_session_message(int(session["id"]), "user", prompt)
        session_store.add_session_message(int(session["id"]), "assistant", reply)
        await send_teams_message(relay_url=teams_relay_url, channel_key=channel_key, body=reply)
        return JSONResponse({"ok": True, "reply": reply})

    if command == "role" and value:
        session = session_store.update_channel_session(channel_key, channel_type="teams", participant_role=value, project_id=project_id)
        reply = f"Role updated to {session['participant_role']}."
        await send_teams_message(relay_url=teams_relay_url, channel_key=channel_key, body=reply)
        return JSONResponse({"ok": True, "reply": reply})

    if command == "topic" and value:
        session = session_store.update_channel_session(channel_key, channel_type="teams", topic=value, project_id=project_id)
        reply = f"Topic updated to: {session['topic']}"
        await send_teams_message(relay_url=teams_relay_url, channel_key=channel_key, body=reply)
        return JSONResponse({"ok": True, "reply": reply})

    if command == "initiative" and value:
        session = session_store.update_channel_session(channel_key, channel_type="teams", initiative_name=value, project_id=project_id)
        reply = f"Initiative updated to: {session['initiative_name']}"
        await send_teams_message(relay_url=teams_relay_url, channel_key=channel_key, body=reply)
        return JSONResponse({"ok": True, "reply": reply})

    if not message:
        reply = "I didn't receive any text yet. You can answer in plain language or send 'help'."
        await send_teams_message(relay_url=teams_relay_url, channel_key=channel_key, body=reply)
        return JSONResponse({"ok": True, "reply": reply})

    if session.get("status") == "paused":
        reply = "This session is paused. Send resume when you're ready to continue."
        await send_teams_message(relay_url=teams_relay_url, channel_key=channel_key, body=reply)
        return JSONResponse({"ok": True, "reply": reply})

    session_store.add_session_message(int(session["id"]), "user", message)
    history = session_store.get_session_messages(int(session["id"]), limit=history_limit)
    reply = agent.chat(
        api_key=openai_api_key,
        initiative_name=session.get("initiative_name", ""),
        participant_name=session.get("participant_name", "") or profile_name,
        participant_role=session.get("participant_role", "product"),
        topic=session.get("topic", ""),
        supporting_context=session.get("supporting_context", ""),
        messages=history,
    )
    session_store.add_session_message(int(session["id"]), "assistant", reply)
    await send_teams_message(
        relay_url=teams_relay_url,
        channel_key=channel_key,
        body=reply,
        recipient={
            "teams_upn": teams_upn,
        },
    )
    return JSONResponse({"ok": True, "reply": reply})
