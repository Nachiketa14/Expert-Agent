from __future__ import annotations

import mimetypes
import re
import uuid
from html.parser import HTMLParser
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse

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
from app.jira_publish import fetch_jira_issue_source, publish_change_request_to_jira, validate_jira_issue_access
from app.retrieval import project_context_manifest, query_project_context
from app.review_rubric import rubric_payload
from app.session_store import SessionStore, UPLOADS_DIR
from app.testing import build_testing_package
from app.whatsapp import handle_whatsapp_webhook, send_whatsapp_message


app = FastAPI(title="Expert Agent", version="0.1.0")
agent = ExpertAgent(model="gpt-4.1")
session_store = SessionStore()
WHATSAPP_OPENAI_API_KEY = settings.openai_api_key
TWILIO_AUTH_TOKEN = settings.twilio_auth_token
TWILIO_ACCOUNT_SID = settings.twilio_account_sid
TWILIO_ACCOUNT_AUTH_TOKEN = settings.twilio_account_auth_token
TWILIO_WHATSAPP_FROM = settings.twilio_whatsapp_from
JIRA_BASE_URL = settings.jira_base_url
JIRA_CLOUD_ID = settings.jira_cloud_id
JIRA_EMAIL = settings.jira_email
JIRA_API_TOKEN = settings.jira_api_token
JIRA_CUSTOMER_FIELD_ID = settings.jira_customer_field_id
CONFLUENCE_BASE_URL = settings.confluence_base_url
CONFLUENCE_CLOUD_ID = settings.confluence_cloud_id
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
    actor_name: str = ""


class SMERecommendationRequest(BaseModel):
    topic: str
    limit: int = 5
    project_id: Optional[int] = None


class ProjectSMERequest(BaseModel):
    sme_profile_id: int
    scope: str = ""
    notes: str = ""
    actor_name: str = ""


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
    actor_name: str = ""


class ProjectDocumentRequest(BaseModel):
    document_id: Optional[int] = None
    title: str
    source_type: str = "uploaded"
    content: str
    reference_link: str = ""
    external_key: str = ""
    actor_name: str = ""


class JiraImportRequest(BaseModel):
    issue_values: list[str] = Field(default_factory=list)
    actor_name: str = ""


class WebsiteImportRequest(BaseModel):
    url: str
    document_id: Optional[int] = None
    notes: str = ""
    actor_name: str = ""


class _ReadableHtmlParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.title = ""
        self._in_title = False
        self._ignored_depth = 0
        self._parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, Optional[str]]]) -> None:
        lowered = tag.lower()
        if lowered in {"script", "style", "noscript"}:
            self._ignored_depth += 1
            return
        if lowered == "title":
            self._in_title = True
            return
        if lowered in {"p", "div", "section", "article", "li", "ul", "ol", "h1", "h2", "h3", "h4", "h5", "h6", "br"}:
            self._parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        lowered = tag.lower()
        if lowered in {"script", "style", "noscript"} and self._ignored_depth > 0:
            self._ignored_depth -= 1
            return
        if lowered == "title":
            self._in_title = False
            return
        if lowered in {"p", "div", "section", "article", "li", "ul", "ol", "h1", "h2", "h3", "h4", "h5", "h6"}:
            self._parts.append("\n")

    def handle_data(self, data: str) -> None:
        if self._ignored_depth:
            return
        text = data.strip()
        if not text:
            return
        if self._in_title and not self.title:
            self.title = text
            return
        self._parts.append(text)

    def readable_text(self) -> str:
        text = "\n".join(part for part in self._parts if part.strip())
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()


async def fetch_website_source(url: str) -> dict[str, str]:
    normalized_url = url.strip()
    if not normalized_url:
        raise ValueError("Website URL is required.")
    async with httpx.AsyncClient(follow_redirects=True, timeout=15.0) as client:
        response = await client.get(normalized_url, headers={"User-Agent": "ExpertAgent/1.0"})
        response.raise_for_status()
    parser = _ReadableHtmlParser()
    parser.feed(response.text)
    text = parser.readable_text()
    parsed = urlparse(str(response.url))
    fallback_title = parsed.path.rstrip("/").split("/")[-1] or parsed.netloc or normalized_url
    title = parser.title.strip() or fallback_title
    content = text[:20000].strip()
    if not content:
        raise ValueError("The website could not be converted into readable text.")
    return {
        "title": title,
        "url": str(response.url),
        "content": content,
    }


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


def _build_jpd_change_description(workspace: dict[str, object]) -> str:
    synthesis_key = settings.openai_api_key
    if synthesis_key:
        return agent.synthesize_jpd_change_description(
            api_key=synthesis_key,
            workspace=workspace,
        )

    project = workspace["project"]
    return "\n\n".join(
        [
            "## Customer Value",
            f"- Customer segment: {', '.join(project.get('organizations', [])) or 'TBD'}",
            f"- Current pain or workflow: {project.get('description') or 'TBD'}",
            "- Expected improvement: TBD",
            "## Commercial Value",
            f"- TAM reference: {', '.join(project.get('verticals', [])) or 'TBD'}",
            "- Projected retail price: TBD",
            "- Commercial assumptions: TBD",
            "## Source of Work (The Why)",
            f"- Narrative: {project.get('platform_context') or project.get('description') or 'TBD'}",
        ]
    )


def _upsert_project_artifact_by_type(
    *,
    project_id: int,
    workspace: dict[str, object],
    artifact_type: str,
    title: str,
    content: str,
    review_status: str = "needs_review",
    generation_status: str = "current",
    refresh_note: str = "",
    target_url: str = "",
    mark_generated: bool = True,
    actor_name: str = "",
) -> dict[str, object]:
    existing = next(
        (artifact for artifact in workspace.get("artifacts", []) if artifact.get("artifact_type") == artifact_type),
        None,
    )
    if existing:
        updated = session_store.update_project_artifact(
            int(existing["id"]),
            content=content,
            review_status=review_status,
            generation_status=generation_status,
            refresh_note=refresh_note,
            target_url=target_url,
            mark_generated=mark_generated,
            actor_name=actor_name,
        )
        return updated or existing

    artifact = session_store.add_project_artifact(
        project_id=project_id,
        artifact_type=artifact_type,
        title=title,
        content=content,
        review_status=review_status,
        generation_status=generation_status,
        refresh_note=refresh_note,
        target_url=target_url,
        actor_name=actor_name,
    )
    if mark_generated and artifact:
        artifact = session_store.update_project_artifact(
            int(artifact["id"]),
            mark_generated=True,
            actor_name=actor_name,
        ) or artifact
    return artifact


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
    actor_name: str = ""


class SessionInterviewRequest(BaseModel):
    api_key: str = ""
    message: str = ""
    control_prompt: str = ""
    actor_name: str = ""


class SessionMessageRequest(BaseModel):
    role: str = Field(pattern="^(user|assistant)$")
    content: str = ""
    actor_name: str = ""


class SessionMessageUpdateRequest(BaseModel):
    content: str = ""
    actor_name: str = ""


class WhatsAppInviteRequest(BaseModel):
    app_base_url: str = ""
    phone: str = ""
    actor_name: str = ""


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
    actor_name: str = ""


class ArtifactRefreshRequest(BaseModel):
    refresh_note: str = ""
    target_url: str = ""
    api_key: str = ""
    actor_name: str = ""


class ConfluencePublishRequest(BaseModel):
    page_url: str
    api_key: str = ""
    actor_name: str = ""


class ArtifactTargetUrlRequest(BaseModel):
    target_url: str = ""
    actor_name: str = ""


class ArtifactReviewRequest(BaseModel):
    review_status: str
    refresh_note: str = ""
    actor_name: str = ""


class DecompositionRequest(BaseModel):
    refresh_note: str = ""
    actor_name: str = ""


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
    actor_name: str = ""


class TestingPackageRequest(BaseModel):
    refresh_note: str = ""
    actor_name: str = ""


class JiraPublishRequest(BaseModel):
    actor_name: str = ""


class JiraValidateRequest(BaseModel):
    actor_name: str = ""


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
        actor_name=request.actor_name,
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
            reference_link=request.reference_link,
            external_key=request.external_key,
            file_name=existing.get("file_name", ""),
            mime_type=existing.get("mime_type", ""),
            storage_path=existing.get("storage_path", ""),
            actor_name=request.actor_name,
        )
    else:
        document = session_store.add_project_document(
            project_id=project_id,
            title=request.title,
            source_type=request.source_type,
            content=request.content,
            reference_link=request.reference_link,
            external_key=request.external_key,
            actor_name=request.actor_name,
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
    actor_name: str = Form(""),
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
            reference_link=existing.get("reference_link", ""),
            external_key=existing.get("external_key", ""),
            file_name=file_name,
            mime_type=mime_type,
            storage_path=storage_path,
            actor_name=actor_name,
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
            actor_name=actor_name,
        )
    return {"document": document}


@app.post("/api/projects/{project_id}/documents/import-jira")
async def import_jira_issue_documents(project_id: int, request: JiraImportRequest) -> dict[str, object]:
    project = session_store.get_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found.")
    if project.get("project_type") != "full_discovery":
        raise HTTPException(status_code=400, detail="Jira issue ingestion is only supported for full discovery projects.")
    if not (JIRA_BASE_URL and JIRA_EMAIL and JIRA_API_TOKEN):
        raise HTTPException(status_code=400, detail="Jira import is not configured on the server.")

    issue_values = [value.strip() for value in request.issue_values if value.strip()]
    if not issue_values:
        raise HTTPException(status_code=400, detail="At least one Jira issue key or URL is required.")

    imported_documents: list[dict[str, object]] = []
    for issue_value in issue_values:
        try:
            issue_source = await fetch_jira_issue_source(
                base_url=JIRA_BASE_URL,
                cloud_id=JIRA_CLOUD_ID,
                email=JIRA_EMAIL,
                api_token=JIRA_API_TOKEN,
                issue_value=issue_value,
            )
        except httpx.HTTPStatusError as exc:
            raise HTTPException(status_code=400, detail=f"Jira import failed: {exc.response.text}") from exc
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Jira import failed: {exc}") from exc

        existing = session_store.get_project_document_by_external_key(project_id, issue_source["issue_key"])
        if existing:
            document = session_store.update_project_document(
                int(existing["id"]),
                title=str(issue_source["title"]),
                source_type="jira_issue",
                content=str(issue_source["content"]),
                reference_link=str(issue_source["issue_url"]),
                external_key=str(issue_source["issue_key"]),
                file_name=existing.get("file_name", ""),
                mime_type=existing.get("mime_type", ""),
                storage_path=existing.get("storage_path", ""),
                actor_name=request.actor_name,
            )
        else:
            document = session_store.add_project_document(
                project_id=project_id,
                title=str(issue_source["title"]),
                source_type="jira_issue",
                content=str(issue_source["content"]),
                reference_link=str(issue_source["issue_url"]),
                external_key=str(issue_source["issue_key"]),
                actor_name=request.actor_name,
            )
        if document:
            imported_documents.append(document)

    return {"documents": imported_documents}


@app.post("/api/projects/{project_id}/documents/import-website")
async def import_website_document(project_id: int, request: WebsiteImportRequest) -> dict[str, object]:
    if not session_store.get_project(project_id):
        raise HTTPException(status_code=404, detail="Project not found.")
    try:
        website_source = await fetch_website_source(request.url)
    except httpx.HTTPStatusError as exc:
        raise HTTPException(status_code=400, detail=f"Website import failed: {exc.response.status_code} {exc.response.reason_phrase}") from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Website import failed: {exc}") from exc

    content = website_source["content"]
    if request.notes.strip():
        content = f"{content}\n\nPM notes:\n{request.notes.strip()}"

    if request.document_id:
        existing = session_store.get_project_document(request.document_id)
        if not existing or int(existing["project_id"]) != project_id:
            raise HTTPException(status_code=404, detail="Document not found.")
        document = session_store.update_project_document(
            request.document_id,
            title=website_source["title"],
            source_type="website",
            content=content,
            reference_link=website_source["url"],
            external_key=website_source["url"],
            file_name=existing.get("file_name", ""),
            mime_type=existing.get("mime_type", ""),
            storage_path=existing.get("storage_path", ""),
            actor_name=request.actor_name,
        )
    else:
        document = session_store.add_project_document(
            project_id=project_id,
            title=website_source["title"],
            source_type="website",
            content=content,
            reference_link=website_source["url"],
            external_key=website_source["url"],
            actor_name=request.actor_name,
        )
    return {"document": document}


@app.post("/api/documents/{document_id}/refresh-jira")
async def refresh_jira_issue_document(document_id: int, request: JiraImportRequest) -> dict[str, object]:
    document = session_store.get_project_document(document_id)
    if not document:
        raise HTTPException(status_code=404, detail="Document not found.")
    if document.get("source_type") != "jira_issue":
        raise HTTPException(status_code=400, detail="Only Jira issue source materials can be refreshed from Jira.")
    if not (JIRA_BASE_URL and JIRA_EMAIL and JIRA_API_TOKEN):
        raise HTTPException(status_code=400, detail="Jira import is not configured on the server.")

    issue_value = str(document.get("reference_link") or document.get("external_key") or "").strip()
    if not issue_value:
        raise HTTPException(status_code=400, detail="This Jira source does not have a refreshable issue reference.")

    try:
        issue_source = await fetch_jira_issue_source(
            base_url=JIRA_BASE_URL,
            cloud_id=JIRA_CLOUD_ID,
            email=JIRA_EMAIL,
            api_token=JIRA_API_TOKEN,
            issue_value=issue_value,
        )
    except httpx.HTTPStatusError as exc:
        raise HTTPException(status_code=400, detail=f"Jira refresh failed: {exc.response.text}") from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Jira refresh failed: {exc}") from exc

    updated = session_store.update_project_document(
        document_id,
        title=str(issue_source["title"]),
        source_type="jira_issue",
        content=str(issue_source["content"]),
        reference_link=str(issue_source["issue_url"]),
        external_key=str(issue_source["issue_key"]),
        file_name=document.get("file_name", ""),
        mime_type=document.get("mime_type", ""),
        storage_path=document.get("storage_path", ""),
        actor_name=request.actor_name,
    )
    return {"document": updated}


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
async def continue_session_interview(session_id: int, request: SessionInterviewRequest) -> dict[str, object]:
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
    prompt = request.control_prompt.strip() or request.message.strip() or "Begin the interview. Ask the first question only."
    if request.message.strip():
        session_store.add_session_message(session_id, "user", request.message.strip(), actor_name=request.actor_name)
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

    session_store.add_session_message(session_id, "assistant", reply, actor_name=request.actor_name)
    if session.get("channel_type") == "whatsapp" and session.get("channel_key") and TWILIO_ACCOUNT_SID and TWILIO_ACCOUNT_AUTH_TOKEN:
        try:
            await send_whatsapp_message(
                account_sid=TWILIO_ACCOUNT_SID,
                auth_token=TWILIO_ACCOUNT_AUTH_TOKEN,
                from_number=TWILIO_WHATSAPP_FROM,
                to_number=str(session["channel_key"]),
                body=reply[:1500],
            )
        except Exception:
            pass
    updated = session_store.get_discovery_session_detail(session_id)
    return {"session": updated, "reply": reply}


@app.post("/api/sessions/{session_id}/messages")
def add_discovery_session_message(session_id: int, request: SessionMessageRequest) -> dict[str, object]:
    session = session_store.get_discovery_session_detail(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
    if not request.content.strip():
        raise HTTPException(status_code=400, detail="Message content is required.")
    session_store.add_session_message(session_id, request.role, request.content.strip(), actor_name=request.actor_name)
    updated = session_store.get_discovery_session_detail(session_id)
    return {"session": updated}


@app.patch("/api/session-messages/{message_id}")
def update_discovery_session_message(message_id: int, request: SessionMessageUpdateRequest) -> dict[str, object]:
    if not request.content.strip():
        raise HTTPException(status_code=400, detail="Message content is required.")
    message = session_store.update_session_message(message_id, content=request.content.strip(), actor_name=request.actor_name)
    if not message:
        raise HTTPException(status_code=404, detail="Session message not found.")
    session = session_store.get_discovery_session_detail(int(message["session_id"]))
    return {"session": session}


@app.post("/api/sessions/{session_id}/whatsapp/invite")
async def invite_session_to_whatsapp(session_id: int, request: WhatsAppInviteRequest) -> dict[str, object]:
    session = session_store.get_discovery_session_detail(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
    if session.get("interaction_mode") != "async":
        raise HTTPException(status_code=400, detail="WhatsApp is only supported for async sessions.")
    workspace = session_store.project_workspace(int(session["project_id"]))
    if not workspace:
        raise HTTPException(status_code=404, detail="Project not found.")
    sme_profile = (
        session_store.get_sme_by_id(int(session["sme_profile_id"]))
        if session.get("sme_profile_id")
        else None
    )
    raw_phone = request.phone.strip() or str((sme_profile or {}).get("whatsapp_phone", "")).strip()
    digits = "".join(character for character in raw_phone if character.isdigit())
    if raw_phone.strip().startswith("+"):
        phone = f"+{digits}"
    elif len(digits) == 10:
        phone = f"+1{digits}"
    elif digits:
        phone = f"+{digits}"
    else:
        phone = ""
    if not phone or phone.startswith("contact:"):
        raise HTTPException(status_code=400, detail="The selected SME needs a valid WhatsApp phone number before you can send an invite.")
    if not TWILIO_ACCOUNT_SID or not TWILIO_ACCOUNT_AUTH_TOKEN:
        raise HTTPException(status_code=400, detail="Twilio sending is not configured on the server.")

    app_base_url = request.app_base_url.strip().rstrip("/")
    session_url = f"{app_base_url}/?project={session['project_id']}&session={session_id}" if app_base_url else ""
    channel_key = f"whatsapp:{phone}"
    updated = session_store.upsert_discovery_session(
        project_id=int(session["project_id"]),
        session_id=int(session["id"]),
        sme_profile_id=session.get("sme_profile_id"),
        title=str(session.get("title", "Discovery Session")),
        session_timestamp=str(session.get("session_timestamp", "") or ""),
        interaction_mode="async",
        channel_type="whatsapp",
        channel_key=channel_key,
        status="in_progress",
        summary=str(session.get("summary", "") or ""),
        participant_name=str(session.get("participant_name", "") or (sme_profile or {}).get("name", "")),
        participant_role=str(session.get("participant_role", "") or (sme_profile or {}).get("role_mode", "product")),
        initiative_name=str(session.get("initiative_name", "") or workspace["project"].get("name", "")),
        topic=str(session.get("topic", "") or ""),
        supporting_context=str(session.get("supporting_context", "") or ""),
        actor_name=request.actor_name,
    )
    invite_lines = [
        f"Expert Agent invited you to an async discovery interview for {workspace['project'].get('name', 'this project')}.",
        f"Session: {updated.get('title', 'Discovery session')}",
    ]
    if updated.get("topic"):
        invite_lines.append(f"Topic: {updated['topic']}")
    invite_lines.append("Reply here in plain language to begin. Send pause or resume at any time. Send help for commands.")
    if session_url:
        invite_lines.append(f"Reference link: {session_url}")
    seeded_question = ""
    existing_messages = session_store.get_session_messages(int(updated["id"]), limit=1)
    if not existing_messages:
        documents = workspace.get("documents", [])[:6]
        doc_context = "\n".join(
            f"- {document.get('title', 'Untitled source')} ({document.get('source_type', 'source')})"
            for document in documents
        )
        enhanced_context = "\n\n".join(
            part
            for part in [
                str(updated.get("supporting_context", "")).strip(),
                f"Project summary: {workspace['project'].get('description', '')}".strip(),
                f"Source materials in scope:\n{doc_context}" if doc_context else "",
            ]
            if part
        )
        if settings.openai_api_key:
            try:
                seeded_question = agent.chat(
                    api_key=settings.openai_api_key,
                    initiative_name=str(updated.get("initiative_name", "") or workspace["project"].get("name", "")),
                    participant_name=str(updated.get("participant_name", "") or "SME"),
                    participant_role=str(updated.get("participant_role", "") or "product"),
                    topic=str(updated.get("topic", "") or workspace["project"].get("name", "")),
                    supporting_context=enhanced_context,
                    messages=[{"role": "user", "content": "Begin the interview. Ask the first question only."}],
                )
                session_store.add_session_message(int(updated["id"]), "assistant", seeded_question, actor_name=request.actor_name)
            except Exception:
                seeded_question = ""
    if seeded_question:
        invite_lines.extend(["", "First question:", seeded_question])
    try:
        delivery = await send_whatsapp_message(
            account_sid=TWILIO_ACCOUNT_SID,
            auth_token=TWILIO_ACCOUNT_AUTH_TOKEN,
            from_number=TWILIO_WHATSAPP_FROM,
            to_number=phone,
            body="\n".join(invite_lines),
        )
    except httpx.HTTPStatusError as exc:
        raise HTTPException(status_code=400, detail=f"WhatsApp invite failed: {exc.response.text}") from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"WhatsApp invite failed: {exc}") from exc

    refreshed = session_store.get_discovery_session_detail(session_id)
    return {
        "session": refreshed,
        "invite": {
            "to": phone,
            "from": TWILIO_WHATSAPP_FROM,
            "session_url": session_url,
            "message_sid": delivery.get("sid", ""),
            "status": delivery.get("status", ""),
        },
    }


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
        actor_name=request.actor_name,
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
        actor_name=request.actor_name,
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
                    cloud_id=CONFLUENCE_CLOUD_ID,
                    email=CONFLUENCE_EMAIL,
                    api_token=CONFLUENCE_API_TOKEN,
                    artifact=artifact,
                    page_url=saved_publish_url,
                )
            elif target_type == "page":
                result = await publish_artifact_to_confluence(
                    base_url=CONFLUENCE_BASE_URL,
                    cloud_id=CONFLUENCE_CLOUD_ID,
                    email=CONFLUENCE_EMAIL,
                    api_token=CONFLUENCE_API_TOKEN,
                    artifact=artifact,
                    page_url=publish_url,
                )
            else:
                result = await create_artifact_page_in_confluence(
                    base_url=CONFLUENCE_BASE_URL,
                    cloud_id=CONFLUENCE_CLOUD_ID,
                    email=CONFLUENCE_EMAIL,
                    api_token=CONFLUENCE_API_TOKEN,
                    artifact=artifact,
                    destination_url=publish_url,
                    page_title=page_title,
                )
        else:
            result = await create_artifact_page_in_confluence(
                base_url=CONFLUENCE_BASE_URL,
                cloud_id=CONFLUENCE_CLOUD_ID,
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
        actor_name=request.actor_name,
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
        actor_name=request.actor_name,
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
        actor_name=request.actor_name,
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
        **request.model_dump(exclude={"actor_name"}),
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
                actor_name=request.actor_name,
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
                actor_name=request.actor_name,
            )
            artifact = session_store.update_project_artifact(
                artifact["id"],
                mark_generated=True,
                actor_name=request.actor_name,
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
                actor_name=request.actor_name,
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
                actor_name=request.actor_name,
            )
            artifact = session_store.update_project_artifact(
                artifact["id"],
                mark_generated=True,
                actor_name=request.actor_name,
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
        description_text = _build_jpd_change_description(workspace)
        published = await publish_change_request_to_jira(
            base_url=JIRA_BASE_URL,
            cloud_id=JIRA_CLOUD_ID,
            email=JIRA_EMAIL,
            api_token=JIRA_API_TOKEN,
            customer_field_id=JIRA_CUSTOMER_FIELD_ID,
            workspace=workspace,
            description_text=description_text,
        )
        saved_artifact = _upsert_project_artifact_by_type(
            project_id=project_id,
            workspace=workspace,
            artifact_type="change_request_summary",
            title="JPD description draft",
            content=description_text,
            review_status="needs_review",
            generation_status="current",
            refresh_note="Saved automatically from the latest content published to JPD.",
            target_url=str(published.get("issue_url", "")).strip(),
            mark_generated=True,
            actor_name=request.actor_name,
        )
        return {
            **published,
            "artifact": saved_artifact,
        }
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
            cloud_id=JIRA_CLOUD_ID,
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
