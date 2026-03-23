from __future__ import annotations

import mimetypes
import uuid
from pathlib import Path
from typing import Optional

import httpx
from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, Response
from openai import OpenAI
from pydantic import BaseModel, Field

from app.agent import ExpertAgent
from app.artifacts import build_artifact_content
from app.config import settings
from app.confluence_publish import create_artifact_page_in_confluence, extract_confluence_target, publish_artifact_to_confluence
from app.cpr import run_cpr
from app.decomposition import build_decomposition_package
from app.ingestion import AUDIO_EXTENSIONS, extract_upload_text, transcribe_audio_bytes
from app.jira_publish import publish_change_request_to_jira, validate_jira_issue_access
from app.retrieval import project_context_manifest, query_project_context
from app.review_rubric import rubric_payload
from app.session_store import SessionStore, UPLOADS_DIR
from app.testing import build_testing_package
from app.whatsapp import handle_whatsapp_webhook


app = FastAPI(title="Expert Agent", version="0.1.0")
agent = ExpertAgent(model="gpt-4.1")
session_store = SessionStore()
WHATSAPP_OPENAI_API_KEY = settings.openai_api_key
TWILIO_AUTH_TOKEN = settings.twilio_auth_token
TWILIO_ACCOUNT_SID = settings.twilio_account_sid
TWILIO_ACCOUNT_AUTH_TOKEN = settings.twilio_account_auth_token
JIRA_BASE_URL = settings.jira_base_url
JIRA_EMAIL = settings.jira_email
JIRA_API_TOKEN = settings.jira_api_token
JIRA_CUSTOMER_FIELD_ID = settings.jira_customer_field_id
CONFLUENCE_BASE_URL = settings.confluence_base_url
CONFLUENCE_EMAIL = settings.confluence_email
CONFLUENCE_API_TOKEN = settings.confluence_api_token
WHATSAPP_HISTORY_LIMIT = settings.whatsapp_history_limit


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
    id: Optional[int] = None
    name: str
    whatsapp_phone: str = ""
    email: str = ""
    linkedin_content: str = ""
    title: str = ""
    organization: str = ""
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
    creator: str = ""
    collaborators: list[str] = Field(default_factory=list)
    plan_id: str = ""
    confluence_page_url: str = ""
    cr_id: str = ""
    target_issue_id: str = ""
    default_agent: str = "Expert Agent"
    platform_context: str = ""
    organizations: list[str] = Field(default_factory=list)
    verticals: list[str] = Field(default_factory=list)


class ProjectDocumentRequest(BaseModel):
    document_id: Optional[int] = None
    title: str
    source_type: str = "uploaded"
    content: str


def _store_upload_file(upload: UploadFile) -> tuple[str, str, str]:
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    suffix = Path(upload.filename or "").suffix
    stored_name = f"{uuid.uuid4().hex}{suffix}"
    stored_path = UPLOADS_DIR / stored_name
    upload.file.seek(0)
    stored_path.write_bytes(upload.file.read())
    mime_type = upload.content_type or mimetypes.guess_type(upload.filename or "")[0] or "application/octet-stream"
    return upload.filename or stored_name, mime_type, str(stored_path)


def _remove_document_file(document: dict[str, object] | None) -> None:
    if not document:
        return
    storage_path = str(document.get("storage_path") or "").strip()
    if not storage_path:
        return
    path = Path(storage_path)
    if path.exists():
        path.unlink()


def _build_artifact_content(artifact_type: str, workspace: dict[str, object], api_key: str) -> str:
    synthesis_key = api_key.strip() or settings.openai_api_key
    if synthesis_key:
        return agent.synthesize_artifact(
            api_key=synthesis_key,
            artifact_type=artifact_type,
            workspace=workspace,
        )
    return build_artifact_content(workspace, artifact_type)


class DiscoverySessionRequest(BaseModel):
    project_id: int
    title: str
    session_timestamp: str = ""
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


class SessionInterviewRequest(BaseModel):
    api_key: str = ""
    message: str = ""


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
    review_status: str = "draft"
    generation_status: str = "stale"
    refresh_note: str = ""
    target_url: str = ""


class ArtifactRefreshRequest(BaseModel):
    refresh_note: str = ""
    target_url: str = ""
    api_key: str = ""


class ConfluencePublishRequest(BaseModel):
    page_url: str
    api_key: str = ""


class ArtifactTargetUrlRequest(BaseModel):
    target_url: str = ""


class ArtifactReviewRequest(BaseModel):
    review_status: str
    refresh_note: str = ""


class DecompositionRequest(BaseModel):
    refresh_note: str = ""


class ArtifactReviewFeedbackRequest(BaseModel):
    reviewer_name: str = ""
    business_clarity: int = 0
    completeness: int = 0
    granularity: int = 0
    ambiguity: int = 0
    traceability: int = 0
    delivery_usefulness: int = 0
    qe_automation_readiness: int = 0
    notes: str = ""


class TestingPackageRequest(BaseModel):
    refresh_note: str = ""


class JiraPublishRequest(BaseModel):
    pass


class JiraValidateRequest(BaseModel):
    pass


class CPRRequest(BaseModel):
    topic: str = ""
    initiative_name: str = ""


class ContextQueryRequest(BaseModel):
    query: str
    scopes: list[str] = Field(default_factory=list)
    limit: int = 8


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/config")
def config() -> dict[str, object]:
    return {
        "manifest": agent.export_session_manifest(),
        "runtime": settings.public_runtime(),
        "artifact_review_rubric": rubric_payload(),
        "starter_questions": {
            role: agent.starter_questions(role, "")
            for role in [
                "product",
                "game_designer",
                "table_games",
                "cage_operations",
                "finance",
                "player_development",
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
    if not request.organization.strip():
        raise HTTPException(status_code=400, detail="Organization is required.")
    if not request.email.strip():
        raise HTTPException(status_code=400, detail="Email is required.")
    if "@" not in request.email:
        raise HTTPException(status_code=400, detail="A valid email address is required.")
    if not request.vertical.strip():
        raise HTTPException(status_code=400, detail="Vertical is required.")
    if not request.expertise.strip():
        raise HTTPException(status_code=400, detail="Expertise is required.")
    payload = request.model_dump()
    payload["profile_id"] = payload.pop("id", None)
    profile = session_store.upsert_sme(**payload)
    return {"profile": profile}


@app.delete("/api/projects/{project_id}/smes/{sme_profile_id}")
def delete_project_sme(project_id: int, sme_profile_id: int) -> dict[str, object]:
    if not session_store.get_project(project_id):
        raise HTTPException(status_code=404, detail="Project not found.")
    if not session_store.get_sme_by_id(sme_profile_id):
        raise HTTPException(status_code=404, detail="SME not found.")
    return session_store.delete_project_sme(project_id, sme_profile_id)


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


@app.delete("/api/projects/{project_id}")
def delete_project(project_id: int) -> dict[str, object]:
    if not session_store.get_project(project_id):
        raise HTTPException(status_code=404, detail="Project not found.")
    return session_store.delete_project(project_id)


@app.get("/api/projects/{project_id}/workspace")
def project_workspace(project_id: int) -> dict[str, object]:
    workspace = session_store.project_workspace(project_id)
    if not workspace:
        raise HTTPException(status_code=404, detail="Project not found.")
    return workspace


@app.get("/api/projects/{project_id}/context/manifest")
def project_context(project_id: int) -> dict[str, object]:
    workspace = session_store.project_workspace(project_id)
    if not workspace:
        raise HTTPException(status_code=404, detail="Project not found.")
    return project_context_manifest(workspace)


@app.post("/api/projects/{project_id}/context/query")
def project_context_query(project_id: int, request: ContextQueryRequest) -> dict[str, object]:
    workspace = session_store.project_workspace(project_id)
    if not workspace:
        raise HTTPException(status_code=404, detail="Project not found.")
    if not request.query.strip():
        raise HTTPException(status_code=400, detail="Query text is required.")
    return query_project_context(
        workspace,
        request.query,
        scopes=request.scopes,
        limit=request.limit,
    )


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
    if request.document_id:
        existing = session_store.get_project_document(request.document_id)
        if not existing or int(existing["project_id"]) != project_id:
            raise HTTPException(status_code=404, detail="Document not found.")
        document = session_store.update_project_document(
            request.document_id,
            title=request.title,
            source_type=request.source_type,
            content=request.content,
            file_name=existing.get("file_name", ""),
            mime_type=existing.get("mime_type", ""),
            storage_path=existing.get("storage_path", ""),
        )
    else:
        document = session_store.add_project_document(
            project_id=project_id,
            title=request.title,
            source_type=request.source_type,
            content=request.content,
        )
    return {"document": document}


@app.post("/api/projects/{project_id}/documents/upload")
async def add_uploaded_project_document(
    project_id: int,
    file: UploadFile = File(...),
    title: str = Form(""),
    source_type: str = Form("uploaded_document"),
    content: str = Form(""),
    document_id: Optional[int] = Form(None),
) -> dict[str, object]:
    if not session_store.get_project(project_id):
        raise HTTPException(status_code=404, detail="Project not found.")
    file_name, mime_type, storage_path = _store_upload_file(file)
    document_title = title.strip() or Path(file_name).stem
    document_content = content.strip() or extract_upload_text(file)
    if document_id:
        existing = session_store.get_project_document(document_id)
        if not existing or int(existing["project_id"]) != project_id:
            raise HTTPException(status_code=404, detail="Document not found.")
        _remove_document_file(existing)
        document = session_store.update_project_document(
            document_id,
            title=document_title,
            source_type=source_type,
            content=document_content,
            file_name=file_name,
            mime_type=mime_type,
            storage_path=storage_path,
        )
    else:
        document = session_store.add_project_document(
            project_id=project_id,
            title=document_title,
            source_type=source_type,
            content=document_content,
            file_name=file_name,
            mime_type=mime_type,
            storage_path=storage_path,
        )
    return {"document": document}


@app.delete("/api/documents/{document_id}")
def delete_project_document(document_id: int) -> dict[str, object]:
    document = session_store.get_project_document(document_id)
    if not document:
        raise HTTPException(status_code=404, detail="Document not found.")
    _remove_document_file(document)
    return session_store.delete_project_document(document_id)


@app.get("/api/documents/{document_id}/file")
def get_project_document_file(document_id: int):
    document = session_store.get_project_document(document_id)
    if not document:
        raise HTTPException(status_code=404, detail="Document not found.")
    storage_path = str(document.get("storage_path") or "").strip()
    if not storage_path:
        raise HTTPException(status_code=404, detail="No uploaded file is stored for this source material.")
    path = Path(storage_path)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Stored file is no longer available.")
    return FileResponse(
        path,
        media_type=str(document.get("mime_type") or None),
        filename=str(document.get("file_name") or path.name),
        content_disposition_type="inline",
    )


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


@app.post("/api/sessions/{session_id}/interview")
def continue_session_interview(session_id: int, request: SessionInterviewRequest) -> dict[str, object]:
    session = session_store.get_discovery_session_detail(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")

    api_key = request.api_key.strip() or settings.openai_api_key
    if not api_key:
        raise HTTPException(status_code=400, detail="OpenAI API key is not configured.")

    workspace = session_store.project_workspace(int(session["project_id"]))
    if not workspace:
        raise HTTPException(status_code=404, detail="Project not found.")

    history = list(session.get("messages", []))
    prompt = request.message.strip() or "Begin the interview. Ask the first question only."
    if request.message.strip():
        session_store.add_session_message(session_id, "user", request.message.strip())
        history.append({"role": "user", "content": request.message.strip()})

    documents = workspace.get("documents", [])[:6]
    doc_context = "\n".join(
        f"- {document.get('title', 'Untitled source')} ({document.get('source_type', 'source')})"
        for document in documents
    )
    enhanced_context = "\n\n".join(
        part
        for part in [
            str(session.get("supporting_context", "")).strip(),
            f"Project summary: {workspace['project'].get('description', '')}".strip(),
            f"Source materials in scope:\n{doc_context}" if doc_context else "",
        ]
        if part
    )

    try:
        reply = agent.chat(
            api_key=api_key,
            initiative_name=str(session.get("initiative_name", "") or workspace["project"].get("name", "")),
            participant_name=str(session.get("participant_name", "") or "SME"),
            participant_role=str(session.get("participant_role", "") or "product"),
            topic=str(session.get("topic", "") or workspace["project"].get("name", "")),
            supporting_context=enhanced_context,
            messages=history + ([] if request.message.strip() else [{"role": "user", "content": prompt}]),
        )
    except Exception as exc:  # pragma: no cover
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    session_store.add_session_message(session_id, "assistant", reply)
    updated = session_store.get_discovery_session_detail(session_id)
    return {"session": updated, "reply": reply}


@app.delete("/api/sessions/{session_id}")
def delete_discovery_session(session_id: int) -> dict[str, object]:
    if not session_store.get_discovery_session_detail(session_id):
        raise HTTPException(status_code=404, detail="Session not found.")
    return session_store.delete_discovery_session(session_id)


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


@app.delete("/api/artifacts/{artifact_id}")
def delete_artifact(artifact_id: int) -> dict[str, object]:
    if not session_store.get_project_artifact(artifact_id):
        raise HTTPException(status_code=404, detail="Artifact not found.")
    return session_store.delete_project_artifact(artifact_id)


@app.post("/api/artifacts/{artifact_id}/refresh")
def refresh_artifact(artifact_id: int, request: ArtifactRefreshRequest) -> dict[str, object]:
    artifact = session_store.get_project_artifact(artifact_id)
    if not artifact:
        raise HTTPException(status_code=404, detail="Artifact not found.")

    workspace = session_store.project_workspace(artifact["project_id"])
    if not workspace:
        raise HTTPException(status_code=404, detail="Project not found.")

    content = _build_artifact_content(artifact["artifact_type"], workspace, request.api_key)
    updated = session_store.update_project_artifact(
        artifact_id,
        content=content,
        review_status="needs_review",
        generation_status="current",
        refresh_note=request.refresh_note,
        target_url=request.target_url,
        mark_generated=True,
    )
    return {"artifact": updated}


@app.post("/api/artifacts/{artifact_id}/publish/confluence")
async def publish_artifact_confluence(artifact_id: int, request: ConfluencePublishRequest) -> dict[str, object]:
    artifact = session_store.get_project_artifact(artifact_id)
    if not artifact:
        raise HTTPException(status_code=404, detail="Artifact not found.")
    if not request.page_url.strip():
        raise HTTPException(status_code=400, detail="A Confluence page URL is required.")
    if not CONFLUENCE_BASE_URL or not CONFLUENCE_EMAIL or not CONFLUENCE_API_TOKEN:
        raise HTTPException(status_code=400, detail="Confluence publish is not configured on the server.")
    workspace = session_store.project_workspace(artifact["project_id"])
    if not workspace:
        raise HTTPException(status_code=404, detail="Project not found.")

    content = _build_artifact_content(artifact["artifact_type"], workspace, request.api_key)
    artifact = session_store.update_project_artifact(
        artifact_id,
        content=content,
        review_status="needs_review",
        generation_status="current",
        refresh_note="Published to Confluence from the current project knowledge model.",
        mark_generated=True,
    )

    destination_url = request.page_url.strip()
    saved_publish_url = artifact.get("target_url", "").strip()
    publish_url = destination_url or saved_publish_url
    if artifact["artifact_type"] == "prd":
        page_title = f"PRD: {workspace['project']['name']}"
    else:
        page_title = f"{workspace['project']['name']} - {artifact['title']}"

    try:
        if saved_publish_url:
            saved_target_type, _ = extract_confluence_target(saved_publish_url)
        else:
            saved_target_type = ""
        if publish_url:
            target_type, _ = extract_confluence_target(publish_url)
            if saved_target_type == "page" and target_type != "page":
                result = await publish_artifact_to_confluence(
                    base_url=CONFLUENCE_BASE_URL,
                    email=CONFLUENCE_EMAIL,
                    api_token=CONFLUENCE_API_TOKEN,
                    artifact=artifact,
                    page_url=saved_publish_url,
                )
            elif target_type == "page":
                result = await publish_artifact_to_confluence(
                    base_url=CONFLUENCE_BASE_URL,
                    email=CONFLUENCE_EMAIL,
                    api_token=CONFLUENCE_API_TOKEN,
                    artifact=artifact,
                    page_url=publish_url,
                )
            else:
                result = await create_artifact_page_in_confluence(
                    base_url=CONFLUENCE_BASE_URL,
                    email=CONFLUENCE_EMAIL,
                    api_token=CONFLUENCE_API_TOKEN,
                    artifact=artifact,
                    destination_url=publish_url,
                    page_title=page_title,
                )
        else:
            result = await create_artifact_page_in_confluence(
                base_url=CONFLUENCE_BASE_URL,
                email=CONFLUENCE_EMAIL,
                api_token=CONFLUENCE_API_TOKEN,
                artifact=artifact,
                destination_url=destination_url,
                page_title=page_title,
            )
    except httpx.HTTPStatusError as exc:
        raise HTTPException(status_code=400, detail=f"Confluence publish failed: {exc.response.text}") from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Confluence publish failed: {exc}") from exc

    updated = session_store.update_project_artifact(
        artifact_id,
        target_url=result.get("page_url", destination_url),
        mark_generated=True,
    )
    return {"artifact": updated, "publish_result": result}


@app.post("/api/artifacts/{artifact_id}/target-url")
def save_artifact_target_url(artifact_id: int, request: ArtifactTargetUrlRequest) -> dict[str, object]:
    artifact = session_store.get_project_artifact(artifact_id)
    if not artifact:
        raise HTTPException(status_code=404, detail="Artifact not found.")
    updated = session_store.update_project_artifact(
        artifact_id,
        target_url=request.target_url,
    )
    return {"artifact": updated}


@app.post("/api/artifacts/{artifact_id}/review")
def review_artifact(artifact_id: int, request: ArtifactReviewRequest) -> dict[str, object]:
    artifact = session_store.get_project_artifact(artifact_id)
    if not artifact:
        raise HTTPException(status_code=404, detail="Artifact not found.")

    updated = session_store.update_project_artifact(
        artifact_id,
        review_status=request.review_status,
        refresh_note=request.refresh_note,
    )
    return {"artifact": updated}


@app.get("/api/artifacts/{artifact_id}/review-feedback")
def get_artifact_review_feedback(artifact_id: int) -> dict[str, object]:
    artifact = session_store.get_project_artifact(artifact_id)
    if not artifact:
        raise HTTPException(status_code=404, detail="Artifact not found.")
    return {
        "rubric": rubric_payload(),
        "feedback": session_store.get_artifact_review_feedback(artifact_id),
    }


@app.post("/api/artifacts/{artifact_id}/review-feedback")
def save_artifact_review_feedback(artifact_id: int, request: ArtifactReviewFeedbackRequest) -> dict[str, object]:
    artifact = session_store.get_project_artifact(artifact_id)
    if not artifact:
        raise HTTPException(status_code=404, detail="Artifact not found.")
    feedback = session_store.upsert_artifact_review_feedback(
        artifact_id,
        **request.model_dump(),
    )
    return {
        "rubric": rubric_payload(),
        "feedback": feedback,
    }


@app.post("/api/projects/{project_id}/decomposition")
def generate_decomposition(project_id: int, request: DecompositionRequest) -> dict[str, object]:
    workspace = session_store.project_workspace(project_id)
    if not workspace:
        raise HTTPException(status_code=404, detail="Project not found.")

    package = build_decomposition_package(workspace)
    artifact_titles = {
        "epics": "Epics",
        "epics_stories_ac": "Epics + stories + AC",
    }
    existing = {
        artifact["artifact_type"]: artifact
        for artifact in workspace["artifacts"]
        if artifact["artifact_type"] in package
    }

    results: list[dict[str, object]] = []
    for artifact_type, content in package.items():
        if artifact_type in existing:
            artifact = session_store.update_project_artifact(
                existing[artifact_type]["id"],
                content=content,
                review_status="needs_review",
                generation_status="current",
                refresh_note=request.refresh_note or "PM-triggered decomposition update from the current project knowledge model.",
                mark_generated=True,
            )
        else:
            artifact = session_store.add_project_artifact(
                project_id=project_id,
                artifact_type=artifact_type,
                title=artifact_titles[artifact_type],
                content=content,
                review_status="needs_review",
                generation_status="current",
                refresh_note=request.refresh_note or "PM-triggered decomposition update from the current project knowledge model.",
            )
            artifact = session_store.update_project_artifact(
                artifact["id"],
                mark_generated=True,
            )
        results.append(artifact)

    return {"artifacts": results}


@app.post("/api/projects/{project_id}/testing-package")
def generate_testing_package(project_id: int, request: TestingPackageRequest) -> dict[str, object]:
    workspace = session_store.project_workspace(project_id)
    if not workspace:
        raise HTTPException(status_code=404, detail="Project not found.")

    package = build_testing_package(workspace)
    artifact_titles = {
        "test_scenarios": "Test scenarios",
        "test_cases": "Test cases",
        "traceability_matrix": "Requirement to test traceability",
        "test_gaps": "Test readiness gaps",
    }
    existing = {
        artifact["artifact_type"]: artifact
        for artifact in workspace["artifacts"]
        if artifact["artifact_type"] in package
    }

    results: list[dict[str, object]] = []
    for artifact_type, content in package.items():
        if artifact_type in existing:
            artifact = session_store.update_project_artifact(
                existing[artifact_type]["id"],
                content=content,
                review_status="needs_review",
                generation_status="current",
                refresh_note=request.refresh_note or "PM-triggered testing package update from the current project knowledge model.",
                mark_generated=True,
            )
        else:
            artifact = session_store.add_project_artifact(
                project_id=project_id,
                artifact_type=artifact_type,
                title=artifact_titles[artifact_type],
                content=content,
                review_status="needs_review",
                generation_status="current",
                refresh_note=request.refresh_note or "PM-triggered testing package update from the current project knowledge model.",
            )
            artifact = session_store.update_project_artifact(
                artifact["id"],
                mark_generated=True,
            )
        results.append(artifact)

    return {"artifacts": results}


@app.post("/api/projects/{project_id}/publish/jpd")
async def publish_project_to_jpd(project_id: int, request: JiraPublishRequest) -> dict[str, object]:
    workspace = session_store.project_workspace(project_id)
    if not workspace:
        raise HTTPException(status_code=404, detail="Project not found.")
    if workspace["project"].get("project_type") != "change_request_discovery":
        raise HTTPException(status_code=400, detail="JPD publish is only supported for change request projects.")
    if not JIRA_BASE_URL or not JIRA_EMAIL or not JIRA_API_TOKEN:
        raise HTTPException(status_code=400, detail="Jira publish is not configured on the server.")
    if not workspace["project"].get("plan_id") and not workspace["project"].get("target_issue_id") and not workspace["project"].get("cr_id"):
        raise HTTPException(status_code=400, detail="A PLAN value with a Jira Product Discovery issue ID or URL is required before publish.")
    try:
        return await publish_change_request_to_jira(
            base_url=JIRA_BASE_URL,
            email=JIRA_EMAIL,
            api_token=JIRA_API_TOKEN,
            customer_field_id=JIRA_CUSTOMER_FIELD_ID,
            workspace=workspace,
        )
    except httpx.HTTPStatusError as exc:
        raise HTTPException(status_code=400, detail=f"Jira publish failed: {exc.response.text}") from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Jira publish failed: {exc}") from exc


@app.post("/api/projects/{project_id}/validate/jpd")
async def validate_project_jpd_target(project_id: int, request: JiraValidateRequest) -> dict[str, object]:
    workspace = session_store.project_workspace(project_id)
    if not workspace:
        raise HTTPException(status_code=404, detail="Project not found.")
    if workspace["project"].get("project_type") != "change_request_discovery":
        raise HTTPException(status_code=400, detail="JPD validation is only supported for change request projects.")
    if not JIRA_BASE_URL or not JIRA_EMAIL or not JIRA_API_TOKEN:
        raise HTTPException(status_code=400, detail="Jira validation is not configured on the server.")
    plan_value = workspace["project"].get("plan_id") or workspace["project"].get("target_issue_id") or workspace["project"].get("cr_id")
    if not plan_value:
        raise HTTPException(status_code=400, detail="A PLAN value with a Jira Product Discovery issue ID or URL is required before validation.")
    try:
        return await validate_jira_issue_access(
            base_url=JIRA_BASE_URL,
            email=JIRA_EMAIL,
            api_token=JIRA_API_TOKEN,
            issue_value=plan_value,
        )
    except httpx.HTTPStatusError as exc:
        raise HTTPException(status_code=400, detail=f"Jira validation failed: {exc.response.text}") from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Jira validation failed: {exc}") from exc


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


def frontend_shell() -> Response:
    if settings.frontend_available:
        return FileResponse(settings.frontend_index_file)

    return HTMLResponse(
        """
<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>Expert Agent</title>
    <style>
      body { font-family: Georgia, serif; margin: 0; background: #f7f4ee; color: #1f2937; }
      main { max-width: 760px; margin: 0 auto; padding: 48px 24px; }
      .card { background: white; border: 1px solid #e7e5e4; border-radius: 18px; padding: 28px; box-shadow: 0 18px 42px rgba(15, 23, 42, 0.08); }
      h1 { margin-top: 0; font-size: 2.2rem; }
      p { line-height: 1.6; }
      code { background: #f5f5f4; padding: 2px 6px; border-radius: 6px; }
    </style>
  </head>
  <body>
    <main>
      <section class="card">
        <h1>Expert Agent</h1>
        <p>The backend is running, but the web frontend has not been built into this runtime.</p>
        <p>For local development, start the Vite frontend with <code>npm run dev</code> in <code>frontend/</code>.</p>
        <p>For deployment, build the Docker image or run <code>npm run build</code> in <code>frontend/</code> so FastAPI can serve the app bundle.</p>
      </section>
    </main>
  </body>
</html>
        """
    )


def safe_frontend_asset(full_path: str) -> Path | None:
    if not settings.frontend_available or not full_path:
        return None

    candidate = (settings.frontend_dist_dir / full_path).resolve()
    dist_root = settings.frontend_dist_dir.resolve()
    if candidate == dist_root or dist_root not in candidate.parents:
        return None
    if candidate.is_file():
        return candidate
    return None


@app.get("/", include_in_schema=False)
def index() -> Response:
    return frontend_shell()


@app.get("/{full_path:path}", include_in_schema=False)
def frontend_routes(full_path: str) -> Response:
    if full_path.startswith(("api/", "webhooks/")) or full_path == "health":
        raise HTTPException(status_code=404, detail="Not found.")

    asset = safe_frontend_asset(full_path)
    if asset:
        return FileResponse(asset)

    return frontend_shell()
