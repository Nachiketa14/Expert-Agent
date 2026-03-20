from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

import httpx
from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, Response
from openai import OpenAI
from pydantic import BaseModel, Field

from app.agent import ExpertAgent
from app.cpr import run_cpr
from app.ingestion import AUDIO_EXTENSIONS, extract_upload_text, transcribe_audio_bytes
from app.session_store import SessionStore
from app.whatsapp import handle_whatsapp_webhook


app = FastAPI(title="Expert Agent", version="0.1.0")
agent = ExpertAgent(model="gpt-4.1")
session_store = SessionStore()
WHATSAPP_OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "")
TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID", "")
TWILIO_ACCOUNT_AUTH_TOKEN = os.getenv("TWILIO_ACCOUNT_AUTH_TOKEN", TWILIO_AUTH_TOKEN)
WHATSAPP_HISTORY_LIMIT = 18


class ChatMessage(BaseModel):
    role: str = Field(pattern="^(user|assistant)$")
    content: str


class ChatRequest(BaseModel):
    api_key: str
    initiative_name: str = ""
    participant_name: str = ""
    participant_role: str = "product"
    topic: str = ""
    supporting_context: str = ""
    messages: list[ChatMessage]


class KeyTestRequest(BaseModel):
    api_key: str


class TwilioTestRequest(BaseModel):
    account_sid: str
    auth_token: str


class SMEProfileRequest(BaseModel):
    name: str
    whatsapp_phone: str
    linkedin_url: str = ""
    title: str = ""
    team: str = ""
    role_mode: str = "product"
    vertical: str = ""
    expertise: str = ""
    notes: str = ""


class SMERecommendationRequest(BaseModel):
    topic: str
    limit: int = 5
    project_id: Optional[int] = None


class ProjectSMERequest(BaseModel):
    sme_profile_id: int
    scope: str = ""
    notes: str = ""


class ProjectRequest(BaseModel):
    name: str
    project_type: str = "full_discovery"
    description: str = ""
    target_issue_id: str = ""
    default_agent: str = "Expert Agent"
    platform_context: str = ""


class ProjectDocumentRequest(BaseModel):
    title: str
    source_type: str = "uploaded"
    content: str


class DiscoverySessionRequest(BaseModel):
    project_id: int
    title: str
    interaction_mode: str = "async"
    channel_type: str = "web"
    channel_key: str = ""
    status: str = "in_progress"
    summary: str = ""
    participant_name: str = ""
    participant_role: str = "product"
    initiative_name: str = ""
    topic: str = ""
    supporting_context: str = ""
    session_id: Optional[int] = None
    sme_profile_id: Optional[int] = None


class KnowledgeEntryRequest(BaseModel):
    project_id: int
    entry_type: str
    title: str
    content: str = ""
    source_session_id: Optional[int] = None
    source_document_id: Optional[int] = None
    source_sme_profile_id: Optional[int] = None
    review_status: str = "draft"
    provenance_note: str = ""


class ArtifactRequest(BaseModel):
    project_id: int
    artifact_type: str
    title: str
    content: str = ""


class CPRRequest(BaseModel):
    topic: str = ""
    initiative_name: str = ""


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/config")
def config() -> dict[str, object]:
    return {
        "manifest": agent.export_session_manifest(),
        "starter_questions": {
            role: agent.starter_questions(role, "")
            for role in [
                "product",
                "game_designer",
                "table_games",
                "cage_operations",
                "finance",
                "compliance",
                "marketing",
                "analytics",
                "architecture",
                "qe",
            ]
        },
    }


@app.post("/api/chat")
def chat(request: ChatRequest) -> dict[str, str]:
    try:
        output = agent.chat(
            api_key=request.api_key,
            initiative_name=request.initiative_name,
            participant_name=request.participant_name,
            participant_role=request.participant_role,
            topic=request.topic,
            supporting_context=request.supporting_context,
            messages=[message.model_dump() for message in request.messages],
        )
    except Exception as exc:  # pragma: no cover - network/API failures
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return {"reply": output}


@app.post("/api/cpr")
def cpr(request: CPRRequest) -> dict[str, str]:
    try:
        return run_cpr(topic=request.topic, initiative_name=request.initiative_name)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"CPR failed: {exc}") from exc


@app.post("/api/test-key")
def test_key(request: KeyTestRequest) -> dict[str, str]:
    if not request.api_key.strip():
        raise HTTPException(status_code=400, detail="API key is required.")

    try:
        client = OpenAI(api_key=request.api_key.strip())
        client.models.list()
    except Exception as exc:  # pragma: no cover - network/API failures
        raise HTTPException(status_code=400, detail=f"Connection failed: {exc}") from exc

    return {"status": "ok", "message": "OpenAI API key is valid."}


@app.post("/api/test-twilio")
async def test_twilio(request: TwilioTestRequest) -> dict[str, str]:
    if not request.account_sid.strip() or not request.auth_token.strip():
        raise HTTPException(status_code=400, detail="Twilio Account SID and Auth Token are required.")

    url = f"https://api.twilio.com/2010-04-01/Accounts/{request.account_sid.strip()}.json"
    try:
        async with httpx.AsyncClient(timeout=20.0, auth=(request.account_sid.strip(), request.auth_token.strip())) as client:
            response = await client.get(url)
            response.raise_for_status()
            payload = response.json()
    except Exception as exc:  # pragma: no cover - network/API failures
        raise HTTPException(status_code=400, detail=f"Twilio connection failed: {exc}") from exc

    friendly_name = payload.get("friendly_name") or request.account_sid.strip()
    return {"status": "ok", "message": f"Twilio connected: {friendly_name}"}


@app.get("/api/whatsapp/session/{phone}")
def whatsapp_session(phone: str) -> dict[str, object]:
    return session_store.export_session(phone)


@app.get("/api/smes")
def list_smes() -> dict[str, object]:
    return {"profiles": session_store.list_smes()}


@app.post("/api/smes")
def upsert_sme(request: SMEProfileRequest) -> dict[str, object]:
    if not request.name.strip():
        raise HTTPException(status_code=400, detail="SME name is required.")
    if not request.whatsapp_phone.strip():
        raise HTTPException(status_code=400, detail="WhatsApp phone number is required.")
    profile = session_store.upsert_sme(**request.model_dump())
    return {"profile": profile}


@app.post("/api/smes/recommend")
def recommend_smes(request: SMERecommendationRequest) -> dict[str, object]:
    if not request.topic.strip():
        raise HTTPException(status_code=400, detail="A topic is required for SME recommendations.")
    return {"profiles": session_store.recommend_smes(request.topic, limit=request.limit, project_id=request.project_id)}


@app.get("/api/projects")
def list_projects() -> dict[str, object]:
    return {"projects": session_store.list_projects()}


@app.post("/api/projects")
def upsert_project(request: ProjectRequest) -> dict[str, object]:
    if not request.name.strip():
        raise HTTPException(status_code=400, detail="Project name is required.")
    project = session_store.upsert_project(**request.model_dump())
    return {"project": project}


@app.get("/api/projects/{project_id}/workspace")
def project_workspace(project_id: int) -> dict[str, object]:
    workspace = session_store.project_workspace(project_id)
    if not workspace:
        raise HTTPException(status_code=404, detail="Project not found.")
    return workspace


@app.get("/api/projects/{project_id}/smes")
def list_project_smes(project_id: int) -> dict[str, object]:
    if not session_store.get_project(project_id):
        raise HTTPException(status_code=404, detail="Project not found.")
    return {"profiles": session_store.list_project_smes(project_id)}


@app.post("/api/projects/{project_id}/smes")
def assign_project_sme(project_id: int, request: ProjectSMERequest) -> dict[str, object]:
    if not session_store.get_project(project_id):
        raise HTTPException(status_code=404, detail="Project not found.")
    if not session_store.get_sme_by_id(request.sme_profile_id):
        raise HTTPException(status_code=404, detail="SME not found.")
    profile = session_store.assign_sme_to_project(
        project_id=project_id,
        sme_profile_id=request.sme_profile_id,
        scope=request.scope,
        notes=request.notes,
    )
    return {"profile": profile}


@app.post("/api/projects/{project_id}/documents")
def add_project_document(project_id: int, request: ProjectDocumentRequest) -> dict[str, object]:
    if not request.title.strip():
        raise HTTPException(status_code=400, detail="Document title is required.")
    if not request.content.strip():
        raise HTTPException(status_code=400, detail="Document content is required.")
    document = session_store.add_project_document(
        project_id=project_id,
        title=request.title,
        source_type=request.source_type,
        content=request.content,
    )
    return {"document": document}


@app.post("/api/sessions")
def upsert_discovery_session(request: DiscoverySessionRequest) -> dict[str, object]:
    if not session_store.get_project(request.project_id):
        raise HTTPException(status_code=404, detail="Project not found.")
    session = session_store.upsert_discovery_session(**request.model_dump())
    return {"session": session}


@app.get("/api/sessions/{session_id}")
def get_discovery_session(session_id: int) -> dict[str, object]:
    session = session_store.get_discovery_session_detail(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
    return {"session": session}


@app.post("/api/knowledge")
def add_knowledge_entry(request: KnowledgeEntryRequest) -> dict[str, object]:
    if not session_store.get_project(request.project_id):
        raise HTTPException(status_code=404, detail="Project not found.")
    if not request.title.strip():
        raise HTTPException(status_code=400, detail="Knowledge title is required.")
    entry = session_store.add_knowledge_entry(**request.model_dump())
    return {"entry": entry}


@app.post("/api/artifacts")
def add_artifact(request: ArtifactRequest) -> dict[str, object]:
    if not session_store.get_project(request.project_id):
        raise HTTPException(status_code=404, detail="Project not found.")
    if not request.title.strip():
        raise HTTPException(status_code=400, detail="Artifact title is required.")
    artifact = session_store.add_project_artifact(**request.model_dump())
    return {"artifact": artifact}


@app.post("/api/extract")
async def extract(
    api_key: str = Form(""),
    files: list[UploadFile] = File(...),
) -> dict[str, object]:
    extracted: list[dict[str, str]] = []
    for upload in files:
        filename = upload.filename or "upload"
        suffix = Path(filename).suffix.lower()
        if suffix in AUDIO_EXTENSIONS:
            if not api_key.strip():
                raise HTTPException(
                    status_code=400,
                    detail="An OpenAI API key is required to transcribe audio files.",
                )
            content = await upload.read()
            try:
                text = transcribe_audio_bytes(
                    api_key=api_key.strip(),
                    filename=filename,
                    content=content,
                )
            except Exception as exc:  # pragma: no cover - network/API failures
                raise HTTPException(status_code=500, detail=f"Audio transcription failed: {exc}") from exc
        else:
            text = extract_upload_text(upload)
        extracted.append({"filename": upload.filename or "upload", "text": text[:20000]})
    return {"files": extracted}


@app.post("/webhooks/twilio/whatsapp")
async def whatsapp_webhook(request: Request) -> Response:
    return await handle_whatsapp_webhook(
        request=request,
        session_store=session_store,
        agent=agent,
        openai_api_key=WHATSAPP_OPENAI_API_KEY,
        twilio_auth_token=TWILIO_AUTH_TOKEN,
        twilio_account_sid=TWILIO_ACCOUNT_SID,
        twilio_account_auth_token=TWILIO_ACCOUNT_AUTH_TOKEN,
        history_limit=WHATSAPP_HISTORY_LIMIT,
    )


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    return """
<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>Expert Agent</title>
    <style>
      :root {
        --bg: #f3efe7;
        --panel: #fffaf2;
        --ink: #1f2937;
        --muted: #6b7280;
        --line: #d6d3d1;
        --accent: #0f766e;
        --accent-2: #134e4a;
      }
      * { box-sizing: border-box; }
      body {
        margin: 0;
        font-family: Georgia, "Times New Roman", serif;
        color: var(--ink);
        background:
          radial-gradient(circle at top left, rgba(15,118,110,0.12), transparent 28%),
          linear-gradient(180deg, #f8f4ec 0%, var(--bg) 100%);
      }
      .topbar {
        display: flex;
        justify-content: space-between;
        align-items: center;
        gap: 16px;
        margin-bottom: 18px;
      }
      main {
        max-width: 1100px;
        margin: 0 auto;
        padding: 32px 20px 48px;
      }
      h1 {
        font-size: clamp(2rem, 3vw, 3rem);
        margin: 0 0 8px;
      }
      .lead {
        max-width: 760px;
        color: var(--muted);
        line-height: 1.5;
        margin-bottom: 24px;
      }
      .ghost {
        width: auto;
        border: 1px solid rgba(15,118,110,0.22);
        background: rgba(255,255,255,0.7);
        color: var(--accent-2);
      }
      .grid {
        display: grid;
        gap: 20px;
        grid-template-columns: 360px 1fr;
      }
      .stack {
        display: grid;
        gap: 20px;
      }
      .panel {
        background: var(--panel);
        border: 1px solid rgba(31,41,55,0.08);
        border-radius: 18px;
        padding: 18px;
        box-shadow: 0 12px 30px rgba(15,23,42,0.06);
      }
      label {
        display: block;
        font-size: 0.9rem;
        margin: 0 0 6px;
      }
      input, textarea, select, button {
        width: 100%;
        font: inherit;
      }
      input, textarea, select {
        border: 1px solid var(--line);
        border-radius: 12px;
        padding: 10px 12px;
        background: white;
        margin-bottom: 12px;
      }
      textarea {
        min-height: 110px;
        resize: vertical;
      }
      button {
        border: 0;
        border-radius: 999px;
        padding: 12px 18px;
        background: var(--accent);
        color: white;
        cursor: pointer;
      }
      button.secondary {
        background: #e7e5e4;
        color: var(--ink);
      }
      .actions {
        display: flex;
        gap: 10px;
      }
      .chat {
        min-height: 640px;
        display: flex;
        flex-direction: column;
      }
      .messages {
        flex: 1;
        overflow: auto;
        padding-right: 6px;
      }
      .roster {
        max-height: 360px;
        overflow: auto;
      }
      .roster-item {
        border: 1px solid rgba(31,41,55,0.08);
        border-radius: 14px;
        padding: 12px 14px;
        background: rgba(255,255,255,0.78);
        margin-bottom: 10px;
      }
      .roster-item strong {
        display: block;
        margin-bottom: 4px;
      }
      .badge {
        display: inline-block;
        font-size: 0.75rem;
        padding: 3px 8px;
        border-radius: 999px;
        background: #e6fffa;
        color: #0f766e;
        margin-top: 6px;
      }
      .msg {
        padding: 14px 16px;
        border-radius: 16px;
        margin-bottom: 12px;
        line-height: 1.45;
        white-space: pre-wrap;
      }
      .assistant { background: #f1f5f9; }
      .user { background: #dff5f1; margin-left: 50px; }
      .meta {
        color: var(--muted);
        font-size: 0.82rem;
        margin-bottom: 12px;
      }
      .status-pill {
        display: inline-flex;
        align-items: center;
        gap: 8px;
        padding: 8px 12px;
        border-radius: 999px;
        background: #f5f5f4;
        font-size: 0.88rem;
      }
      .dot {
        width: 10px;
        height: 10px;
        border-radius: 50%;
        background: #b91c1c;
      }
      .dot.green { background: #15803d; }
      .dot.amber { background: #b45309; }
      .drawer-backdrop {
        position: fixed;
        inset: 0;
        background: rgba(15,23,42,0.28);
        display: none;
      }
      .drawer-backdrop.open { display: block; }
      .drawer {
        position: fixed;
        top: 0;
        right: 0;
        width: min(420px, 100%);
        height: 100%;
        background: #fffaf2;
        box-shadow: -12px 0 30px rgba(15,23,42,0.16);
        transform: translateX(100%);
        transition: transform 180ms ease;
        padding: 24px 20px;
        overflow: auto;
      }
      .drawer.open { transform: translateX(0); }
      .drawer h2 {
        margin-top: 0;
        margin-bottom: 8px;
      }
      .drawer-note {
        color: var(--muted);
        line-height: 1.45;
        margin-bottom: 18px;
      }
      .accordion {
        border: 1px solid rgba(31,41,55,0.08);
        border-radius: 16px;
        background: rgba(255,255,255,0.72);
        margin-bottom: 16px;
        overflow: hidden;
      }
      .accordion summary {
        list-style: none;
        cursor: pointer;
        padding: 16px 18px;
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 12px;
        font-weight: 600;
      }
      .accordion summary::-webkit-details-marker {
        display: none;
      }
      .accordion-body {
        padding: 0 18px 18px;
      }
      .accordion-meta {
        display: flex;
        align-items: center;
        gap: 12px;
      }
      .settings-actions {
        display: flex;
        gap: 10px;
        flex-wrap: wrap;
      }
      .link-row a {
        color: var(--accent-2);
        text-decoration: none;
      }
      @media (max-width: 900px) {
        .grid { grid-template-columns: 1fr; }
        .chat { min-height: 520px; }
      }
    </style>
  </head>
  <body>
    <div id="drawer_backdrop" class="drawer-backdrop"></div>
    <aside id="settings_drawer" class="drawer" aria-hidden="true">
      <h2>API Settings</h2>
      <p class="drawer-note">Store your OpenAI and Twilio credentials locally in this browser, test the connections, and use them for Expert Agent sessions and WhatsApp interviewing.</p>

      <details class="accordion" open>
        <summary>
          <span>OpenAI</span>
          <span class="accordion-meta">
            <span class="status-pill" id="api_status">
              <span id="api_dot" class="dot"></span>
              <span id="api_status_text">Not configured</span>
            </span>
          </span>
        </summary>
        <div class="accordion-body">
          <label for="drawer_api_key">Secret Key</label>
          <input id="drawer_api_key" type="password" placeholder="sk-..." />

          <div class="settings-actions">
            <button id="save_settings_btn" type="button">Save Key</button>
            <button id="test_key_btn" class="secondary" type="button">Test Connection</button>
            <button id="clear_settings_btn" class="secondary" type="button">Clear Key</button>
          </div>

          <div style="height: 18px"></div>

          <div class="link-row">
            <a href="https://platform.openai.com/api-keys" target="_blank" rel="noreferrer">Create or manage OpenAI API keys</a>
          </div>

          <div style="height: 18px"></div>

          <p class="drawer-note">OpenAI’s docs say to create keys in the API dashboard and keep them in a secure location rather than hard-coding them in code or public repositories. Source: <a href="https://platform.openai.com/docs/quickstart/step-2-setup-your-api-key" target="_blank" rel="noreferrer">Developer quickstart</a>, <a href="https://platform.openai.com/docs/guides/production-best-practices/security-and-compliance" target="_blank" rel="noreferrer">Production best practices</a>.</p>
        </div>
      </details>

      <details class="accordion">
        <summary>
          <span>Twilio WhatsApp</span>
          <span class="accordion-meta">
            <span class="status-pill" id="twilio_status">
              <span id="twilio_dot" class="dot"></span>
              <span id="twilio_status_text">Not configured</span>
            </span>
          </span>
        </summary>
        <div class="accordion-body">
          <p class="drawer-note">Store your Twilio credentials locally in this browser, test the connection, and use them when configuring the WhatsApp webhook and media access.</p>

          <label for="drawer_twilio_sid">Account SID</label>
          <input id="drawer_twilio_sid" type="text" placeholder="AC..." />

          <label for="drawer_twilio_token">Auth Token</label>
          <input id="drawer_twilio_token" type="password" placeholder="Twilio auth token" />

          <div class="settings-actions">
            <button id="save_twilio_btn" type="button">Save Twilio</button>
            <button id="test_twilio_btn" class="secondary" type="button">Test Twilio</button>
            <button id="clear_twilio_btn" class="secondary" type="button">Clear Twilio</button>
          </div>

          <div style="height: 18px"></div>

          <div class="link-row">
            <a href="https://console.twilio.com/" target="_blank" rel="noreferrer">Open Twilio Console</a>
          </div>

          <div style="height: 8px"></div>

          <div class="link-row">
            <a href="https://console.twilio.com/us1/develop/sms/try-it-out/whatsapp-learn" target="_blank" rel="noreferrer">Set up WhatsApp in Twilio</a>
          </div>
        </div>
      </details>
    </aside>
    <main>
      <div class="topbar">
        <div>
      <h1>Expert Agent</h1>
      <p class="lead">A conversational discovery agent for capturing SME input and turning it into PRD, SOW, and downstream delivery artifacts. It is tuned for Perfect Pay and ICCP-style platform work, but flexible enough for broader business discovery.</p>
        </div>
        <button id="open_settings_btn" class="ghost" type="button">API Settings</button>
      </div>
      <div class="grid">
        <section class="panel">
          <div class="status-pill" style="margin-bottom: 16px;">
            <span id="inline_api_dot" class="dot"></span>
            <span id="inline_api_status_text">OpenAI not configured</span>
          </div>
          <div class="status-pill" style="margin-bottom: 16px;">
            <span id="inline_twilio_dot" class="dot"></span>
            <span id="inline_twilio_status_text">Twilio not configured</span>
          </div>

          <label for="initiative_name">Initiative</label>
          <input id="initiative_name" type="text" placeholder="Progressive Application Refresh" />

          <label for="participant_name">Participant</label>
          <input id="participant_name" type="text" placeholder="Jane Doe" />

          <label for="participant_role">Participant Role</label>
          <select id="participant_role">
            <option value="product">Product</option>
            <option value="game_designer">Game Designer</option>
            <option value="table_games">Table Games</option>
            <option value="cage_operations">Cage Operations</option>
            <option value="finance">Finance / Accounting</option>
            <option value="compliance">Compliance / Risk</option>
            <option value="marketing">Marketing / Player Experience</option>
            <option value="analytics">Analytics</option>
            <option value="architecture">Engineering / Architecture</option>
            <option value="qe">QE / Support</option>
          </select>

          <label for="topic">Topic</label>
          <input id="topic" type="text" placeholder="Next iteration of the progressive application" />

          <label for="supporting_context">Supporting Context</label>
          <textarea id="supporting_context" placeholder="Paste notes, transcript excerpts, SOP content, or platform context here."></textarea>

          <label for="files">Optional Files (.txt, .md, .docx, .pdf, audio)</label>
          <input id="files" type="file" multiple />
          <div class="meta">Audio transcription supports `mp3`, `mp4`, `mpeg`, `mpga`, `m4a`, `wav`, and `webm`.</div>

          <div class="actions">
            <button id="extract_btn" class="secondary" type="button">Extract Files</button>
            <button id="starter_btn" class="secondary" type="button">Starter Questions</button>
            <button id="recommend_sme_btn" class="secondary" type="button">Recommend SME</button>
          </div>
        </section>

        <section class="panel chat">
          <div class="meta">Use the chat to interview an SME or ask for synthesis once enough detail has been captured.</div>
          <div id="messages" class="messages"></div>
          <label for="user_message">Message</label>
          <textarea id="user_message" placeholder="Describe the topic or answer the agent's questions."></textarea>
          <div class="actions">
            <button id="send_btn" type="button">Send</button>
            <button id="synthesize_btn" class="secondary" type="button">Ask for Draft Outputs</button>
          </div>
        </section>
      </div>
      <div style="height: 20px;"></div>
      <div class="stack">
        <section class="panel">
          <h2 style="margin-top:0;">SME Intake</h2>
          <p class="drawer-note">Create a reusable profile for each SME so WhatsApp interviews can start with the right identity, role, and context.</p>
          <div class="grid" style="grid-template-columns: 1fr 1fr;">
            <div>
              <label for="sme_name">Name</label>
              <input id="sme_name" type="text" placeholder="Jane Doe" />

              <label for="sme_phone">WhatsApp Phone Number</label>
              <input id="sme_phone" type="text" placeholder="whatsapp:+15551234567" />

              <label for="sme_linkedin">LinkedIn Profile</label>
              <input id="sme_linkedin" type="text" placeholder="https://www.linkedin.com/in/..." />

              <label for="sme_title">Title</label>
              <input id="sme_title" type="text" placeholder="Director, Table Games Operations" />

              <label for="sme_team">Team</label>
              <input id="sme_team" type="text" placeholder="Cage Operations" />
            </div>
            <div>
              <label for="sme_role_mode">Role Mode</label>
              <select id="sme_role_mode">
                <option value="product">Product</option>
                <option value="game_designer">Game Designer</option>
                <option value="table_games">Table Games</option>
                <option value="cage_operations">Cage Operations</option>
                <option value="finance">Finance / Accounting</option>
                <option value="compliance">Compliance / Risk</option>
                <option value="marketing">Marketing / Player Experience</option>
                <option value="analytics">Analytics</option>
                <option value="architecture">Engineering / Architecture</option>
                <option value="qe">QE / Support</option>
              </select>

              <label for="sme_vertical">Vertical</label>
              <input id="sme_vertical" type="text" placeholder="Game Studio" />

              <label for="sme_expertise">Expertise</label>
              <textarea id="sme_expertise" placeholder="Progressives, table workflow, dealer prompts, configuration rules"></textarea>

              <label for="sme_notes">Notes</label>
              <textarea id="sme_notes" placeholder="Known context, likely topics, or anything the interviewer should know"></textarea>
            </div>
          </div>
          <div class="actions">
            <button id="save_sme_btn" type="button">Save SME Profile</button>
            <button id="refresh_smes_btn" class="secondary" type="button">Refresh Roster</button>
          </div>
        </section>

        <section class="panel">
          <h2 style="margin-top:0;">SME Roster</h2>
          <div class="meta">Saved profiles can be used to prefill WhatsApp sessions by phone number.</div>
          <div id="sme_roster" class="roster"></div>
        </section>
        <section class="panel">
          <h2 style="margin-top:0;">Topic Match</h2>
          <div class="meta">Best SME suggestions for the current topic.</div>
          <div id="sme_recommendations" class="roster"></div>
        </section>
      </div>
    </main>
    <script>
      const messagesEl = document.getElementById("messages");
      const userMessageEl = document.getElementById("user_message");
      const supportingContextEl = document.getElementById("supporting_context");
      const drawer = document.getElementById("settings_drawer");
      const backdrop = document.getElementById("drawer_backdrop");
      const drawerApiKeyEl = document.getElementById("drawer_api_key");
      const drawerTwilioSidEl = document.getElementById("drawer_twilio_sid");
      const drawerTwilioTokenEl = document.getElementById("drawer_twilio_token");
      const apiStatusTextEl = document.getElementById("api_status_text");
      const apiDotEl = document.getElementById("api_dot");
      const inlineApiStatusTextEl = document.getElementById("inline_api_status_text");
      const inlineApiDotEl = document.getElementById("inline_api_dot");
      const twilioStatusTextEl = document.getElementById("twilio_status_text");
      const twilioDotEl = document.getElementById("twilio_dot");
      const inlineTwilioStatusTextEl = document.getElementById("inline_twilio_status_text");
      const inlineTwilioDotEl = document.getElementById("inline_twilio_dot");
      const smeRosterEl = document.getElementById("sme_roster");
      const smeRecommendationsEl = document.getElementById("sme_recommendations");
      const history = [];
      const OPENAI_STORAGE_KEY = "expert-agent-openai-api-key";
      const TWILIO_SID_STORAGE_KEY = "expert-agent-twilio-account-sid";
      const TWILIO_TOKEN_STORAGE_KEY = "expert-agent-twilio-auth-token";

      function setStatus(state, text) {
        apiStatusTextEl.textContent = text;
        inlineApiStatusTextEl.textContent = text;
        apiDotEl.className = "dot";
        inlineApiDotEl.className = "dot";
        if (state === "green") {
          apiDotEl.classList.add("green");
          inlineApiDotEl.classList.add("green");
        } else if (state === "amber") {
          apiDotEl.classList.add("amber");
          inlineApiDotEl.classList.add("amber");
        }
      }

      function setTwilioStatus(state, text) {
        twilioStatusTextEl.textContent = text;
        inlineTwilioStatusTextEl.textContent = text;
        twilioDotEl.className = "dot";
        inlineTwilioDotEl.className = "dot";
        if (state === "green") {
          twilioDotEl.classList.add("green");
          inlineTwilioDotEl.classList.add("green");
        } else if (state === "amber") {
          twilioDotEl.classList.add("amber");
          inlineTwilioDotEl.classList.add("amber");
        }
      }

      function currentApiKey() {
        return drawerApiKeyEl.value.trim();
      }

      function currentTwilioSid() {
        return drawerTwilioSidEl.value.trim();
      }

      function currentTwilioToken() {
        return drawerTwilioTokenEl.value.trim();
      }

      function openDrawer() {
        drawer.classList.add("open");
        backdrop.classList.add("open");
        drawer.setAttribute("aria-hidden", "false");
      }

      function closeDrawer() {
        drawer.classList.remove("open");
        backdrop.classList.remove("open");
        drawer.setAttribute("aria-hidden", "true");
      }

      function loadSettings() {
        const saved = localStorage.getItem(OPENAI_STORAGE_KEY) || "";
        const twilioSid = localStorage.getItem(TWILIO_SID_STORAGE_KEY) || "";
        const twilioToken = localStorage.getItem(TWILIO_TOKEN_STORAGE_KEY) || "";
        drawerApiKeyEl.value = saved;
        drawerTwilioSidEl.value = twilioSid;
        drawerTwilioTokenEl.value = twilioToken;
        if (saved) {
          setStatus("amber", "Configured, not yet tested");
        } else {
          setStatus("red", "Not configured");
        }
        if (twilioSid && twilioToken) {
          setTwilioStatus("amber", "Configured, not yet tested");
        } else {
          setTwilioStatus("red", "Not configured");
        }
      }

      function saveSettings() {
        const key = currentApiKey();
        if (key) {
          localStorage.setItem(OPENAI_STORAGE_KEY, key);
          setStatus("amber", "Configured, not yet tested");
        } else {
          localStorage.removeItem(OPENAI_STORAGE_KEY);
          setStatus("red", "Not configured");
        }
      }

      function saveTwilioSettings() {
        const sid = currentTwilioSid();
        const token = currentTwilioToken();
        if (sid && token) {
          localStorage.setItem(TWILIO_SID_STORAGE_KEY, sid);
          localStorage.setItem(TWILIO_TOKEN_STORAGE_KEY, token);
          setTwilioStatus("amber", "Configured, not yet tested");
        } else {
          localStorage.removeItem(TWILIO_SID_STORAGE_KEY);
          localStorage.removeItem(TWILIO_TOKEN_STORAGE_KEY);
          setTwilioStatus("red", "Not configured");
        }
      }

      function addMessage(role, content) {
        history.push({ role, content });
        const div = document.createElement("div");
        div.className = `msg ${role}`;
        div.textContent = content;
        messagesEl.appendChild(div);
        messagesEl.scrollTop = messagesEl.scrollHeight;
      }

      function smePayload() {
        return {
          name: document.getElementById("sme_name").value.trim(),
          whatsapp_phone: document.getElementById("sme_phone").value.trim(),
          linkedin_url: document.getElementById("sme_linkedin").value.trim(),
          title: document.getElementById("sme_title").value.trim(),
          team: document.getElementById("sme_team").value.trim(),
          role_mode: document.getElementById("sme_role_mode").value,
          vertical: document.getElementById("sme_vertical").value.trim(),
          expertise: document.getElementById("sme_expertise").value.trim(),
          notes: document.getElementById("sme_notes").value.trim(),
        };
      }

      function renderRoster(profiles) {
        smeRosterEl.innerHTML = "";
        if (!profiles.length) {
          smeRosterEl.innerHTML = "<div class='meta'>No SME profiles saved yet.</div>";
          return;
        }
        for (const profile of profiles) {
          const div = document.createElement("div");
          div.className = "roster-item";
          div.innerHTML = `
            <strong>${profile.name}</strong>
            <div class="meta">${profile.title || ""}${profile.title && profile.team ? " · " : ""}${profile.team || ""}</div>
            <div class="meta">${profile.whatsapp_phone}</div>
            <div class="meta">Role: ${profile.role_mode}${profile.vertical ? " · Vertical: " + profile.vertical : ""}</div>
            ${profile.expertise ? `<div>${profile.expertise}</div>` : ""}
            ${profile.linkedin_url ? `<div class="link-row"><a href="${profile.linkedin_url}" target="_blank" rel="noreferrer">LinkedIn profile</a></div>` : ""}
          `;
          div.addEventListener("click", () => {
            document.getElementById("sme_name").value = profile.name || "";
            document.getElementById("sme_phone").value = profile.whatsapp_phone || "";
            document.getElementById("sme_linkedin").value = profile.linkedin_url || "";
            document.getElementById("sme_title").value = profile.title || "";
            document.getElementById("sme_team").value = profile.team || "";
            document.getElementById("sme_role_mode").value = profile.role_mode || "product";
            document.getElementById("sme_vertical").value = profile.vertical || "";
            document.getElementById("sme_expertise").value = profile.expertise || "";
            document.getElementById("sme_notes").value = profile.notes || "";
          });
          smeRosterEl.appendChild(div);
        }
      }

      function loadSMEIntoSession(profile) {
        document.getElementById("participant_name").value = profile.name || "";
        document.getElementById("participant_role").value = profile.role_mode || "product";
        const existingContext = supportingContextEl.value.trim();
        const profileContext = [
          profile.title ? `Title: ${profile.title}` : "",
          profile.team ? `Team: ${profile.team}` : "",
          profile.vertical ? `Vertical: ${profile.vertical}` : "",
          profile.expertise ? `Expertise: ${profile.expertise}` : "",
          profile.notes ? `Notes: ${profile.notes}` : "",
          profile.linkedin_url ? `LinkedIn: ${profile.linkedin_url}` : "",
        ].filter(Boolean).join("\\n");
        supportingContextEl.value = existingContext
          ? `${profileContext}\\n\\n${existingContext}`
          : profileContext;
      }

      function renderRecommendations(profiles) {
        smeRecommendationsEl.innerHTML = "";
        if (!profiles.length) {
          smeRecommendationsEl.innerHTML = "<div class='meta'>No recommendation yet. Enter a topic and click Recommend SME.</div>";
          return;
        }
        for (const profile of profiles) {
          const div = document.createElement("div");
          div.className = "roster-item";
          div.innerHTML = `
            <strong>${profile.name}</strong>
            <div class="meta">${profile.title || ""}${profile.title && profile.vertical ? " · " : ""}${profile.vertical || ""}</div>
            <div>${profile.expertise || ""}</div>
            <div class="badge">Match score: ${profile.match_score || 0}</div>
          `;
          div.addEventListener("click", () => {
            loadSMEIntoSession(profile);
            addMessage("assistant", `Loaded SME context for ${profile.name} into this intake session.`);
          });
          smeRecommendationsEl.appendChild(div);
        }
      }

      async function refreshSMEs() {
        const response = await fetch("/api/smes");
        const data = await response.json();
        renderRoster(data.profiles || []);
      }

      async function recommendSMEs() {
        const topic = document.getElementById("topic").value.trim();
        if (!topic) {
          addMessage("assistant", "Add a topic first so I can recommend the best SME.");
          return;
        }
        const response = await fetch("/api/smes/recommend", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ topic, limit: 5 }),
        });
        const data = await response.json();
        if (!response.ok) {
          addMessage("assistant", data.detail || "Could not generate SME recommendations.");
          return;
        }
        renderRecommendations(data.profiles || []);
      }

      function payload() {
        return {
          api_key: currentApiKey(),
          initiative_name: document.getElementById("initiative_name").value.trim(),
          participant_name: document.getElementById("participant_name").value.trim(),
          participant_role: document.getElementById("participant_role").value,
          topic: document.getElementById("topic").value.trim(),
          supporting_context: supportingContextEl.value,
          messages: history,
        };
      }

      async function sendCurrentMessage(textOverride) {
        const message = (textOverride || userMessageEl.value).trim();
        if (!message) return;
        if (message === "CPR") {
          addMessage("user", "CPR");
          userMessageEl.value = "";
          const response = await fetch("/api/cpr", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              topic: document.getElementById("topic").value.trim(),
              initiative_name: document.getElementById("initiative_name").value.trim(),
            }),
          });
          const data = await response.json();
          addMessage("assistant", data.message || data.detail || "CPR finished.");
          return;
        }
        if (!currentApiKey()) {
          setStatus("red", "Not configured");
          openDrawer();
          addMessage("assistant", "Please add and save an OpenAI API key in API Settings before starting the session.");
          return;
        }
        if (!document.getElementById("participant_name").value.trim()) {
          addMessage("assistant", "Please load or create an SME profile before starting the intake session.");
          return;
        }
        addMessage("user", message);
        userMessageEl.value = "";

        const response = await fetch("/api/chat", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload()),
        });
        const data = await response.json();
        if (!response.ok) {
          setStatus("red", "Connection failed");
          addMessage("assistant", data.detail || "Request failed.");
          return;
        }
        setStatus("green", "Connected");
        addMessage("assistant", data.reply || "No response returned.");
      }

      document.getElementById("send_btn").addEventListener("click", () => sendCurrentMessage());
      document.getElementById("open_settings_btn").addEventListener("click", openDrawer);
      backdrop.addEventListener("click", closeDrawer);
      document.getElementById("save_settings_btn").addEventListener("click", () => {
        saveSettings();
        closeDrawer();
      });
      document.getElementById("clear_settings_btn").addEventListener("click", () => {
        drawerApiKeyEl.value = "";
        saveSettings();
      });
      document.getElementById("save_twilio_btn").addEventListener("click", () => {
        saveTwilioSettings();
      });
      document.getElementById("clear_twilio_btn").addEventListener("click", () => {
        drawerTwilioSidEl.value = "";
        drawerTwilioTokenEl.value = "";
        saveTwilioSettings();
      });
      document.getElementById("test_key_btn").addEventListener("click", async () => {
        const key = currentApiKey();
        if (!key) {
          setStatus("red", "Not configured");
          return;
        }
        setStatus("amber", "Testing connection");
        const response = await fetch("/api/test-key", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ api_key: key }),
        });
        const data = await response.json();
        if (response.ok) {
          setStatus("green", "Connected");
        } else {
          setStatus("red", data.detail || "Connection failed");
        }
      });
      document.getElementById("test_twilio_btn").addEventListener("click", async () => {
        const account_sid = currentTwilioSid();
        const auth_token = currentTwilioToken();
        if (!account_sid || !auth_token) {
          setTwilioStatus("red", "Not configured");
          return;
        }
        setTwilioStatus("amber", "Testing connection");
        const response = await fetch("/api/test-twilio", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ account_sid, auth_token }),
        });
        const data = await response.json();
        if (response.ok) {
          setTwilioStatus("green", data.message || "Connected");
        } else {
          setTwilioStatus("red", data.detail || "Connection failed");
        }
      });
      document.getElementById("synthesize_btn").addEventListener("click", () => {
        sendCurrentMessage("Please synthesize what we have so far into a product brief, PRD outline, SOW summary, and downstream delivery package with gaps called out clearly.");
      });
      document.getElementById("starter_btn").addEventListener("click", async () => {
        const role = document.getElementById("participant_role").value;
        const topic = document.getElementById("topic").value.trim();
        const response = await fetch("/api/config");
        const data = await response.json();
        const questions = data.starter_questions?.[role] || [];
        addMessage("assistant", "Starter questions:\\n- " + questions.join("\\n- "));
        if (topic) {
          addMessage("assistant", `We can use those to explore: ${topic}`);
        }
      });
      document.getElementById("recommend_sme_btn").addEventListener("click", recommendSMEs);
      document.getElementById("extract_btn").addEventListener("click", async () => {
        const input = document.getElementById("files");
        if (!input.files.length) return;
        const form = new FormData();
        for (const file of input.files) form.append("files", file);
        form.append("api_key", currentApiKey());
        const response = await fetch("/api/extract", { method: "POST", body: form });
        const data = await response.json();
        if (!response.ok) {
          addMessage("assistant", data.detail || "File extraction failed.");
          return;
        }
        const text = (data.files || []).map((item) => `FILE: ${item.filename}\\n${item.text}`).join("\\n\\n");
        supportingContextEl.value = supportingContextEl.value ? supportingContextEl.value + "\\n\\n" + text : text;
        addMessage("assistant", "I processed the uploaded files and appended the extracted text or transcript to Supporting Context.");
      });
      document.getElementById("save_sme_btn").addEventListener("click", async () => {
        const response = await fetch("/api/smes", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(smePayload()),
        });
        const data = await response.json();
        if (!response.ok) {
          addMessage("assistant", data.detail || "Could not save SME profile.");
          return;
        }
        addMessage("assistant", `Saved SME profile for ${data.profile.name}.`);
        loadSMEIntoSession(data.profile);
        await refreshSMEs();
        await recommendSMEs();
      });
      document.getElementById("refresh_smes_btn").addEventListener("click", refreshSMEs);
      loadSettings();
      refreshSMEs();
      renderRecommendations([]);
    </script>
  </body>
</html>
"""
