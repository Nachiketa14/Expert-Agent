from __future__ import annotations

import inspect
from typing import Optional, Tuple

import httpx
from fastapi import HTTPException, Request
from fastapi.responses import Response
from twilio.request_validator import RequestValidator
from twilio.twiml.messaging_response import MessagingResponse

from app.ingestion import transcribe_audio_bytes


def twilio_request_valid(request: Request, form_data: dict[str, str], auth_token: str) -> bool:
    if not auth_token:
        return True
    signature = request.headers.get("X-Twilio-Signature", "")
    validator = RequestValidator(auth_token)
    return validator.validate(str(request.url), form_data, signature)


def format_whatsapp_help() -> str:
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


def parse_whatsapp_command(body: str) -> Tuple[Optional[str], Optional[str]]:
    if ":" not in body:
        return None, None
    command, value = body.split(":", 1)
    return command.strip().lower(), value.strip()


async def download_twilio_media(url: str, *, account_sid: str = "", auth_token: str = "") -> bytes:
    auth = (account_sid, auth_token) if account_sid and auth_token else None
    async with httpx.AsyncClient(timeout=30.0, auth=auth) as client:
        response = await client.get(url)
        response.raise_for_status()
        return response.content


async def send_whatsapp_message(
    *,
    account_sid: str,
    auth_token: str,
    from_number: str,
    to_number: str,
    body: str,
) -> dict[str, object]:
    if not account_sid or not auth_token:
        raise HTTPException(status_code=400, detail="Twilio sending is not configured on the server.")
    from_value = from_number if from_number.startswith("whatsapp:") else f"whatsapp:{from_number}"
    to_value = to_number if to_number.startswith("whatsapp:") else f"whatsapp:{to_number}"
    url = f"https://api.twilio.com/2010-04-01/Accounts/{account_sid}/Messages.json"
    async with httpx.AsyncClient(timeout=30.0, auth=(account_sid, auth_token)) as client:
        response = await client.post(
            url,
            data={
                "From": from_value,
                "To": to_value,
                "Body": body,
            },
        )
        response.raise_for_status()
        return response.json()


async def handle_whatsapp_webhook(
    *,
    request: Request,
    session_store,
    agent,
    openai_api_key: str,
    twilio_auth_token: str,
    twilio_account_sid: str,
    twilio_account_auth_token: str,
    history_limit: int,
    media_downloader=None,
    audio_transcriber=None,
) -> Response:
    media_downloader = media_downloader or download_twilio_media
    audio_transcriber = audio_transcriber or transcribe_audio_bytes
    form = await request.form()
    form_data = {key: str(value) for key, value in form.items()}

    if not twilio_request_valid(request, form_data, twilio_auth_token):
        raise HTTPException(status_code=403, detail="Invalid Twilio signature.")

    from_number = form_data.get("From", "")
    body = (form_data.get("Body") or "").strip()
    profile_name = form_data.get("ProfileName", "")
    num_media = int(form_data.get("NumMedia", "0") or "0")

    if not from_number:
        raise HTTPException(status_code=400, detail="Missing From number.")

    session = session_store.get_session(from_number)
    if profile_name and not session.get("participant_name"):
        session = session_store.update_session(from_number, participant_name=profile_name)

    response = MessagingResponse()

    if not openai_api_key:
        response.message("WhatsApp interviewing is not configured yet. Set OPENAI_API_KEY on the server first.")
        return Response(content=str(response), media_type="application/xml")

    lower_body = body.lower()
    command, value = parse_whatsapp_command(body)

    if lower_body in {"help", "menu", "start", "/start"}:
        response.message(format_whatsapp_help())
        return Response(content=str(response), media_type="application/xml")

    if lower_body in {"reset", "/reset"}:
        session_store.reset_session(from_number)
        response.message("Session reset. Send 'role: ...' and 'topic: ...' when you're ready, or just start talking.")
        return Response(content=str(response), media_type="application/xml")

    if lower_body in {"pause", "/pause"}:
        session = session_store.update_session(from_number, status="paused")
        response.message(f"{session.get('title', 'Session')} is paused. Send resume when you're ready to continue.")
        return Response(content=str(response), media_type="application/xml")

    if lower_body in {"resume", "/resume"}:
        session = session_store.update_session(from_number, status="in_progress")
        response.message(f"{session.get('title', 'Session')} resumed. Reply in plain language to continue.")
        return Response(content=str(response), media_type="application/xml")

    if lower_body in {"summary", "/summary"}:
        prompt = (
            "Please synthesize this session so far into a concise discovery summary with "
            "business case, workflows, risks, assumptions, dependencies, and the most important gaps."
        )
        history = session_store.get_messages(from_number, history_limit)
        reply = agent.chat(
            api_key=openai_api_key,
            initiative_name=session.get("initiative_name", ""),
            participant_name=session.get("participant_name", ""),
            participant_role=session.get("participant_role", "product"),
            topic=session.get("topic", ""),
            supporting_context=session.get("supporting_context", ""),
            messages=history + [{"role": "user", "content": prompt}],
        )
        session_store.add_message(from_number, "user", prompt)
        session_store.add_message(from_number, "assistant", reply)
        response.message(reply[:1500])
        return Response(content=str(response), media_type="application/xml")

    if command == "role" and value:
        session = session_store.update_session(from_number, participant_role=value)
        response.message(f"Role updated to {session['participant_role']}.")
        return Response(content=str(response), media_type="application/xml")

    if command == "topic" and value:
        session = session_store.update_session(from_number, topic=value)
        response.message(f"Topic updated to: {session['topic']}")
        return Response(content=str(response), media_type="application/xml")

    if command == "initiative" and value:
        session = session_store.update_session(from_number, initiative_name=value)
        response.message(f"Initiative updated to: {session['initiative_name']}")
        return Response(content=str(response), media_type="application/xml")

    supporting_context = session.get("supporting_context", "")
    if num_media > 0:
        media_summaries: list[str] = []
        for index in range(num_media):
            media_url = form_data.get(f"MediaUrl{index}", "")
            media_content_type = form_data.get(f"MediaContentType{index}", "")
            if not media_url:
                continue
            try:
                download_result = media_downloader(
                    media_url,
                    account_sid=twilio_account_sid,
                    auth_token=twilio_account_auth_token,
                )
                content = await download_result if inspect.isawaitable(download_result) else download_result
                if media_content_type.startswith("audio/"):
                    extension = media_content_type.split("/")[-1]
                    transcript = audio_transcriber(
                        api_key=openai_api_key,
                        filename=f"whatsapp-audio-{index}.{extension}",
                        content=content,
                    )
                    media_summaries.append(f"Audio transcript {index + 1}: {transcript}")
                else:
                    media_summaries.append(f"Received media {index + 1} with content type {media_content_type}.")
            except Exception as exc:  # pragma: no cover - network/API failures
                media_summaries.append(f"Media {index + 1} could not be processed: {exc}")
        if media_summaries:
            supporting_context = (supporting_context + "\n\n" + "\n".join(media_summaries)).strip()
            session = session_store.update_session(from_number, supporting_context=supporting_context)

    if not body and num_media > 0:
        body = "Please use the uploaded media as input for this interview."

    if not body:
        response.message("I didn't receive any text yet. You can answer in plain language or send 'help'.")
        return Response(content=str(response), media_type="application/xml")

    if session.get("status") == "paused":
        response.message("This session is paused. Send resume when you're ready to continue.")
        return Response(content=str(response), media_type="application/xml")

    session_store.add_message(from_number, "user", body)
    history = session_store.get_messages(from_number, history_limit)
    reply = agent.chat(
        api_key=openai_api_key,
        initiative_name=session.get("initiative_name", ""),
        participant_name=session.get("participant_name", "") or profile_name,
        participant_role=session.get("participant_role", "product"),
        topic=session.get("topic", ""),
        supporting_context=session.get("supporting_context", ""),
        messages=history,
    )
    session_store.add_message(from_number, "assistant", reply)
    response.message(reply[:1500])
    return Response(content=str(response), media_type="application/xml")
