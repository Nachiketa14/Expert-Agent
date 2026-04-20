from __future__ import annotations

import mimetypes
import re
import uuid
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Optional
from urllib.parse import urlparse

import httpx
from fastapi import FastAPI, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response
from openai import OpenAI
from pydantic import BaseModel, Field

from app.agent import ExpertAgent
from app.auth import EntraTokenValidator, actor_name_from_request, authenticate_request, identity_payload, is_public_api_path
from app.cognito_service import get_cognito_service, is_cognito_configured
from app.session_auth import get_session_manager, UserSession
from app.artifacts import build_artifact_content
from app.config import settings
from app.confluence_publish import create_artifact_page_in_confluence, extract_confluence_target, publish_artifact_to_confluence
from app.cpr import run_cpr
from app.decomposition import build_decomposition_package, build_jira_csv_from_epics_stories_ac
from app.ingestion import AUDIO_EXTENSIONS, extract_upload_text, transcribe_audio_bytes
from app.jira_publish import create_issues_from_jira_hierarchy_csv, fetch_jira_issue_source, publish_change_request_to_jira, submit_feedback_request_to_jira, validate_jira_issue_access
from app.retrieval import project_context_manifest, query_project_context
from app.review_rubric import rubric_payload
from app.session_store import SessionStore, UPLOADS_DIR
from app.teams import handle_teams_webhook, send_teams_message
from app.testing import build_testing_package
from app.whatsapp import handle_whatsapp_webhook, send_whatsapp_message


app = FastAPI(title="Expert Agent", version="0.1.0")
agent = ExpertAgent(model="apac.anthropic.claude-3-5-sonnet-20241022-v2:0")
session_store = SessionStore()
WHATSAPP_OPENAI_API_KEY = settings.openai_api_key
TWILIO_AUTH_TOKEN = settings.twilio_auth_token
TWILIO_ACCOUNT_SID = settings.twilio_account_sid
TWILIO_ACCOUNT_AUTH_TOKEN = settings.twilio_account_auth_token
TWILIO_WHATSAPP_FROM = settings.twilio_whatsapp_from
TEAMS_RELAY_URL = settings.teams_relay_url
TEAMS_WEBHOOK_SECRET = settings.teams_webhook_secret
JIRA_BASE_URL = settings.jira_base_url
JIRA_CLOUD_ID = settings.jira_cloud_id
JIRA_EMAIL = settings.jira_email
JIRA_API_TOKEN = settings.jira_api_token
JIRA_CUSTOMER_FIELD_ID = settings.jira_customer_field_id
FEEDBACK_SERVICE_DESK_ID = settings.feedback_service_desk_id
FEEDBACK_REQUEST_TYPE_ID = settings.feedback_request_type_id
CONFLUENCE_BASE_URL = settings.confluence_base_url
CONFLUENCE_CLOUD_ID = settings.confluence_cloud_id
CONFLUENCE_EMAIL = settings.confluence_email
CONFLUENCE_API_TOKEN = settings.confluence_api_token
WHATSAPP_HISTORY_LIMIT = settings.whatsapp_history_limit
entra_token_validator = EntraTokenValidator(settings)


def _entra_validator() -> EntraTokenValidator:
    global entra_token_validator
    if entra_token_validator.runtime is not settings:
        entra_token_validator = EntraTokenValidator(settings)
    return entra_token_validator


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


class CognitoSignupRequest(BaseModel):
    username: str
    password: str
    email: str
    name: str


class CognitoVerifyRequest(BaseModel):
    username: str
    code: str


class CognitoResendCodeRequest(BaseModel):
    username: str


class CognitoSigninRequest(BaseModel):
    username: str
    password: str


class CognitoForgotPasswordRequest(BaseModel):
    username: str


class CognitoResetPasswordRequest(BaseModel):
    username: str
    code: str
    new_password: str


class SessionLogoutRequest(BaseModel):
    session_token: str


class SessionValidateRequest(BaseModel):
    session_token: str


class SMEProfileRequest(BaseModel):
    id: Optional[int] = None
    persona_key: str = ""
    name: str
    whatsapp_phone: str = ""
    teams_upn: str = ""
    email: str = ""
    linkedin_url: str = ""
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
    id: Optional[int] = None
    name: str
    project_type: str = "full_discovery"
    jira_project_key: str = ""
    description: str = ""
    novel_features: str = ""
    potential_later_phase_features: str = ""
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
    operating_areas: list[str] = Field(default_factory=list)
    affected_personas: list[str] = Field(default_factory=list)
    primary_operating_area: str = ""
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


class FeedbackSubmitRequest(BaseModel):
    issue_type: str
    summary: str
    details: str
    actor_email: str = ""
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


def _actor_name(request: Request, provided_name: str = "") -> str:
    return actor_name_from_request(request, provided_name)


def _project_audit_actor(project: dict[str, Any] | None) -> str:
    if not project:
        return ""
    return str(project.get("updated_by") or project.get("created_by") or "").strip()


def _build_async_session_context(session: dict[str, Any], workspace: dict[str, Any]) -> str:
    documents = workspace.get("documents", [])[:6]
    doc_context = "\n".join(
        f"- {document.get('title', 'Untitled source')} ({document.get('source_type', 'source')})"
        for document in documents
    )
    return "\n\n".join(
        part
        for part in [
            str(session.get("supporting_context", "")).strip(),
            f"Project summary: {workspace['project'].get('description', '')}".strip(),
            f"Source materials in scope:\n{doc_context}" if doc_context else "",
        ]
        if part
    )


def _seed_async_session_question(session: dict[str, Any], workspace: dict[str, Any], *, actor_name: str = "") -> str:
    existing_messages = session_store.get_session_messages(int(session["id"]), limit=1)
    seed_api_key = settings.openai_api_key or WHATSAPP_OPENAI_API_KEY
    if existing_messages or not seed_api_key:
        return ""
    try:
        seeded_question = agent.chat(
            api_key=seed_api_key,
            initiative_name=str(session.get("initiative_name", "") or workspace["project"].get("name", "")),
            participant_name=str(session.get("participant_name", "") or "SME"),
            participant_role=str(session.get("participant_role", "") or "product"),
            topic=str(session.get("topic", "") or workspace["project"].get("name", "")),
            supporting_context=_build_async_session_context(session, workspace),
            messages=[{"role": "user", "content": "Begin the interview. Ask the first question only."}],
        )
    except Exception:
        return ""
    session_store.add_session_message(int(session["id"]), "assistant", seeded_question, actor_name=actor_name)
    return seeded_question


def _resolve_teams_contact(sme_profile: Optional[dict[str, Any]], payload: TeamsInviteRequest) -> tuple[str, dict[str, str]]:
    teams_upn = payload.teams_upn.strip().lower() or str((sme_profile or {}).get("teams_upn", "")).strip().lower()
    if teams_upn:
        return f"teams:upn:{teams_upn}", {"teams_upn": teams_upn}
    return "", {"teams_upn": teams_upn}


async def _deliver_channel_message(session: dict[str, Any], body: str, *, recipient: Optional[dict[str, str]] = None) -> None:
    channel_type = str(session.get("channel_type") or "").strip()
    channel_key = str(session.get("channel_key") or "").strip()
    if not channel_type or not channel_key:
        return
    if channel_type == "whatsapp" and TWILIO_ACCOUNT_SID and TWILIO_ACCOUNT_AUTH_TOKEN:
        try:
            await send_whatsapp_message(
                account_sid=TWILIO_ACCOUNT_SID,
                auth_token=TWILIO_ACCOUNT_AUTH_TOKEN,
                from_number=TWILIO_WHATSAPP_FROM,
                to_number=channel_key,
                body=body[:1500],
            )
        except Exception:
            return
    if channel_type == "teams" and TEAMS_RELAY_URL:
        try:
            await send_teams_message(
                relay_url=TEAMS_RELAY_URL,
                channel_key=channel_key,
                body=body,
                recipient=recipient,
            )
        except Exception:
            return


def _audit_identity_event(request: Request, *, event_type: str, status_code: int, details: Optional[dict[str, object]] = None) -> None:
    identity = getattr(request.state, "identity", None)
    if identity is None:
        return
    session_store.record_identity_audit_event(
        provider="microsoft_entra_id",
        event_type=event_type,
        actor_name=identity.actor_name,
        actor_email=identity.email,
        actor_subject=identity.subject,
        actor_tenant_id=identity.tenant_id,
        route=request.url.path,
        method=request.method,
        status_code=status_code,
        details=details,
    )


@app.middleware("http")
async def enforce_entra_identity(request: Request, call_next):
    if request.url.path.startswith("/api/") and not is_public_api_path(request.url.path):
        try:
            await authenticate_request(request, settings, _entra_validator())
        except HTTPException as exc:
            return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})
    response = await call_next(request)
    if request.url.path.startswith("/api/") and request.method in {"POST", "PATCH", "PUT", "DELETE"}:
        event_type = "api_mutation" if response.status_code < 400 else "api_mutation_failed"
        _audit_identity_event(
            request,
            event_type=event_type,
            status_code=response.status_code,
            details={"path": request.url.path},
        )
    return response


def _build_artifact_content(artifact_type: str, workspace: dict[str, object], api_key: str) -> str:
    if artifact_type == "pm_x_file":
        return build_artifact_content(workspace, artifact_type)
    synthesis_key = api_key.strip() or settings.openai_api_key
    if artifact_type == "jira_hierarchy_csv":
        esac_content = ""
        esac_artifact = next(
            (artifact for artifact in workspace.get("artifacts", []) if artifact.get("artifact_type") == "epics_stories_ac"),
            None,
        )
        if esac_artifact and str(esac_artifact.get("content", "")).strip():
            esac_content = str(esac_artifact["content"]).strip()
        elif synthesis_key:
            esac_content = agent.synthesize_artifact(
                api_key=synthesis_key,
                artifact_type="epics_stories_ac",
                workspace=workspace,
            )
        else:
            return build_artifact_content(workspace, artifact_type)
        return build_jira_csv_from_epics_stories_ac(workspace["project"], esac_content)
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
    session_type: str = "discovery"
    pre_read_artifact_id: Optional[int] = None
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


class TeamsInviteRequest(BaseModel):
    app_base_url: str = ""
    teams_upn: str = ""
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


class JiraCreateRequest(BaseModel):
    actor_name: str = ""


class CPRRequest(BaseModel):
    topic: str = ""
    initiative_name: str = ""


class ContextQueryRequest(BaseModel):
    query: str
    scopes: list[str] = Field(default_factory=list)
    limit: int = 8


def _clean_fragment(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip(" -:\n\t")


def _fragment_title(value: str, limit: int = 80) -> str:
    cleaned = _clean_fragment(value)
    if not cleaned:
        return "Captured architect input"
    sentence = re.split(r"[.;]", cleaned, maxsplit=1)[0].strip()
    if len(sentence) > limit:
        sentence = f"{sentence[:limit].rstrip()}..."
    return sentence


def _classify_architect_fragment(fragment: str) -> str:
    lowered = fragment.lower()
    if any(keyword in lowered for keyword in ["latency", "performance", "availability", "scalability", "reliability", "throughput", "security", "audit", "observability", "monitor", "logging", "trace", "resilience"]):
        return "non_functional_requirement"
    if any(keyword in lowered for keyword in ["depends on", "dependency", "integrat", "upstream", "downstream", "service", "vendor", "api", "queue", "event", "database", "identity service"]):
        return "dependency"
    if any(keyword in lowered for keyword in ["risk", "failure", "blocker", "rework", "fragile", "danger", "rollback", "migration risk"]):
        return "risk"
    if any(keyword in lowered for keyword in ["edge case", "exception", "fallback", "offline", "retry", "conflict", "duplicate", "partial", "timeout", "when ", "if "]):
        return "edge_case"
    if any(keyword in lowered for keyword in ["success", "ready when", "done when", "acceptance", "passes when", "validated when"]):
        return "success_criterion"
    if any(keyword in lowered for keyword in ["constraint", "must not", "cannot", "can only", "within", "without", "required to", "limited by", "stay inside", "preserve"]):
        return "constraint"
    return "functional_requirement"


def _architect_source_artifact(session: dict[str, Any], workspace: dict[str, Any]) -> Optional[dict[str, Any]]:
    pre_read_id = session.get("pre_read_artifact_id")
    if pre_read_id:
        linked = next((artifact for artifact in workspace.get("artifacts", []) if artifact.get("id") == pre_read_id), None)
        if linked:
            return linked
    return next((artifact for artifact in workspace.get("artifacts", []) if artifact.get("artifact_type") == "prd"), None)


def _architect_session_context(session: dict[str, Any], workspace: dict[str, Any]) -> str:
    prd_artifact = _architect_source_artifact(session, workspace)
    prd_excerpt = ""
    if prd_artifact and str(prd_artifact.get("content", "")).strip():
        prd_excerpt = str(prd_artifact["content"]).strip()[:5000]
    context_parts = [
        str(session.get("supporting_context", "")).strip(),
        f"Project summary: {workspace['project'].get('description', '')}".strip(),
        f"PRD pre-read ({prd_artifact.get('title', 'PRD')}):\n{prd_excerpt}" if prd_excerpt else "",
        (
            "Architect session goal: this is a structured input collection meeting, not a passive review. "
            "Use the PRD as pre-read context and collect technical requirements, non-functional requirements, constraints, dependencies, risks, edge cases, and success criteria."
            if session.get("session_type") == "architect_input"
            else ""
        ),
    ]
    return "\n\n".join(part for part in context_parts if part)


def _validate_project_scoped_references(
    project_id: int,
    *,
    source_session_id: Optional[int] = None,
    source_document_id: Optional[int] = None,
    pre_read_artifact_id: Optional[int] = None,
) -> None:
    if source_session_id is not None:
        session = session_store.get_discovery_session_detail(source_session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Source session not found.")
        if int(session.get("project_id", 0)) != project_id:
            raise HTTPException(status_code=400, detail="Source session must belong to the same project.")

    if source_document_id is not None:
        document = session_store.get_project_document(source_document_id)
        if not document:
            raise HTTPException(status_code=404, detail="Source document not found.")
        if int(document.get("project_id", 0)) != project_id:
            raise HTTPException(status_code=400, detail="Source document must belong to the same project.")

    if pre_read_artifact_id is not None:
        artifact = session_store.get_project_artifact(pre_read_artifact_id)
        if not artifact:
            raise HTTPException(status_code=404, detail="Pre-read artifact not found.")
        if int(artifact.get("project_id", 0)) != project_id:
            raise HTTPException(status_code=400, detail="Pre-read artifact must belong to the same project.")


def _capture_architect_structured_input(session: dict[str, Any], workspace: dict[str, Any], message_content: str) -> None:
    if session.get("session_type") != "architect_input":
        return
    content = message_content.strip()
    if not content:
        return
    fragments = [
        _clean_fragment(fragment)
        for fragment in re.split(r"(?:\n{2,}|\n[-*]\s+|(?<=[.!?])\s+)", content)
    ]
    fragments = [fragment for fragment in fragments if len(fragment) >= 20]
    if not fragments:
        return

    existing_entries = session_store.list_knowledge_entries(int(session["project_id"]))
    prd_artifact = _architect_source_artifact(session, workspace)
    provenance_suffix = f" Linked PRD pre-read: {prd_artifact.get('title', 'PRD')}." if prd_artifact else ""
    captured_functional = False
    for fragment in fragments:
        entry_type = _classify_architect_fragment(fragment)
        title = _fragment_title(fragment)
        duplicate = next(
            (
                entry
                for entry in existing_entries
                if entry.get("source_session_id") == session.get("id")
                and entry.get("entry_type") == entry_type
                and str(entry.get("title", "")).strip().lower() == title.lower()
                and str(entry.get("content", "")).strip().lower() == fragment.lower()
            ),
            None,
        )
        if duplicate:
            if entry_type == "functional_requirement":
                captured_functional = True
            continue
        session_store.add_knowledge_entry(
            project_id=int(session["project_id"]),
            entry_type=entry_type,
            title=title,
            content=fragment,
            source_session_id=int(session["id"]),
            source_sme_profile_id=session.get("sme_profile_id"),
            review_status="captured",
            provenance_note=f"Captured from architect input session.{provenance_suffix}",
        )
        if entry_type == "functional_requirement":
            captured_functional = True

    if not captured_functional:
        first_fragment = fragments[0]
        title = _fragment_title(first_fragment)
        duplicate = next(
            (
                entry
                for entry in existing_entries
                if entry.get("source_session_id") == session.get("id")
                and entry.get("entry_type") == "functional_requirement"
                and str(entry.get("title", "")).strip().lower() == title.lower()
            ),
            None,
        )
        if not duplicate:
            session_store.add_knowledge_entry(
                project_id=int(session["project_id"]),
                entry_type="functional_requirement",
                title=title,
                content=first_fragment,
                source_session_id=int(session["id"]),
                source_sme_profile_id=session.get("sme_profile_id"),
                review_status="captured",
                provenance_note=f"Captured from architect input session as implementation scope baseline.{provenance_suffix}",
            )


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


@app.get("/api/auth/session")
def auth_session(request: Request) -> dict[str, object]:
    identity = getattr(request.state, "identity", None)
    _audit_identity_event(request, event_type="identity_session_checked", status_code=200)
    return {"identity": identity_payload(identity)}


@app.get("/api/identity-audit")
def identity_audit(limit: int = Query(default=50, ge=1, le=500)) -> dict[str, object]:
    return {"events": session_store.list_identity_audit_events(limit=limit)}


# ============================================
# Cognito Authentication Endpoints
# ============================================

@app.get("/login", include_in_schema=False)
def serve_login_page() -> Response:
    login_path = Path(__file__).resolve().parents[1] / "auth" / "login.html"
    if login_path.exists():
        return FileResponse(login_path, media_type="text/html")
    return HTMLResponse("<h1>Login page not found</h1>", status_code=404)


@app.post("/api/cognito/signup")
def cognito_signup(request: CognitoSignupRequest) -> dict[str, object]:
    if not is_cognito_configured():
        raise HTTPException(status_code=503, detail="Cognito authentication is not configured.")
    
    cognito = get_cognito_service()
    success, message, user_sub = cognito.sign_up(
        username=request.username,
        password=request.password,
        email=request.email,
        name=request.name
    )
    return {"success": success, "message": message, "user_sub": user_sub}


@app.post("/api/cognito/verify")
def cognito_verify(request: CognitoVerifyRequest) -> dict[str, object]:
    if not is_cognito_configured():
        raise HTTPException(status_code=503, detail="Cognito authentication is not configured.")
    
    cognito = get_cognito_service()
    success, message = cognito.confirm_sign_up(
        username=request.username,
        confirmation_code=request.code
    )
    return {"success": success, "message": message}


@app.post("/api/cognito/resend-code")
def cognito_resend_code(request: CognitoResendCodeRequest) -> dict[str, object]:
    if not is_cognito_configured():
        raise HTTPException(status_code=503, detail="Cognito authentication is not configured.")
    
    cognito = get_cognito_service()
    success, message = cognito.resend_confirmation_code(username=request.username)
    return {"success": success, "message": message}


@app.post("/api/cognito/signin")
def cognito_signin(request: CognitoSigninRequest) -> dict[str, object]:
    if not is_cognito_configured():
        raise HTTPException(status_code=503, detail="Cognito authentication is not configured.")

    cognito = get_cognito_service()
    success, message, user_info = cognito.sign_in(
        username=request.username,
        password=request.password
    )
    
    if success and user_info:
        # Create a session for the authenticated user
        session_manager = get_session_manager()
        session = session_manager.create_session(
            user_sub=user_info.get("sub", ""),
            username=user_info.get("username", request.username),
            email=user_info.get("email", ""),
            name=user_info.get("name", ""),
        )
        user_info["session_token"] = session.session_token
    
    return {"success": success, "message": message, "user_info": user_info}


@app.post("/api/cognito/forgot-password")
def cognito_forgot_password(request: CognitoForgotPasswordRequest) -> dict[str, object]:
    if not is_cognito_configured():
        raise HTTPException(status_code=503, detail="Cognito authentication is not configured.")
    
    cognito = get_cognito_service()
    success, message = cognito.forgot_password(username=request.username)
    return {"success": success, "message": message}


@app.post("/api/cognito/reset-password")
def cognito_reset_password(request: CognitoResetPasswordRequest) -> dict[str, object]:
    if not is_cognito_configured():
        raise HTTPException(status_code=503, detail="Cognito authentication is not configured.")

    cognito = get_cognito_service()
    success, message = cognito.confirm_forgot_password(
        username=request.username,
        confirmation_code=request.code,
        new_password=request.new_password
    )
    return {"success": success, "message": message}


# ============================================
# Session Management Endpoints
# ============================================

@app.post("/api/session/validate")
def session_validate(request: SessionValidateRequest) -> dict[str, object]:
    """Validate a session token and return session info if valid."""
    session_manager = get_session_manager()
    session = session_manager.validate_session(request.session_token)
    
    if session:
        return {
            "valid": True,
            "session": {
                "username": session.username,
                "email": session.email,
                "name": session.name,
                "user_sub": session.user_sub,
            }
        }
    return {"valid": False, "session": None}


@app.post("/api/session/logout")
def session_logout(request: SessionLogoutRequest) -> dict[str, object]:
    """Logout and invalidate a session token."""
    session_manager = get_session_manager()
    removed = session_manager.remove_session(request.session_token)
    return {"success": removed, "message": "Logged out successfully." if removed else "Session not found."}


@app.get("/api/session/info")
def session_info(request: Request) -> dict[str, object]:
    """Get current session info from header or query param."""
    session_token = request.headers.get("X-Session-Token", "")
    if not session_token:
        session_token = request.query_params.get("session_token", "")
    
    if not session_token:
        return {"authenticated": False, "session": None}
    
    session_manager = get_session_manager()
    session = session_manager.validate_session(session_token)
    
    if session:
        return {
            "authenticated": True,
            "session": {
                "username": session.username,
                "email": session.email,
                "name": session.name,
                "user_sub": session.user_sub,
            }
        }
    return {"authenticated": False, "session": None}


@app.get("/api/session/active-count")
def session_active_count() -> dict[str, object]:
    """Get the count of active sessions (admin info)."""
    session_manager = get_session_manager()
    return {"active_sessions": session_manager.get_active_sessions_count()}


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
    import boto3
    import os

    try:
        client = boto3.client(
            "bedrock-runtime",
            region_name=os.environ.get("AWS_REGION", "ap-south-1"),
            aws_access_key_id=os.environ.get("AWS_ACCESS_KEY_ID"),
            aws_secret_access_key=os.environ.get("AWS_SECRET_ACCESS_KEY"),
        )
        client.invoke_model(
            modelId="apac.anthropic.claude-3-5-sonnet-20241022-v2:0",
            contentType="application/json",
            accept="application/json",
            body='{"anthropic_version":"bedrock-2023-05-31","max_tokens":10,"messages":[{"role":"user","content":[{"type":"text","text":"Hi"}]}]}',
        )
    except Exception as exc:  # pragma: no cover - network/API failures
        raise HTTPException(status_code=400, detail=f"AWS Bedrock connection failed: {exc}") from exc

    return {"status": "ok", "message": "AWS Bedrock connection is valid."}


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
def upsert_sme(request: Request, payload: SMEProfileRequest) -> dict[str, object]:
    if not payload.name.strip():
        raise HTTPException(status_code=400, detail="SME name is required.")
    if not payload.organization.strip():
        raise HTTPException(status_code=400, detail="Organization is required.")
    if not payload.email.strip():
        raise HTTPException(status_code=400, detail="Email is required.")
    if "@" not in payload.email:
        raise HTTPException(status_code=400, detail="A valid email address is required.")
    if payload.teams_upn.strip() and "@" not in payload.teams_upn:
        raise HTTPException(status_code=400, detail="Teams sign-in name must be a valid user principal name.")
    if not payload.vertical.strip():
        raise HTTPException(status_code=400, detail="Vertical is required.")
    if not payload.expertise.strip():
        raise HTTPException(status_code=400, detail="Expertise is required.")
    data = payload.model_dump()
    data["profile_id"] = data.pop("id", None)
    data["actor_name"] = _actor_name(request, payload.actor_name)
    profile = session_store.upsert_sme(**data)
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
def upsert_project(request: Request, payload: ProjectRequest) -> dict[str, object]:
    if not payload.name.strip():
        raise HTTPException(status_code=400, detail="Project name is required.")
    data = payload.model_dump()
    data["actor_name"] = _actor_name(request, payload.actor_name)
    project = session_store.upsert_project(**data)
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
def assign_project_sme(project_id: int, request: Request, payload: ProjectSMERequest) -> dict[str, object]:
    if not session_store.get_project(project_id):
        raise HTTPException(status_code=404, detail="Project not found.")
    if not session_store.get_sme_by_id(payload.sme_profile_id):
        raise HTTPException(status_code=404, detail="SME not found.")
    profile = session_store.assign_sme_to_project(
        project_id=project_id,
        sme_profile_id=payload.sme_profile_id,
        scope=payload.scope,
        notes=payload.notes,
        actor_name=_actor_name(request, payload.actor_name),
    )
    return {"profile": profile}


@app.post("/api/projects/{project_id}/documents")
def add_project_document(project_id: int, request: Request, payload: ProjectDocumentRequest) -> dict[str, object]:
    if not payload.title.strip():
        raise HTTPException(status_code=400, detail="Document title is required.")
    if not payload.content.strip():
        raise HTTPException(status_code=400, detail="Document content is required.")
    actor_name = _actor_name(request, payload.actor_name)
    if payload.document_id:
        existing = session_store.get_project_document(payload.document_id)
        if not existing or int(existing["project_id"]) != project_id:
            raise HTTPException(status_code=404, detail="Document not found.")
        document = session_store.update_project_document(
            payload.document_id,
            title=payload.title,
            source_type=payload.source_type,
            content=payload.content,
            reference_link=payload.reference_link,
            external_key=payload.external_key,
            file_name=existing.get("file_name", ""),
            mime_type=existing.get("mime_type", ""),
            storage_path=existing.get("storage_path", ""),
            actor_name=actor_name,
        )
    else:
        document = session_store.add_project_document(
            project_id=project_id,
            title=payload.title,
            source_type=payload.source_type,
            content=payload.content,
            reference_link=payload.reference_link,
            external_key=payload.external_key,
            actor_name=actor_name,
        )
    return {"document": document}


@app.post("/api/projects/{project_id}/documents/upload")
async def add_uploaded_project_document(
    request: Request,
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
    resolved_actor_name = _actor_name(request, actor_name)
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
            actor_name=resolved_actor_name,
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
            actor_name=resolved_actor_name,
        )
    return {"document": document}


@app.post("/api/projects/{project_id}/documents/import-jira")
async def import_jira_issue_documents(project_id: int, request: Request, payload: JiraImportRequest) -> dict[str, object]:
    project = session_store.get_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found.")
    if project.get("project_type") != "full_discovery":
        raise HTTPException(status_code=400, detail="Jira issue ingestion is only supported for full discovery projects.")
    if not (JIRA_BASE_URL and JIRA_EMAIL and JIRA_API_TOKEN):
        raise HTTPException(status_code=400, detail="Jira import is not configured on the server.")

    issue_values = [value.strip() for value in payload.issue_values if value.strip()]
    if not issue_values:
        raise HTTPException(status_code=400, detail="At least one Jira issue key or URL is required.")

    actor_name = _actor_name(request, payload.actor_name)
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
                actor_name=actor_name,
            )
        else:
            document = session_store.add_project_document(
                project_id=project_id,
                title=str(issue_source["title"]),
                source_type="jira_issue",
                content=str(issue_source["content"]),
                reference_link=str(issue_source["issue_url"]),
                external_key=str(issue_source["issue_key"]),
                actor_name=actor_name,
            )
        if document:
            imported_documents.append(document)

    return {"documents": imported_documents}


@app.post("/api/projects/{project_id}/documents/import-website")
async def import_website_document(project_id: int, request: Request, payload: WebsiteImportRequest) -> dict[str, object]:
    if not session_store.get_project(project_id):
        raise HTTPException(status_code=404, detail="Project not found.")
    try:
        website_source = await fetch_website_source(payload.url)
    except httpx.HTTPStatusError as exc:
        raise HTTPException(status_code=400, detail=f"Website import failed: {exc.response.status_code} {exc.response.reason_phrase}") from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Website import failed: {exc}") from exc

    content = website_source["content"]
    if payload.notes.strip():
        content = f"{content}\n\nPM notes:\n{payload.notes.strip()}"

    actor_name = _actor_name(request, payload.actor_name)
    if payload.document_id:
        existing = session_store.get_project_document(payload.document_id)
        if not existing or int(existing["project_id"]) != project_id:
            raise HTTPException(status_code=404, detail="Document not found.")
        document = session_store.update_project_document(
            payload.document_id,
            title=website_source["title"],
            source_type="website",
            content=content,
            reference_link=website_source["url"],
            external_key=website_source["url"],
            file_name=existing.get("file_name", ""),
            mime_type=existing.get("mime_type", ""),
            storage_path=existing.get("storage_path", ""),
            actor_name=actor_name,
        )
    else:
        document = session_store.add_project_document(
            project_id=project_id,
            title=website_source["title"],
            source_type="website",
            content=content,
            reference_link=website_source["url"],
            external_key=website_source["url"],
            actor_name=actor_name,
        )
    return {"document": document}


@app.post("/api/documents/{document_id}/refresh-jira")
async def refresh_jira_issue_document(document_id: int, request: Request, payload: JiraImportRequest) -> dict[str, object]:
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
        actor_name=_actor_name(request, payload.actor_name),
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
def upsert_discovery_session(request: Request, payload: DiscoverySessionRequest) -> dict[str, object]:
    if not session_store.get_project(payload.project_id):
        raise HTTPException(status_code=404, detail="Project not found.")
    _validate_project_scoped_references(
        payload.project_id,
        pre_read_artifact_id=payload.pre_read_artifact_id,
    )
    data = payload.model_dump()
    data["actor_name"] = _actor_name(request, payload.actor_name)
    session = session_store.upsert_discovery_session(**data)
    return {"session": session}


@app.get("/api/sessions/{session_id}")
def get_discovery_session(session_id: int) -> dict[str, object]:
    session = session_store.get_discovery_session_detail(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
    return {"session": session}


@app.post("/api/sessions/{session_id}/interview")
async def continue_session_interview(session_id: int, request: Request, payload: SessionInterviewRequest) -> dict[str, object]:
    session = session_store.get_discovery_session_detail(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")

    actor_name = _actor_name(request, payload.actor_name)
    api_key = payload.api_key.strip() or settings.openai_api_key
    if not api_key:
        pass  # AWS Bedrock uses environment credentials, no API key needed

    workspace = session_store.project_workspace(int(session["project_id"]))
    if not workspace:
        raise HTTPException(status_code=404, detail="Project not found.")

    history = list(session.get("messages", []))
    prompt = payload.control_prompt.strip() or payload.message.strip() or "Begin the interview. Ask the first question only."
    if payload.message.strip():
        session_store.add_session_message(session_id, "user", payload.message.strip(), actor_name=actor_name)
        history.append({"role": "user", "content": payload.message.strip()})

    documents = workspace.get("documents", [])[:6]
    doc_context = "\n".join(
        f"- {document.get('title', 'Untitled source')} ({document.get('source_type', 'source')})"
        for document in documents
    )
    enhanced_context = "\n\n".join(
        part
        for part in [
            _architect_session_context(session, workspace),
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
            messages=history + ([] if payload.message.strip() else [{"role": "user", "content": prompt}]),
        )
    except Exception as exc:  # pragma: no cover
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    if payload.message.strip():
        _capture_architect_structured_input(session, workspace, payload.message.strip())
    session_store.add_session_message(session_id, "assistant", reply, actor_name=actor_name)
    await _deliver_channel_message(session, reply)
    updated = session_store.get_discovery_session_detail(session_id)
    return {"session": updated, "reply": reply}


@app.post("/api/sessions/{session_id}/messages")
def add_discovery_session_message(session_id: int, request: Request, payload: SessionMessageRequest) -> dict[str, object]:
    session = session_store.get_discovery_session_detail(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
    if not payload.content.strip():
        raise HTTPException(status_code=400, detail="Message content is required.")
    session_store.add_session_message(session_id, payload.role, payload.content.strip(), actor_name=_actor_name(request, payload.actor_name))
    if payload.role == "user":
        workspace = session_store.project_workspace(int(session["project_id"]))
        if workspace:
            _capture_architect_structured_input(session, workspace, payload.content.strip())
    updated = session_store.get_discovery_session_detail(session_id)
    return {"session": updated}


@app.patch("/api/session-messages/{message_id}")
def update_discovery_session_message(message_id: int, request: Request, payload: SessionMessageUpdateRequest) -> dict[str, object]:
    if not payload.content.strip():
        raise HTTPException(status_code=400, detail="Message content is required.")
    message = session_store.update_session_message(message_id, content=payload.content.strip(), actor_name=_actor_name(request, payload.actor_name))
    if not message:
        raise HTTPException(status_code=404, detail="Session message not found.")
    session = session_store.get_discovery_session_detail(int(message["session_id"]))
    if session and message.get("role") == "user":
        workspace = session_store.project_workspace(int(session["project_id"]))
        if workspace:
            _capture_architect_structured_input(session, workspace, payload.content.strip())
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
    seeded_question = _seed_async_session_question(updated, workspace, actor_name=request.actor_name)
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


@app.post("/api/sessions/{session_id}/teams/invite")
async def invite_session_to_teams(session_id: int, request: TeamsInviteRequest) -> dict[str, object]:
    session = session_store.get_discovery_session_detail(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
    if session.get("interaction_mode") != "async":
        raise HTTPException(status_code=400, detail="Teams is only supported for async sessions.")
    workspace = session_store.project_workspace(int(session["project_id"]))
    if not workspace:
        raise HTTPException(status_code=404, detail="Project not found.")
    if not TEAMS_RELAY_URL:
        raise HTTPException(status_code=400, detail="Teams messaging is not configured on the server.")

    sme_profile = (
        session_store.get_sme_by_id(int(session["sme_profile_id"]))
        if session.get("sme_profile_id")
        else None
    )
    channel_key, recipient = _resolve_teams_contact(sme_profile, request)
    if not channel_key:
        raise HTTPException(status_code=400, detail="The selected SME needs a Teams sign-in name before you can send an invite.")

    app_base_url = request.app_base_url.strip().rstrip("/")
    session_url = f"{app_base_url}/?project={session['project_id']}&session={session_id}" if app_base_url else ""
    updated = session_store.upsert_discovery_session(
        project_id=int(session["project_id"]),
        session_id=int(session["id"]),
        sme_profile_id=session.get("sme_profile_id"),
        title=str(session.get("title", "Discovery Session")),
        session_timestamp=str(session.get("session_timestamp", "") or ""),
        interaction_mode="async",
        channel_type="teams",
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
    invite_lines.append("Reply in this Teams chat in plain language to begin. Send pause or resume at any time. Send help for commands.")
    if session_url:
        invite_lines.append(f"Reference link: {session_url}")
    seeded_question = _seed_async_session_question(updated, workspace, actor_name=request.actor_name)
    if seeded_question:
        invite_lines.extend(["", "First question:", seeded_question])

    try:
        delivery = await send_teams_message(
            relay_url=TEAMS_RELAY_URL,
            channel_key=channel_key,
            body="\n".join(invite_lines),
            recipient=recipient,
        )
    except httpx.HTTPStatusError as exc:
        raise HTTPException(status_code=400, detail=f"Teams invite failed: {exc.response.text}") from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Teams invite failed: {exc}") from exc

    refreshed = session_store.get_discovery_session_detail(session_id)
    return {
        "session": refreshed,
        "invite": {
            "channel_key": channel_key,
            "session_url": session_url,
            "status": str(delivery.get("status", "")),
            "message_id": str(delivery.get("message_id", delivery.get("id", ""))),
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
    _validate_project_scoped_references(
        request.project_id,
        source_session_id=request.source_session_id,
        source_document_id=request.source_document_id,
    )
    entry = session_store.add_knowledge_entry(**request.model_dump())
    return {"entry": entry}


@app.post("/api/artifacts")
def add_artifact(request: Request, payload: ArtifactRequest) -> dict[str, object]:
    project = session_store.get_project(payload.project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found.")
    if not payload.title.strip():
        raise HTTPException(status_code=400, detail="Artifact title is required.")
    data = payload.model_dump()
    data["actor_name"] = _actor_name(request, payload.actor_name) or str(project.get("updated_by") or project.get("created_by") or "").strip()
    artifact = session_store.add_project_artifact(**data)
    return {"artifact": artifact}


@app.delete("/api/artifacts/{artifact_id}")
def delete_artifact(artifact_id: int) -> dict[str, object]:
    if not session_store.get_project_artifact(artifact_id):
        raise HTTPException(status_code=404, detail="Artifact not found.")
    return session_store.delete_project_artifact(artifact_id)


@app.post("/api/artifacts/{artifact_id}/refresh")
def refresh_artifact(artifact_id: int, request: Request, payload: ArtifactRefreshRequest) -> dict[str, object]:
    artifact = session_store.get_project_artifact(artifact_id)
    if not artifact:
        raise HTTPException(status_code=404, detail="Artifact not found.")

    workspace = session_store.project_workspace(artifact["project_id"])
    if not workspace:
        raise HTTPException(status_code=404, detail="Project not found.")
    actor_name = _actor_name(request, payload.actor_name) or _project_audit_actor(workspace.get("project"))
    if artifact["artifact_type"] == "jira_hierarchy_csv" and not str(workspace["project"].get("jira_project_key", "")).strip():
        raise HTTPException(status_code=400, detail="A Jira Project Key is required before generating Jira hierarchy CSV output.")

    content = _build_artifact_content(artifact["artifact_type"], workspace, payload.api_key)
    updated = session_store.update_project_artifact(
        artifact_id,
        content=content,
        review_status="needs_review",
        generation_status="current",
        refresh_note=payload.refresh_note,
        target_url=payload.target_url,
        mark_generated=True,
        actor_name=actor_name,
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
    actor_name = request.actor_name.strip() or _project_audit_actor(workspace.get("project"))

    content = _build_artifact_content(artifact["artifact_type"], workspace, request.api_key)
    artifact = session_store.update_project_artifact(
        artifact_id,
        content=content,
        review_status="needs_review",
        generation_status="current",
        refresh_note="Published to Confluence from the current project knowledge model.",
        mark_generated=True,
        actor_name=actor_name,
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
        actor_name=actor_name,
    )
    return {"artifact": updated, "publish_result": result}


@app.post("/api/artifacts/{artifact_id}/target-url")
def save_artifact_target_url(artifact_id: int, request: Request, payload: ArtifactTargetUrlRequest) -> dict[str, object]:
    artifact = session_store.get_project_artifact(artifact_id)
    if not artifact:
        raise HTTPException(status_code=404, detail="Artifact not found.")
    project = session_store.get_project(int(artifact["project_id"]))
    updated = session_store.update_project_artifact(
        artifact_id,
        target_url=payload.target_url,
        actor_name=_actor_name(request, payload.actor_name) or _project_audit_actor(project),
    )
    return {"artifact": updated}


@app.post("/api/artifacts/{artifact_id}/review")
def review_artifact(artifact_id: int, request: Request, payload: ArtifactReviewRequest) -> dict[str, object]:
    artifact = session_store.get_project_artifact(artifact_id)
    if not artifact:
        raise HTTPException(status_code=404, detail="Artifact not found.")
    project = session_store.get_project(int(artifact["project_id"]))

    updated = session_store.update_project_artifact(
        artifact_id,
        review_status=payload.review_status,
        refresh_note=payload.refresh_note,
        actor_name=_actor_name(request, payload.actor_name) or _project_audit_actor(project),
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
    synthesis_key = request.api_key.strip() if hasattr(request, "api_key") else ""
    synthesis_key = synthesis_key or settings.openai_api_key
    if synthesis_key:
        epics_content = agent.synthesize_artifact(
            api_key=synthesis_key,
            artifact_type="epics",
            workspace=workspace,
        )
        esac_content = agent.synthesize_artifact(
            api_key=synthesis_key,
            artifact_type="epics_stories_ac",
            workspace=workspace,
        )
        package = {
            "epics": epics_content,
            "epics_stories_ac": esac_content,
        }
        if str(workspace["project"].get("jira_project_key", "")).strip():
            package["jira_hierarchy_csv"] = build_jira_csv_from_epics_stories_ac(workspace["project"], esac_content)
    else:
        package = build_decomposition_package(workspace)
    artifact_titles = {
        "epics": "Epics",
        "epics_stories_ac": "Epics + stories + AC",
        "jira_hierarchy_csv": "Jira hierarchy CSV",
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


@app.post("/api/artifacts/{artifact_id}/create-jira")
async def create_jira_issues_from_artifact(artifact_id: int, request: JiraCreateRequest) -> dict[str, object]:
    artifact = session_store.get_project_artifact(artifact_id)
    if not artifact:
        raise HTTPException(status_code=404, detail="Artifact not found.")
    if artifact["artifact_type"] != "jira_hierarchy_csv":
        raise HTTPException(status_code=400, detail="Direct Jira creation is only supported from the Jira hierarchy CSV artifact.")
    if not JIRA_BASE_URL or not JIRA_EMAIL or not JIRA_API_TOKEN:
        raise HTTPException(status_code=400, detail="Jira direct-create is not configured on the server.")
    csv_text = str(artifact.get("content") or "").strip()
    if not csv_text:
        raise HTTPException(status_code=400, detail="Refresh the Jira hierarchy CSV artifact before creating issues in Jira.")
    try:
        created = await create_issues_from_jira_hierarchy_csv(
            base_url=JIRA_BASE_URL,
            cloud_id=JIRA_CLOUD_ID,
            email=JIRA_EMAIL,
            api_token=JIRA_API_TOKEN,
            csv_text=csv_text,
        )
        initiative_issue = next(
            (issue for issue in created.get("issues", []) if str(issue.get("issue_type", "")).strip().lower() == "initiative"),
            None,
        )
        initiative_url = str((initiative_issue or {}).get("issue_url", "")).strip()
        session_store.update_project_artifact(
            artifact_id,
            refresh_note="Created issues directly in Jira from the Jira hierarchy CSV artifact.",
            target_url=initiative_url,
            actor_name=request.actor_name,
        )
        return created
    except httpx.HTTPStatusError as exc:
        raise HTTPException(status_code=400, detail=f"Jira direct-create failed: {exc.response.text}") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Jira direct-create failed: {exc}") from exc


@app.post("/api/feedback/submit")
async def submit_feedback(request: Request, payload: FeedbackSubmitRequest) -> dict[str, object]:
    identity = getattr(request.state, "identity", None)
    actor_name = _actor_name(request, payload.actor_name)
    actor_email = str(getattr(identity, "email", "") or "").strip() if identity is not None else ""
    if not actor_email:
        actor_email = payload.actor_email.strip()

    if not JIRA_BASE_URL or not JIRA_EMAIL or not JIRA_API_TOKEN:
        raise HTTPException(status_code=400, detail="Jira is not configured on the server.")

    try:
        return await submit_feedback_request_to_jira(
            base_url=JIRA_BASE_URL,
            cloud_id=JIRA_CLOUD_ID,
            email=JIRA_EMAIL,
            api_token=JIRA_API_TOKEN,
            service_desk_id=FEEDBACK_SERVICE_DESK_ID,
            request_type_id=FEEDBACK_REQUEST_TYPE_ID,
            actor_name=actor_name,
            actor_email=actor_email,
            summary=payload.summary,
            description_text=payload.details,
            issue_type=payload.issue_type,
            app_version=settings.app_version,
            location_name="Web App",
        )
    except httpx.HTTPStatusError as exc:
        detail = exc.response.text.strip() or str(exc)
        raise HTTPException(status_code=400, detail=f"Feedback submission failed: {detail}") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Feedback submission failed: {exc}") from exc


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


@app.post("/webhooks/teams/messages")
async def teams_webhook(request: Request) -> Response:
    return await handle_teams_webhook(
        request=request,
        session_store=session_store,
        agent=agent,
        openai_api_key=WHATSAPP_OPENAI_API_KEY,
        teams_webhook_secret=TEAMS_WEBHOOK_SECRET,
        teams_relay_url=TEAMS_RELAY_URL,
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
