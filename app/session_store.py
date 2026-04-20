from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path
from typing import Any, Optional


ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DB_PATH = DATA_DIR / "sessions.db"
UPLOADS_DIR = DATA_DIR / "uploads"


class SessionStore:
    def __init__(self, db_path: Path = DB_PATH) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _decode_project_row(self, row: Optional[sqlite3.Row]) -> Optional[dict[str, Any]]:
        if not row:
            return None
        project = dict(row)
        for key in ("organizations", "verticals", "collaborators", "operating_areas", "affected_personas"):
            raw = project.get(key, "[]") or "[]"
            try:
                project[key] = json.loads(raw)
            except json.JSONDecodeError:
                project[key] = []
        return project

    def _normalize_actor(self, actor_name: str | None) -> str:
        return (actor_name or "").strip()

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS whatsapp_sessions (
                    phone TEXT PRIMARY KEY,
                    participant_name TEXT NOT NULL DEFAULT '',
                    participant_role TEXT NOT NULL DEFAULT 'product',
                    project_id INTEGER,
                    initiative_name TEXT NOT NULL DEFAULT '',
                    topic TEXT NOT NULL DEFAULT '',
                    supporting_context TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            session_columns = {
                row["name"]
                for row in conn.execute("PRAGMA table_info(whatsapp_sessions)").fetchall()
            }
            if "project_id" not in session_columns:
                conn.execute("ALTER TABLE whatsapp_sessions ADD COLUMN project_id INTEGER")
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS whatsapp_messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    phone TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS projects (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    project_type TEXT NOT NULL DEFAULT 'full_discovery',
                    jira_project_key TEXT NOT NULL DEFAULT '',
                    description TEXT NOT NULL DEFAULT '',
                    novel_features TEXT NOT NULL DEFAULT '',
                    potential_later_phase_features TEXT NOT NULL DEFAULT '',
                    creator TEXT NOT NULL DEFAULT '',
                    collaborators TEXT NOT NULL DEFAULT '[]',
                    plan_id TEXT NOT NULL DEFAULT '',
                    confluence_page_url TEXT NOT NULL DEFAULT '',
                    cr_id TEXT NOT NULL DEFAULT '',
                    target_issue_id TEXT NOT NULL DEFAULT '',
                    default_agent TEXT NOT NULL DEFAULT 'Expert Agent',
                    platform_context TEXT NOT NULL DEFAULT '',
                    organizations TEXT NOT NULL DEFAULT '[]',
                    verticals TEXT NOT NULL DEFAULT '[]',
                    operating_areas TEXT NOT NULL DEFAULT '[]',
                    affected_personas TEXT NOT NULL DEFAULT '[]',
                    primary_operating_area TEXT NOT NULL DEFAULT '',
                    created_by TEXT NOT NULL DEFAULT '',
                    updated_by TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            project_columns = {
                row["name"]
                for row in conn.execute("PRAGMA table_info(projects)").fetchall()
            }
            for column_name, sql in {
                "project_type": "ALTER TABLE projects ADD COLUMN project_type TEXT NOT NULL DEFAULT 'full_discovery'",
                "jira_project_key": "ALTER TABLE projects ADD COLUMN jira_project_key TEXT NOT NULL DEFAULT ''",
                "novel_features": "ALTER TABLE projects ADD COLUMN novel_features TEXT NOT NULL DEFAULT ''",
                "potential_later_phase_features": "ALTER TABLE projects ADD COLUMN potential_later_phase_features TEXT NOT NULL DEFAULT ''",
                "creator": "ALTER TABLE projects ADD COLUMN creator TEXT NOT NULL DEFAULT ''",
                "collaborators": "ALTER TABLE projects ADD COLUMN collaborators TEXT NOT NULL DEFAULT '[]'",
                "plan_id": "ALTER TABLE projects ADD COLUMN plan_id TEXT NOT NULL DEFAULT ''",
                "confluence_page_url": "ALTER TABLE projects ADD COLUMN confluence_page_url TEXT NOT NULL DEFAULT ''",
                "cr_id": "ALTER TABLE projects ADD COLUMN cr_id TEXT NOT NULL DEFAULT ''",
                "target_issue_id": "ALTER TABLE projects ADD COLUMN target_issue_id TEXT NOT NULL DEFAULT ''",
                "organizations": "ALTER TABLE projects ADD COLUMN organizations TEXT NOT NULL DEFAULT '[]'",
                "verticals": "ALTER TABLE projects ADD COLUMN verticals TEXT NOT NULL DEFAULT '[]'",
                "operating_areas": "ALTER TABLE projects ADD COLUMN operating_areas TEXT NOT NULL DEFAULT '[]'",
                "affected_personas": "ALTER TABLE projects ADD COLUMN affected_personas TEXT NOT NULL DEFAULT '[]'",
                "primary_operating_area": "ALTER TABLE projects ADD COLUMN primary_operating_area TEXT NOT NULL DEFAULT ''",
                "created_by": "ALTER TABLE projects ADD COLUMN created_by TEXT NOT NULL DEFAULT ''",
                "updated_by": "ALTER TABLE projects ADD COLUMN updated_by TEXT NOT NULL DEFAULT ''",
            }.items():
                if column_name not in project_columns:
                    conn.execute(sql)
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS project_documents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    project_id INTEGER NOT NULL,
                    title TEXT NOT NULL,
                    source_type TEXT NOT NULL DEFAULT 'uploaded',
                    content TEXT NOT NULL DEFAULT '',
                    reference_link TEXT NOT NULL DEFAULT '',
                    external_key TEXT NOT NULL DEFAULT '',
                    file_name TEXT NOT NULL DEFAULT '',
                    mime_type TEXT NOT NULL DEFAULT '',
                    storage_path TEXT NOT NULL DEFAULT '',
                    created_by TEXT NOT NULL DEFAULT '',
                    updated_by TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(project_id) REFERENCES projects(id)
                )
                """
            )
            document_columns = {
                row["name"]
                for row in conn.execute("PRAGMA table_info(project_documents)").fetchall()
            }
            for column_name, sql in {
                "reference_link": "ALTER TABLE project_documents ADD COLUMN reference_link TEXT NOT NULL DEFAULT ''",
                "external_key": "ALTER TABLE project_documents ADD COLUMN external_key TEXT NOT NULL DEFAULT ''",
                "file_name": "ALTER TABLE project_documents ADD COLUMN file_name TEXT NOT NULL DEFAULT ''",
                "mime_type": "ALTER TABLE project_documents ADD COLUMN mime_type TEXT NOT NULL DEFAULT ''",
                "storage_path": "ALTER TABLE project_documents ADD COLUMN storage_path TEXT NOT NULL DEFAULT ''",
                "created_by": "ALTER TABLE project_documents ADD COLUMN created_by TEXT NOT NULL DEFAULT ''",
                "updated_by": "ALTER TABLE project_documents ADD COLUMN updated_by TEXT NOT NULL DEFAULT ''",
            }.items():
                if column_name not in document_columns:
                    conn.execute(sql)
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS discovery_sessions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    project_id INTEGER NOT NULL,
                    sme_profile_id INTEGER,
                    session_type TEXT NOT NULL DEFAULT 'discovery',
                    pre_read_artifact_id INTEGER,
                    title TEXT NOT NULL DEFAULT '',
                    session_timestamp TEXT NOT NULL DEFAULT '',
                    interaction_mode TEXT NOT NULL DEFAULT 'async',
                    channel_type TEXT NOT NULL DEFAULT 'web',
                    channel_key TEXT NOT NULL DEFAULT '',
                    status TEXT NOT NULL DEFAULT 'in_progress',
                    summary TEXT NOT NULL DEFAULT '',
                    participant_name TEXT NOT NULL DEFAULT '',
                    participant_role TEXT NOT NULL DEFAULT 'product',
                    initiative_name TEXT NOT NULL DEFAULT '',
                    topic TEXT NOT NULL DEFAULT '',
                    supporting_context TEXT NOT NULL DEFAULT '',
                    created_by TEXT NOT NULL DEFAULT '',
                    updated_by TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(project_id) REFERENCES projects(id),
                    FOREIGN KEY(sme_profile_id) REFERENCES sme_profiles(id)
                )
                """
            )
            discovery_columns = {
                row["name"]
                for row in conn.execute("PRAGMA table_info(discovery_sessions)").fetchall()
            }
            for column_name, sql in {
                "session_timestamp": "ALTER TABLE discovery_sessions ADD COLUMN session_timestamp TEXT NOT NULL DEFAULT ''",
                "session_type": "ALTER TABLE discovery_sessions ADD COLUMN session_type TEXT NOT NULL DEFAULT 'discovery'",
                "pre_read_artifact_id": "ALTER TABLE discovery_sessions ADD COLUMN pre_read_artifact_id INTEGER",
                "channel_type": "ALTER TABLE discovery_sessions ADD COLUMN channel_type TEXT NOT NULL DEFAULT 'web'",
                "channel_key": "ALTER TABLE discovery_sessions ADD COLUMN channel_key TEXT NOT NULL DEFAULT ''",
                "participant_name": "ALTER TABLE discovery_sessions ADD COLUMN participant_name TEXT NOT NULL DEFAULT ''",
                "participant_role": "ALTER TABLE discovery_sessions ADD COLUMN participant_role TEXT NOT NULL DEFAULT 'product'",
                "initiative_name": "ALTER TABLE discovery_sessions ADD COLUMN initiative_name TEXT NOT NULL DEFAULT ''",
                "topic": "ALTER TABLE discovery_sessions ADD COLUMN topic TEXT NOT NULL DEFAULT ''",
                "supporting_context": "ALTER TABLE discovery_sessions ADD COLUMN supporting_context TEXT NOT NULL DEFAULT ''",
                "created_by": "ALTER TABLE discovery_sessions ADD COLUMN created_by TEXT NOT NULL DEFAULT ''",
                "updated_by": "ALTER TABLE discovery_sessions ADD COLUMN updated_by TEXT NOT NULL DEFAULT ''",
            }.items():
                if column_name not in discovery_columns:
                    conn.execute(sql)
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS session_messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id INTEGER NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(session_id) REFERENCES discovery_sessions(id)
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS knowledge_entries (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    project_id INTEGER NOT NULL,
                    source_session_id INTEGER,
                    source_document_id INTEGER,
                    source_sme_profile_id INTEGER,
                    entry_type TEXT NOT NULL DEFAULT 'assumption',
                    review_status TEXT NOT NULL DEFAULT 'draft',
                    provenance_note TEXT NOT NULL DEFAULT '',
                    title TEXT NOT NULL,
                    content TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(project_id) REFERENCES projects(id),
                    FOREIGN KEY(source_session_id) REFERENCES discovery_sessions(id),
                    FOREIGN KEY(source_document_id) REFERENCES project_documents(id),
                    FOREIGN KEY(source_sme_profile_id) REFERENCES sme_profiles(id)
                )
                """
            )
            knowledge_columns = {
                row["name"]
                for row in conn.execute("PRAGMA table_info(knowledge_entries)").fetchall()
            }
            for column_name, sql in {
                "source_document_id": "ALTER TABLE knowledge_entries ADD COLUMN source_document_id INTEGER",
                "source_sme_profile_id": "ALTER TABLE knowledge_entries ADD COLUMN source_sme_profile_id INTEGER",
                "review_status": "ALTER TABLE knowledge_entries ADD COLUMN review_status TEXT NOT NULL DEFAULT 'draft'",
                "provenance_note": "ALTER TABLE knowledge_entries ADD COLUMN provenance_note TEXT NOT NULL DEFAULT ''",
            }.items():
                if column_name not in knowledge_columns:
                    conn.execute(sql)
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS project_artifacts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    project_id INTEGER NOT NULL,
                    artifact_type TEXT NOT NULL DEFAULT 'brief',
                    title TEXT NOT NULL,
                    content TEXT NOT NULL DEFAULT '',
                    review_status TEXT NOT NULL DEFAULT 'draft',
                    generation_status TEXT NOT NULL DEFAULT 'stale',
                    refresh_note TEXT NOT NULL DEFAULT '',
                    last_generated_at TEXT,
                    created_by TEXT NOT NULL DEFAULT '',
                    updated_by TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(project_id) REFERENCES projects(id)
                )
                """
                )
            artifact_columns = {
                row["name"]
                for row in conn.execute("PRAGMA table_info(project_artifacts)").fetchall()
            }
            for column_name, sql in {
                "review_status": "ALTER TABLE project_artifacts ADD COLUMN review_status TEXT NOT NULL DEFAULT 'draft'",
                "generation_status": "ALTER TABLE project_artifacts ADD COLUMN generation_status TEXT NOT NULL DEFAULT 'stale'",
                "refresh_note": "ALTER TABLE project_artifacts ADD COLUMN refresh_note TEXT NOT NULL DEFAULT ''",
                "last_generated_at": "ALTER TABLE project_artifacts ADD COLUMN last_generated_at TEXT",
                "target_url": "ALTER TABLE project_artifacts ADD COLUMN target_url TEXT NOT NULL DEFAULT ''",
                "created_by": "ALTER TABLE project_artifacts ADD COLUMN created_by TEXT NOT NULL DEFAULT ''",
                "updated_by": "ALTER TABLE project_artifacts ADD COLUMN updated_by TEXT NOT NULL DEFAULT ''",
            }.items():
                if column_name not in artifact_columns:
                    conn.execute(sql)
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS artifact_review_feedback (
                    artifact_id INTEGER PRIMARY KEY,
                    reviewer_name TEXT NOT NULL DEFAULT '',
                    business_clarity INTEGER NOT NULL DEFAULT 0,
                    completeness INTEGER NOT NULL DEFAULT 0,
                    granularity INTEGER NOT NULL DEFAULT 0,
                    ambiguity INTEGER NOT NULL DEFAULT 0,
                    traceability INTEGER NOT NULL DEFAULT 0,
                    delivery_usefulness INTEGER NOT NULL DEFAULT 0,
                    qe_automation_readiness INTEGER NOT NULL DEFAULT 0,
                    notes TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(artifact_id) REFERENCES project_artifacts(id)
                )
                """
            )
            artifact_review_feedback_columns = {
                row["name"]
                for row in conn.execute("PRAGMA table_info(artifact_review_feedback)").fetchall()
            }
            for column_name, sql in {
                "reviewer_name": "ALTER TABLE artifact_review_feedback ADD COLUMN reviewer_name TEXT NOT NULL DEFAULT ''",
                "business_clarity": "ALTER TABLE artifact_review_feedback ADD COLUMN business_clarity INTEGER NOT NULL DEFAULT 0",
                "completeness": "ALTER TABLE artifact_review_feedback ADD COLUMN completeness INTEGER NOT NULL DEFAULT 0",
                "granularity": "ALTER TABLE artifact_review_feedback ADD COLUMN granularity INTEGER NOT NULL DEFAULT 0",
                "ambiguity": "ALTER TABLE artifact_review_feedback ADD COLUMN ambiguity INTEGER NOT NULL DEFAULT 0",
                "traceability": "ALTER TABLE artifact_review_feedback ADD COLUMN traceability INTEGER NOT NULL DEFAULT 0",
                "delivery_usefulness": "ALTER TABLE artifact_review_feedback ADD COLUMN delivery_usefulness INTEGER NOT NULL DEFAULT 0",
                "qe_automation_readiness": "ALTER TABLE artifact_review_feedback ADD COLUMN qe_automation_readiness INTEGER NOT NULL DEFAULT 0",
                "notes": "ALTER TABLE artifact_review_feedback ADD COLUMN notes TEXT NOT NULL DEFAULT ''",
                "created_at": "ALTER TABLE artifact_review_feedback ADD COLUMN created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP",
                "updated_at": "ALTER TABLE artifact_review_feedback ADD COLUMN updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP",
            }.items():
                if column_name not in artifact_review_feedback_columns:
                    conn.execute(sql)
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS sme_profiles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    whatsapp_phone TEXT NOT NULL UNIQUE,
                    teams_user_id TEXT NOT NULL DEFAULT '',
                    teams_upn TEXT NOT NULL DEFAULT '',
                    teams_chat_id TEXT NOT NULL DEFAULT '',
                    persona_key TEXT NOT NULL DEFAULT '',
                    email TEXT NOT NULL DEFAULT '',
                    linkedin_url TEXT NOT NULL DEFAULT '',
                    linkedin_content TEXT NOT NULL DEFAULT '',
                    title TEXT NOT NULL DEFAULT '',
                    organization TEXT NOT NULL DEFAULT '',
                    team TEXT NOT NULL DEFAULT '',
                    role_mode TEXT NOT NULL DEFAULT 'product',
                    vertical TEXT NOT NULL DEFAULT '',
                    expertise TEXT NOT NULL DEFAULT '',
                    notes TEXT NOT NULL DEFAULT '',
                    created_by TEXT NOT NULL DEFAULT '',
                    updated_by TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            sme_columns = {
                row["name"]
                for row in conn.execute("PRAGMA table_info(sme_profiles)").fetchall()
            }
            if "linkedin_content" not in sme_columns:
                conn.execute("ALTER TABLE sme_profiles ADD COLUMN linkedin_content TEXT NOT NULL DEFAULT ''")
            if "persona_key" not in sme_columns:
                conn.execute("ALTER TABLE sme_profiles ADD COLUMN persona_key TEXT NOT NULL DEFAULT ''")
            if "email" not in sme_columns:
                conn.execute("ALTER TABLE sme_profiles ADD COLUMN email TEXT NOT NULL DEFAULT ''")
            if "organization" not in sme_columns:
                conn.execute("ALTER TABLE sme_profiles ADD COLUMN organization TEXT NOT NULL DEFAULT ''")
            if "teams_user_id" not in sme_columns:
                conn.execute("ALTER TABLE sme_profiles ADD COLUMN teams_user_id TEXT NOT NULL DEFAULT ''")
            if "teams_upn" not in sme_columns:
                conn.execute("ALTER TABLE sme_profiles ADD COLUMN teams_upn TEXT NOT NULL DEFAULT ''")
            if "teams_chat_id" not in sme_columns:
                conn.execute("ALTER TABLE sme_profiles ADD COLUMN teams_chat_id TEXT NOT NULL DEFAULT ''")
            if "created_by" not in sme_columns:
                conn.execute("ALTER TABLE sme_profiles ADD COLUMN created_by TEXT NOT NULL DEFAULT ''")
            if "updated_by" not in sme_columns:
                conn.execute("ALTER TABLE sme_profiles ADD COLUMN updated_by TEXT NOT NULL DEFAULT ''")
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS project_smes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    project_id INTEGER NOT NULL,
                    sme_profile_id INTEGER NOT NULL,
                    scope TEXT NOT NULL DEFAULT '',
                    notes TEXT NOT NULL DEFAULT '',
                    created_by TEXT NOT NULL DEFAULT '',
                    updated_by TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(project_id, sme_profile_id),
                    FOREIGN KEY(project_id) REFERENCES projects(id),
                    FOREIGN KEY(sme_profile_id) REFERENCES sme_profiles(id)
                )
                """
            )
            project_sme_columns = {
                row["name"]
                for row in conn.execute("PRAGMA table_info(project_smes)").fetchall()
            }
            if "created_by" not in project_sme_columns:
                conn.execute("ALTER TABLE project_smes ADD COLUMN created_by TEXT NOT NULL DEFAULT ''")
            if "updated_by" not in project_sme_columns:
                conn.execute("ALTER TABLE project_smes ADD COLUMN updated_by TEXT NOT NULL DEFAULT ''")
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS identity_audit_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    provider TEXT NOT NULL DEFAULT '',
                    event_type TEXT NOT NULL DEFAULT '',
                    actor_name TEXT NOT NULL DEFAULT '',
                    actor_email TEXT NOT NULL DEFAULT '',
                    actor_subject TEXT NOT NULL DEFAULT '',
                    actor_tenant_id TEXT NOT NULL DEFAULT '',
                    route TEXT NOT NULL DEFAULT '',
                    method TEXT NOT NULL DEFAULT '',
                    status_code INTEGER NOT NULL DEFAULT 0,
                    details TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )

    def get_session(self, phone: str, project_id: Optional[int] = None) -> dict[str, Any]:
        return self.get_channel_session(phone, channel_type="whatsapp", project_id=project_id)

    def _profile_context(self, profile: Optional[dict[str, Any]]) -> str:
        if not profile:
            return ""
        parts = [
            f"SME profile: {profile.get('name', '')}",
            f"Persona: {profile.get('persona_key', '').replace('_', ' ')}",
            f"Email: {profile.get('email', '')}",
            f"Teams user ID: {profile.get('teams_user_id', '')}",
            f"Teams UPN: {profile.get('teams_upn', '')}",
            f"Teams chat ID: {profile.get('teams_chat_id', '')}",
            f"Title: {profile.get('title', '')}",
            f"Organization: {profile.get('organization', '')}",
            f"Team: {profile.get('team', '')}",
            f"Vertical: {profile.get('vertical', '')}",
            f"Expertise: {profile.get('expertise', '')}",
            f"LinkedIn content: {profile.get('linkedin_content') or profile.get('linkedin_url', '')}",
            f"Notes: {profile.get('notes', '')}",
        ]
        return "\n".join(part for part in parts if part.split(": ", 1)[-1].strip())

    def _combined_context(self, profile: Optional[dict[str, Any]], project_context: str) -> str:
        parts = []
        profile_context = self._profile_context(profile)
        if project_context:
            parts.append(project_context)
        if profile_context:
            parts.append(profile_context)
        return "\n\n".join(parts)

    def update_session(self, phone: str, **fields: Any) -> dict[str, Any]:
        return self.update_channel_session(phone, channel_type="whatsapp", **fields)

    def add_message(self, phone: str, role: str, content: str) -> None:
        session = self.get_channel_session(phone, channel_type="whatsapp")
        self.add_session_message(session["id"], role, content)

    def get_messages(self, phone: str, limit: int = 24) -> list[dict[str, str]]:
        session = self.get_channel_session(phone, channel_type="whatsapp")
        return self.get_session_messages(session["id"], limit=limit)

    def reset_session(self, phone: str) -> None:
        self.reset_channel_session(phone, channel_type="whatsapp")

    def export_session(self, phone: str) -> dict[str, Any]:
        return self.export_channel_session(phone, channel_type="whatsapp")

    def list_projects(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, name, project_type, jira_project_key, description, novel_features, potential_later_phase_features, creator, collaborators, plan_id, confluence_page_url, cr_id, target_issue_id,
                       default_agent, platform_context, organizations, verticals, operating_areas, affected_personas, primary_operating_area,
                       created_by, updated_by, created_at, updated_at
                FROM projects
                ORDER BY updated_at DESC, name ASC
                """
            ).fetchall()
        return [self._decode_project_row(row) for row in rows if row]

    def list_discovery_sessions(self, project_id: int) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT ds.id, ds.project_id, ds.sme_profile_id, ds.session_type, ds.pre_read_artifact_id, ds.title, ds.session_timestamp, ds.interaction_mode, ds.channel_type, ds.channel_key,
                       ds.status, ds.summary, ds.participant_name, ds.participant_role, ds.initiative_name, ds.topic,
                       ds.supporting_context, ds.created_by, ds.updated_by, ds.created_at, ds.updated_at,
                       sp.name AS sme_name, sp.role_mode AS sme_role, sp.vertical AS sme_vertical,
                       pa.title AS pre_read_artifact_title, pa.artifact_type AS pre_read_artifact_type
                FROM discovery_sessions ds
                LEFT JOIN sme_profiles sp ON sp.id = ds.sme_profile_id
                LEFT JOIN project_artifacts pa ON pa.id = ds.pre_read_artifact_id
                WHERE ds.project_id = ?
                ORDER BY ds.updated_at DESC, ds.id DESC
                """,
                (project_id,),
            ).fetchall()
        return [dict(row) for row in rows]

    def get_discovery_session_detail(self, session_id: int) -> Optional[dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT ds.id, ds.project_id, ds.sme_profile_id, ds.session_type, ds.pre_read_artifact_id, ds.title, ds.session_timestamp, ds.interaction_mode, ds.channel_type, ds.channel_key,
                       ds.status, ds.summary, ds.participant_name, ds.participant_role, ds.initiative_name, ds.topic,
                       ds.supporting_context, ds.created_by, ds.updated_by, ds.created_at, ds.updated_at,
                       sp.name AS sme_name, sp.role_mode AS sme_role, sp.vertical AS sme_vertical,
                       pa.title AS pre_read_artifact_title, pa.artifact_type AS pre_read_artifact_type
                FROM discovery_sessions ds
                LEFT JOIN sme_profiles sp ON sp.id = ds.sme_profile_id
                LEFT JOIN project_artifacts pa ON pa.id = ds.pre_read_artifact_id
                WHERE ds.id = ?
                """,
                (session_id,),
            ).fetchone()
        if not row:
            return None
        session = dict(row)
        session["messages"] = self.get_session_messages(session_id, limit=200)
        return session

    def upsert_discovery_session(
        self,
        *,
        project_id: int,
        session_type: str = "discovery",
        pre_read_artifact_id: Optional[int] = None,
        title: str,
        session_timestamp: str = "",
        interaction_mode: str = "async",
        channel_type: str = "web",
        channel_key: str = "",
        status: str = "in_progress",
        summary: str = "",
        participant_name: str = "",
        participant_role: str = "product",
        initiative_name: str = "",
        topic: str = "",
        supporting_context: str = "",
        session_id: Optional[int] = None,
        sme_profile_id: Optional[int] = None,
        actor_name: str = "",
    ) -> dict[str, Any]:
        if sme_profile_id:
            self.assign_sme_to_project(project_id=project_id, sme_profile_id=sme_profile_id, actor_name=actor_name)
        actor = self._normalize_actor(actor_name)
        payload = {
            "project_id": project_id,
            "sme_profile_id": sme_profile_id,
            "session_type": session_type.strip() or "discovery",
            "pre_read_artifact_id": pre_read_artifact_id,
            "title": title.strip() or "Discovery Session",
            "session_timestamp": session_timestamp.strip(),
            "interaction_mode": interaction_mode.strip() or "async",
            "channel_type": channel_type.strip() or "web",
            "channel_key": channel_key.strip(),
            "status": status.strip() or "in_progress",
            "summary": summary.strip(),
            "participant_name": participant_name.strip(),
            "participant_role": participant_role.strip() or "product",
            "initiative_name": initiative_name.strip(),
            "topic": topic.strip(),
            "supporting_context": supporting_context.strip(),
            "actor_name": actor,
        }
        with self._connect() as conn:
            if session_id:
                update_sql = """
                    UPDATE discovery_sessions
                    SET sme_profile_id = :sme_profile_id,
                        session_type = :session_type,
                        pre_read_artifact_id = :pre_read_artifact_id,
                        title = :title,
                        session_timestamp = :session_timestamp,
                        interaction_mode = :interaction_mode,
                        channel_type = :channel_type,
                        channel_key = :channel_key,
                        status = :status,
                        summary = :summary,
                        participant_name = :participant_name,
                        participant_role = :participant_role,
                        initiative_name = :initiative_name,
                        topic = :topic,
                        supporting_context = :supporting_context,
                        updated_at = CURRENT_TIMESTAMP
                """
                if actor:
                    update_sql += ", updated_by = :actor_name"
                update_sql += """
                    WHERE id = :session_id AND project_id = :project_id
                """
                conn.execute(
                    update_sql,
                    {**payload, "session_id": session_id},
                )
                row = conn.execute(
                    """
                    SELECT id, project_id, sme_profile_id, session_type, pre_read_artifact_id, title, session_timestamp, interaction_mode, channel_type, channel_key, status, summary,
                           participant_name, participant_role, initiative_name, topic, supporting_context, created_by, updated_by, created_at, updated_at
                    FROM discovery_sessions
                    WHERE id = ? AND project_id = ?
                    """,
                    (session_id, project_id),
                ).fetchone()
            else:
                conn.execute(
                    """
                    INSERT INTO discovery_sessions
                    (project_id, sme_profile_id, session_type, pre_read_artifact_id, title, session_timestamp, interaction_mode, channel_type, channel_key, status, summary,
                     participant_name, participant_role, initiative_name, topic, supporting_context, created_by, updated_by)
                    VALUES (:project_id, :sme_profile_id, :session_type, :pre_read_artifact_id, :title, :session_timestamp, :interaction_mode, :channel_type, :channel_key, :status, :summary,
                            :participant_name, :participant_role, :initiative_name, :topic, :supporting_context, :actor_name, :actor_name)
                    """,
                    payload,
                )
                row = conn.execute(
                    """
                    SELECT id, project_id, sme_profile_id, session_type, pre_read_artifact_id, title, session_timestamp, interaction_mode, channel_type, channel_key, status, summary,
                           participant_name, participant_role, initiative_name, topic, supporting_context, created_by, updated_by, created_at, updated_at
                    FROM discovery_sessions
                    WHERE id = last_insert_rowid()
                    """
                ).fetchone()
        return dict(row) if row else payload

    def _get_session_by_id(self, session_id: int) -> Optional[dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT id, project_id, sme_profile_id, session_type, pre_read_artifact_id, title, session_timestamp, interaction_mode, channel_type, channel_key, status, summary,
                       participant_name, participant_role, initiative_name, topic, supporting_context, created_by, updated_by, created_at, updated_at
                FROM discovery_sessions
                WHERE id = ?
                """,
                (session_id,),
            ).fetchone()
        return dict(row) if row else None

    def delete_discovery_session(self, session_id: int) -> dict[str, Any]:
        session = self._get_session_by_id(session_id)
        if not session:
            return {"deleted": False, "session_id": session_id}
        with self._connect() as conn:
            conn.execute("DELETE FROM session_messages WHERE session_id = ?", (session_id,))
            conn.execute("DELETE FROM discovery_sessions WHERE id = ?", (session_id,))
        return {
            "deleted": True,
            "session_id": session_id,
            "project_id": session["project_id"],
            "title": session["title"],
        }

    def get_channel_session(
        self,
        channel_key: str,
        *,
        channel_type: str = "whatsapp",
        project_id: Optional[int] = None,
    ) -> dict[str, Any]:
        with self._connect() as conn:
            if project_id is None:
                row = conn.execute(
                    """
                    SELECT id
                    FROM discovery_sessions
                    WHERE channel_type = ? AND channel_key = ?
                    ORDER BY updated_at DESC, id DESC
                    LIMIT 1
                    """,
                    (channel_type, channel_key),
                ).fetchone()
            else:
                row = conn.execute(
                    """
                    SELECT id
                    FROM discovery_sessions
                    WHERE channel_type = ? AND channel_key = ? AND project_id = ?
                    ORDER BY updated_at DESC, id DESC
                    LIMIT 1
                    """,
                    (channel_type, channel_key, project_id),
                ).fetchone()
        if row:
            session = self._get_session_by_id(int(row["id"]))
            if session:
                return session

        profile = self.get_sme_by_channel(channel_type=channel_type, channel_key=channel_key)
        if project_id is None and profile:
            project_memberships = self.list_projects_for_sme(profile["id"])
            if len(project_memberships) == 1:
                project_id = project_memberships[0]["id"]
        default_project_id = project_id or self._default_project_id()
        if default_project_id is None:
            project = self.upsert_project(name="General Discovery", description="Auto-created default project.")
            default_project_id = int(project["id"])
        if profile:
            self.assign_sme_to_project(project_id=default_project_id, sme_profile_id=profile["id"])
        return self.upsert_discovery_session(
            project_id=default_project_id,
            sme_profile_id=profile["id"] if profile else None,
            title=f"{channel_type.title()} discovery session",
            interaction_mode="async",
            channel_type=channel_type,
            channel_key=channel_key,
            participant_name=profile["name"] if profile else "",
            participant_role=profile["role_mode"] if profile else "product",
            supporting_context=self._combined_context(
                profile,
                self.project_context(default_project_id),
            ),
        )

    def update_channel_session(self, channel_key: str, *, channel_type: str = "whatsapp", **fields: Any) -> dict[str, Any]:
        session = self.get_channel_session(channel_key, channel_type=channel_type, project_id=fields.get("project_id"))
        merged = {**session, **{k: v for k, v in fields.items() if v is not None}}
        if merged.get("sme_profile_id"):
            self.assign_sme_to_project(project_id=int(merged["project_id"]), sme_profile_id=int(merged["sme_profile_id"]))
        if not merged.get("supporting_context") and merged.get("project_id"):
            profile = self.get_sme_by_id(int(merged["sme_profile_id"])) if merged.get("sme_profile_id") else None
            merged["supporting_context"] = self._combined_context(profile, self.project_context(int(merged["project_id"])))
        return self.upsert_discovery_session(
            project_id=int(merged["project_id"]),
            session_id=int(merged["id"]),
            sme_profile_id=merged.get("sme_profile_id"),
            session_type=merged.get("session_type", "discovery"),
            pre_read_artifact_id=merged.get("pre_read_artifact_id"),
            title=merged.get("title", "Discovery Session"),
            interaction_mode=merged.get("interaction_mode", "async"),
            channel_type=merged.get("channel_type", channel_type),
            channel_key=merged.get("channel_key", channel_key),
            status=merged.get("status", "in_progress"),
            summary=merged.get("summary", ""),
            participant_name=merged.get("participant_name", ""),
            participant_role=merged.get("participant_role", "product"),
            initiative_name=merged.get("initiative_name", ""),
            topic=merged.get("topic", ""),
            supporting_context=merged.get("supporting_context", ""),
        )

    def add_session_message(self, session_id: int, role: str, content: str, actor_name: str = "") -> None:
        actor = self._normalize_actor(actor_name)
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO session_messages (session_id, role, content) VALUES (?, ?, ?)",
                (session_id, role, content),
            )
            if actor:
                conn.execute(
                    "UPDATE discovery_sessions SET updated_at = CURRENT_TIMESTAMP, updated_by = ? WHERE id = ?",
                    (actor, session_id),
                )
            else:
                conn.execute(
                    "UPDATE discovery_sessions SET updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                    (session_id,),
                )

    def get_session_messages(self, session_id: int, limit: int = 24) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, role, content
                FROM session_messages
                WHERE session_id = ?
                ORDER BY id DESC
                LIMIT ?
                """,
                (session_id, limit),
            ).fetchall()
        return [dict(row) for row in reversed(rows)]

    def update_session_message(self, message_id: int, *, content: str, actor_name: str = "") -> Optional[dict[str, Any]]:
        actor = self._normalize_actor(actor_name)
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE session_messages
                SET content = ?
                WHERE id = ?
                """,
                (content.strip(), message_id),
            )
            row = conn.execute(
                """
                SELECT id, session_id, role, content
                FROM session_messages
                WHERE id = ?
                """,
                (message_id,),
            ).fetchone()
            if row:
                if actor:
                    conn.execute(
                        "UPDATE discovery_sessions SET updated_at = CURRENT_TIMESTAMP, updated_by = ? WHERE id = ?",
                        (actor, row["session_id"]),
                    )
                else:
                    conn.execute(
                        "UPDATE discovery_sessions SET updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                        (row["session_id"],),
                    )
        return dict(row) if row else None

    def reset_channel_session(self, channel_key: str, *, channel_type: str = "whatsapp") -> None:
        session = self.get_channel_session(channel_key, channel_type=channel_type)
        with self._connect() as conn:
            conn.execute("DELETE FROM session_messages WHERE session_id = ?", (session["id"],))
        profile = self.get_sme_by_id(int(session["sme_profile_id"])) if session.get("sme_profile_id") else None
        self.upsert_discovery_session(
            project_id=int(session["project_id"]),
            session_id=int(session["id"]),
            sme_profile_id=session.get("sme_profile_id"),
            session_type=session.get("session_type", "discovery"),
            pre_read_artifact_id=session.get("pre_read_artifact_id"),
            title=session.get("title", f"{channel_type.title()} discovery session"),
            interaction_mode=session.get("interaction_mode", "async"),
            channel_type=channel_type,
            channel_key=channel_key,
            status="in_progress",
            summary="",
            participant_name=profile["name"] if profile else "",
            participant_role=profile["role_mode"] if profile else "product",
            initiative_name="",
            topic="",
            supporting_context=self._combined_context(profile, self.project_context(int(session["project_id"]))),
        )

    def export_channel_session(self, channel_key: str, *, channel_type: str = "whatsapp") -> dict[str, Any]:
        session = self.get_channel_session(channel_key, channel_type=channel_type)
        return {
            "session": session,
            "messages": self.get_session_messages(int(session["id"]), limit=200),
        }

    def list_knowledge_entries(self, project_id: int) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT ke.id, ke.project_id, ke.source_session_id, ke.source_document_id, ke.source_sme_profile_id,
                       ke.entry_type, ke.review_status, ke.provenance_note, ke.title, ke.content, ke.created_at, ke.updated_at,
                       ds.title AS source_session_title,
                       pd.title AS source_document_title,
                       sp.name AS source_sme_name
                FROM knowledge_entries ke
                LEFT JOIN discovery_sessions ds ON ds.id = ke.source_session_id AND ds.project_id = ke.project_id
                LEFT JOIN project_documents pd ON pd.id = ke.source_document_id AND pd.project_id = ke.project_id
                LEFT JOIN sme_profiles sp ON sp.id = ke.source_sme_profile_id
                WHERE ke.project_id = ?
                ORDER BY ke.updated_at DESC, ke.title ASC
                """,
                (project_id,),
            ).fetchall()
        return [dict(row) for row in rows]

    def add_knowledge_entry(
        self,
        *,
        project_id: int,
        entry_type: str,
        title: str,
        content: str = "",
        source_session_id: Optional[int] = None,
        source_document_id: Optional[int] = None,
        source_sme_profile_id: Optional[int] = None,
        review_status: str = "draft",
        provenance_note: str = "",
    ) -> dict[str, Any]:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO knowledge_entries (
                    project_id, source_session_id, source_document_id, source_sme_profile_id,
                    entry_type, review_status, provenance_note, title, content
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    project_id,
                    source_session_id,
                    source_document_id,
                    source_sme_profile_id,
                    entry_type.strip() or "assumption",
                    review_status.strip() or "draft",
                    provenance_note.strip(),
                    title.strip(),
                    content.strip(),
                ),
            )
            row = conn.execute(
                """
                SELECT id, project_id, source_session_id, source_document_id, source_sme_profile_id,
                       entry_type, review_status, provenance_note, title, content, created_at, updated_at
                FROM knowledge_entries
                WHERE id = last_insert_rowid()
                """
            ).fetchone()
        return dict(row) if row else {}

    def list_project_artifacts(self, project_id: int) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, project_id, artifact_type, title, content, review_status, generation_status,
                       refresh_note, target_url, last_generated_at, created_by, updated_by, created_at, updated_at
                FROM project_artifacts
                WHERE project_id = ?
                ORDER BY updated_at DESC, title ASC
                """,
                (project_id,),
            ).fetchall()
        return [dict(row) for row in rows]

    def add_project_artifact(
        self,
        *,
        project_id: int,
        artifact_type: str,
        title: str,
        content: str = "",
        review_status: str = "draft",
        generation_status: str = "stale",
        refresh_note: str = "",
        target_url: str = "",
        actor_name: str = "",
    ) -> dict[str, Any]:
        actor = self._normalize_actor(actor_name)
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO project_artifacts (
                    project_id, artifact_type, title, content, review_status, generation_status, refresh_note, target_url, created_by, updated_by
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    project_id,
                    artifact_type.strip() or "brief",
                    title.strip(),
                    content.strip(),
                    review_status.strip() or "draft",
                    generation_status.strip() or "stale",
                    refresh_note.strip(),
                    target_url.strip(),
                    actor,
                    actor,
                ),
            )
            row = conn.execute(
                """
                SELECT id, project_id, artifact_type, title, content, review_status, generation_status,
                       refresh_note, target_url, last_generated_at, created_by, updated_by, created_at, updated_at
                FROM project_artifacts
                WHERE id = last_insert_rowid()
                """
            ).fetchone()
        return dict(row) if row else {}

    def get_project_artifact(self, artifact_id: int) -> Optional[dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT id, project_id, artifact_type, title, content, review_status, generation_status,
                       refresh_note, target_url, last_generated_at, created_by, updated_by, created_at, updated_at
                FROM project_artifacts
                WHERE id = ?
                """,
                (artifact_id,),
            ).fetchone()
        return dict(row) if row else None

    def get_artifact_review_feedback(self, artifact_id: int) -> Optional[dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT artifact_id, reviewer_name, business_clarity, completeness, granularity, ambiguity,
                       traceability, delivery_usefulness, qe_automation_readiness, notes, created_at, updated_at
                FROM artifact_review_feedback
                WHERE artifact_id = ?
                """,
                (artifact_id,),
            ).fetchone()
        return dict(row) if row else None

    def upsert_artifact_review_feedback(
        self,
        artifact_id: int,
        *,
        reviewer_name: str = "",
        business_clarity: int = 0,
        completeness: int = 0,
        granularity: int = 0,
        ambiguity: int = 0,
        traceability: int = 0,
        delivery_usefulness: int = 0,
        qe_automation_readiness: int = 0,
        notes: str = "",
    ) -> Optional[dict[str, Any]]:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO artifact_review_feedback (
                    artifact_id, reviewer_name, business_clarity, completeness, granularity, ambiguity,
                    traceability, delivery_usefulness, qe_automation_readiness, notes
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(artifact_id) DO UPDATE SET
                    reviewer_name = excluded.reviewer_name,
                    business_clarity = excluded.business_clarity,
                    completeness = excluded.completeness,
                    granularity = excluded.granularity,
                    ambiguity = excluded.ambiguity,
                    traceability = excluded.traceability,
                    delivery_usefulness = excluded.delivery_usefulness,
                    qe_automation_readiness = excluded.qe_automation_readiness,
                    notes = excluded.notes,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (
                    artifact_id,
                    reviewer_name.strip(),
                    business_clarity,
                    completeness,
                    granularity,
                    ambiguity,
                    traceability,
                    delivery_usefulness,
                    qe_automation_readiness,
                    notes.strip(),
                ),
            )
            row = conn.execute(
                """
                SELECT artifact_id, reviewer_name, business_clarity, completeness, granularity, ambiguity,
                       traceability, delivery_usefulness, qe_automation_readiness, notes, created_at, updated_at
                FROM artifact_review_feedback
                WHERE artifact_id = ?
                """,
                (artifact_id,),
            ).fetchone()
        return dict(row) if row else None

    def update_project_artifact(
        self,
        artifact_id: int,
        *,
        content: Optional[str] = None,
        review_status: Optional[str] = None,
        generation_status: Optional[str] = None,
        refresh_note: Optional[str] = None,
        target_url: Optional[str] = None,
        mark_generated: bool = False,
        actor_name: str = "",
    ) -> Optional[dict[str, Any]]:
        updates: list[str] = []
        params: list[Any] = []
        actor = self._normalize_actor(actor_name)

        if content is not None:
            updates.append("content = ?")
            params.append(content.strip())
        if review_status is not None:
            updates.append("review_status = ?")
            params.append(review_status.strip() or "draft")
        if generation_status is not None:
            updates.append("generation_status = ?")
            params.append(generation_status.strip() or "stale")
        if refresh_note is not None:
            updates.append("refresh_note = ?")
            params.append(refresh_note.strip())
        if target_url is not None:
            updates.append("target_url = ?")
            params.append(target_url.strip())
        if mark_generated:
            updates.append("last_generated_at = CURRENT_TIMESTAMP")
        if actor:
            updates.append("updated_by = ?")
            params.append(actor)

        if not updates:
            return self.get_project_artifact(artifact_id)

        updates.append("updated_at = CURRENT_TIMESTAMP")
        params.append(artifact_id)

        with self._connect() as conn:
            conn.execute(
                f"""
                UPDATE project_artifacts
                SET {", ".join(updates)}
                WHERE id = ?
                """,
                params,
            )
            row = conn.execute(
                """
                SELECT id, project_id, artifact_type, title, content, review_status, generation_status,
                       refresh_note, target_url, last_generated_at, created_by, updated_by, created_at, updated_at
                FROM project_artifacts
                WHERE id = ?
                """,
                (artifact_id,),
            ).fetchone()
        return dict(row) if row else None

    def delete_project_artifact(self, artifact_id: int) -> dict[str, Any]:
        artifact = self.get_project_artifact(artifact_id)
        if not artifact:
            return {"deleted": False, "artifact_id": artifact_id}
        with self._connect() as conn:
            conn.execute("DELETE FROM artifact_review_feedback WHERE artifact_id = ?", (artifact_id,))
            conn.execute("DELETE FROM project_artifacts WHERE id = ?", (artifact_id,))
        return {
            "deleted": True,
            "artifact_id": artifact_id,
            "project_id": artifact["project_id"],
            "title": artifact["title"],
        }

    def project_workspace(self, project_id: int) -> Optional[dict[str, Any]]:
        project = self.get_project(project_id)
        if not project:
            return None
        smes = self.list_project_smes(project_id)
        sessions = self.list_discovery_sessions(project_id)
        knowledge = self.list_knowledge_entries(project_id)
        artifacts = self.list_project_artifacts(project_id)
        documents = self.list_project_documents(project_id)
        return {
            "project": project,
            "smes": smes,
            "sessions": sessions,
            "knowledge": knowledge,
            "artifacts": artifacts,
            "documents": documents,
        }

    def get_project(self, project_id: int) -> Optional[dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT id, name, project_type, jira_project_key, description, novel_features, potential_later_phase_features, creator, collaborators, plan_id, confluence_page_url, cr_id, target_issue_id,
                       default_agent, platform_context, organizations, verticals, operating_areas, affected_personas, primary_operating_area,
                       created_by, updated_by, created_at, updated_at
                FROM projects
                WHERE id = ?
                """,
                (project_id,),
            ).fetchone()
        return self._decode_project_row(row)

    def upsert_project(
        self,
        *,
        id: Optional[int] = None,
        name: str,
        project_type: str = "full_discovery",
        jira_project_key: str = "",
        description: str = "",
        novel_features: str = "",
        potential_later_phase_features: str = "",
        creator: str = "",
        collaborators: Optional[list[str]] = None,
        plan_id: str = "",
        confluence_page_url: str = "",
        cr_id: str = "",
        target_issue_id: str = "",
        default_agent: str = "Expert Agent",
        platform_context: str = "",
        organizations: Optional[list[str]] = None,
        verticals: Optional[list[str]] = None,
        operating_areas: Optional[list[str]] = None,
        affected_personas: Optional[list[str]] = None,
        primary_operating_area: str = "",
        actor_name: str = "",
    ) -> dict[str, Any]:
        actor = self._normalize_actor(actor_name)
        normalized_operating_areas = sorted({item.strip() for item in (operating_areas or []) if item.strip()})
        normalized_primary_operating_area = primary_operating_area.strip()
        if normalized_primary_operating_area and normalized_primary_operating_area not in normalized_operating_areas:
            normalized_operating_areas.append(normalized_primary_operating_area)
        payload = {
            "name": name.strip(),
            "project_type": project_type.strip() or "full_discovery",
            "jira_project_key": jira_project_key.strip().upper(),
            "description": description.strip(),
            "novel_features": novel_features.strip(),
            "potential_later_phase_features": potential_later_phase_features.strip(),
            "creator": creator.strip(),
            "collaborators": json.dumps(sorted({item.strip() for item in (collaborators or []) if item.strip()})),
            "plan_id": plan_id.strip(),
            "confluence_page_url": confluence_page_url.strip(),
            "cr_id": cr_id.strip(),
            "target_issue_id": target_issue_id.strip(),
            "default_agent": default_agent.strip() or "Expert Agent",
            "platform_context": platform_context.strip(),
            "organizations": json.dumps(sorted({item.strip() for item in (organizations or []) if item.strip()})),
            "verticals": json.dumps(sorted({item.strip() for item in (verticals or []) if item.strip()})),
            "operating_areas": json.dumps(normalized_operating_areas),
            "affected_personas": json.dumps(sorted({item.strip() for item in (affected_personas or []) if item.strip()})),
            "primary_operating_area": normalized_primary_operating_area,
            "created_by": actor,
            "updated_by": actor,
        }
        with self._connect() as conn:
            if id is not None:
                existing_row = conn.execute("SELECT id FROM projects WHERE id = ?", (id,)).fetchone()
            else:
                existing_row = None
            if existing_row:
                payload["id"] = id
                conn.execute(
                    """
                    UPDATE projects
                    SET name = :name,
                        project_type = :project_type,
                        jira_project_key = :jira_project_key,
                        description = :description,
                        novel_features = :novel_features,
                        potential_later_phase_features = :potential_later_phase_features,
                        creator = :creator,
                        collaborators = :collaborators,
                        plan_id = :plan_id,
                        confluence_page_url = :confluence_page_url,
                        cr_id = :cr_id,
                        target_issue_id = :target_issue_id,
                        default_agent = :default_agent,
                        platform_context = :platform_context,
                        organizations = :organizations,
                        verticals = :verticals,
                        operating_areas = :operating_areas,
                        affected_personas = :affected_personas,
                        primary_operating_area = :primary_operating_area,
                        updated_by = :updated_by,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = :id
                    """,
                    payload,
                )
                row = conn.execute(
                    "SELECT id, name, project_type, jira_project_key, description, novel_features, potential_later_phase_features, creator, collaborators, plan_id, confluence_page_url, cr_id, target_issue_id, default_agent, platform_context, organizations, verticals, operating_areas, affected_personas, primary_operating_area, created_by, updated_by, created_at, updated_at FROM projects WHERE id = ?",
                    (id,),
                ).fetchone()
            else:
                conn.execute(
                    """
                    INSERT INTO projects (name, project_type, jira_project_key, description, novel_features, potential_later_phase_features, creator, collaborators, plan_id, confluence_page_url, cr_id,
                                          target_issue_id, default_agent, platform_context, organizations, verticals, operating_areas, affected_personas,
                                          primary_operating_area, created_by, updated_by)
                    VALUES (:name, :project_type, :jira_project_key, :description, :novel_features, :potential_later_phase_features, :creator, :collaborators, :plan_id, :confluence_page_url, :cr_id,
                            :target_issue_id, :default_agent, :platform_context, :organizations, :verticals, :operating_areas, :affected_personas,
                            :primary_operating_area, :created_by, :updated_by)
                    ON CONFLICT(name) DO UPDATE SET
                        project_type = excluded.project_type,
                        jira_project_key = excluded.jira_project_key,
                        description = excluded.description,
                        novel_features = excluded.novel_features,
                        potential_later_phase_features = excluded.potential_later_phase_features,
                        creator = excluded.creator,
                        collaborators = excluded.collaborators,
                        plan_id = excluded.plan_id,
                        confluence_page_url = excluded.confluence_page_url,
                        cr_id = excluded.cr_id,
                        target_issue_id = excluded.target_issue_id,
                        default_agent = excluded.default_agent,
                        platform_context = excluded.platform_context,
                        organizations = excluded.organizations,
                        verticals = excluded.verticals,
                        operating_areas = excluded.operating_areas,
                        affected_personas = excluded.affected_personas,
                        primary_operating_area = excluded.primary_operating_area,
                        updated_by = excluded.updated_by,
                        updated_at = CURRENT_TIMESTAMP
                    """,
                    payload,
                )
                row = conn.execute(
                    "SELECT id, name, project_type, jira_project_key, description, novel_features, potential_later_phase_features, creator, collaborators, plan_id, confluence_page_url, cr_id, target_issue_id, default_agent, platform_context, organizations, verticals, operating_areas, affected_personas, primary_operating_area, created_by, updated_by, created_at, updated_at FROM projects WHERE name = ?",
                    (payload["name"],),
                ).fetchone()
        return self._decode_project_row(row) or payload

    def list_project_documents(self, project_id: int) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, project_id, title, source_type, content, reference_link, external_key, file_name, mime_type, storage_path,
                       created_by, updated_by, created_at, updated_at
                FROM project_documents
                WHERE project_id = ?
                ORDER BY updated_at DESC, title ASC
                """,
                (project_id,),
            ).fetchall()
        return [dict(row) for row in rows]

    def add_project_document(
        self,
        *,
        project_id: int,
        title: str,
        source_type: str = "uploaded",
        content: str,
        reference_link: str = "",
        external_key: str = "",
        file_name: str = "",
        mime_type: str = "",
        storage_path: str = "",
        actor_name: str = "",
    ) -> dict[str, Any]:
        actor = self._normalize_actor(actor_name)
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO project_documents (project_id, title, source_type, content, reference_link, external_key, file_name, mime_type, storage_path, created_by, updated_by)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    project_id,
                    title.strip(),
                    source_type.strip() or "uploaded",
                    content.strip(),
                    reference_link.strip(),
                    external_key.strip(),
                    file_name.strip(),
                    mime_type.strip(),
                    storage_path.strip(),
                    actor,
                    actor,
                ),
            )
            row = conn.execute(
                """
                SELECT id, project_id, title, source_type, content, reference_link, external_key, file_name, mime_type, storage_path,
                       created_by, updated_by, created_at, updated_at
                FROM project_documents
                WHERE id = last_insert_rowid()
                """
            ).fetchone()
        return dict(row) if row else {}

    def get_project_document(self, document_id: int) -> Optional[dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT id, project_id, title, source_type, content, reference_link, external_key, file_name, mime_type, storage_path,
                       created_by, updated_by, created_at, updated_at
                FROM project_documents
                WHERE id = ?
                """,
                (document_id,),
            ).fetchone()
        return dict(row) if row else None

    def get_project_document_by_external_key(self, project_id: int, external_key: str) -> Optional[dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT id, project_id, title, source_type, content, reference_link, external_key, file_name, mime_type, storage_path,
                       created_by, updated_by, created_at, updated_at
                FROM project_documents
                WHERE project_id = ? AND external_key = ?
                """,
                (project_id, external_key.strip()),
            ).fetchone()
        return dict(row) if row else None

    def update_project_document(
        self,
        document_id: int,
        *,
        title: str,
        source_type: str,
        content: str,
        reference_link: str = "",
        external_key: str = "",
        file_name: str = "",
        mime_type: str = "",
        storage_path: str = "",
        actor_name: str = "",
    ) -> Optional[dict[str, Any]]:
        actor = self._normalize_actor(actor_name)
        with self._connect() as conn:
            update_sql = """
                UPDATE project_documents
                SET title = ?, source_type = ?, content = ?, reference_link = ?, external_key = ?, file_name = ?, mime_type = ?, storage_path = ?, updated_at = CURRENT_TIMESTAMP
            """
            if actor:
                update_sql += ", updated_by = ?"
            update_sql += " WHERE id = ?"
            params: list[Any] = [
                title.strip(),
                source_type.strip() or "uploaded",
                content.strip(),
                reference_link.strip(),
                external_key.strip(),
                file_name.strip(),
                mime_type.strip(),
                storage_path.strip(),
            ]
            if actor:
                params.append(actor)
            params.append(document_id)
            conn.execute(
                update_sql,
                params,
            )
            row = conn.execute(
                """
                SELECT id, project_id, title, source_type, content, reference_link, external_key, file_name, mime_type, storage_path,
                       created_by, updated_by, created_at, updated_at
                FROM project_documents
                WHERE id = ?
                """,
                (document_id,),
            ).fetchone()
        return dict(row) if row else None

    def delete_project_document(self, document_id: int) -> dict[str, Any]:
        document = self.get_project_document(document_id)
        if not document:
            return {"deleted": False, "document_id": document_id}
        with self._connect() as conn:
            conn.execute("DELETE FROM project_documents WHERE id = ?", (document_id,))
        return {
            "deleted": True,
            "document_id": document_id,
            "project_id": document["project_id"],
            "title": document["title"],
        }

    def project_context(self, project_id: Optional[int]) -> str:
        if not project_id:
            return ""
        project = self.get_project(project_id)
        if not project:
            return ""
        docs = self.list_project_documents(project_id)
        parts = [
            f"Project: {project['name']}",
            f"Project type: {project.get('project_type', '')}",
            f"Project description: {project.get('description', '')}",
            f"Creator: {project.get('creator', '')}",
            f"Collaborators: {', '.join(project.get('collaborators', []))}",
            f"Plan ID: {project.get('plan_id', '')}",
            f"CR-ID: {project.get('cr_id', '')}",
            f"Target issue ID: {project.get('target_issue_id', '')}",
            f"Assigned agent: {project.get('default_agent', '')}",
            f"Platform context: {project.get('platform_context', '')}",
            f"Organizations: {', '.join(project.get('organizations', []))}",
            f"Verticals: {', '.join(project.get('verticals', []))}",
        ]
        for doc in docs:
            if doc.get("content", "").strip():
                parts.append(f"Preloaded document - {doc['title']} ({doc['source_type']}):\n{doc['content']}")
        filtered_parts = []
        for part in parts:
            if ": " in part:
                if part.split(": ", 1)[-1].strip():
                    filtered_parts.append(part)
            elif part.strip():
                filtered_parts.append(part)
        return "\n\n".join(filtered_parts)

    def record_identity_audit_event(
        self,
        *,
        provider: str,
        event_type: str,
        actor_name: str = "",
        actor_email: str = "",
        actor_subject: str = "",
        actor_tenant_id: str = "",
        route: str = "",
        method: str = "",
        status_code: int = 0,
        details: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        payload = {
            "provider": provider.strip(),
            "event_type": event_type.strip(),
            "actor_name": actor_name.strip(),
            "actor_email": actor_email.strip(),
            "actor_subject": actor_subject.strip(),
            "actor_tenant_id": actor_tenant_id.strip(),
            "route": route.strip(),
            "method": method.strip().upper(),
            "status_code": int(status_code),
            "details": json.dumps(details or {}, sort_keys=True),
        }
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO identity_audit_events (
                    provider, event_type, actor_name, actor_email, actor_subject, actor_tenant_id,
                    route, method, status_code, details
                )
                VALUES (:provider, :event_type, :actor_name, :actor_email, :actor_subject, :actor_tenant_id,
                        :route, :method, :status_code, :details)
                """,
                payload,
            )
            row = conn.execute(
                """
                SELECT id, provider, event_type, actor_name, actor_email, actor_subject, actor_tenant_id,
                       route, method, status_code, details, created_at
                FROM identity_audit_events
                WHERE id = last_insert_rowid()
                """
            ).fetchone()
        event = dict(row) if row else {}
        if event.get("details"):
            try:
                event["details"] = json.loads(str(event["details"]))
            except json.JSONDecodeError:
                event["details"] = {}
        return event

    def list_identity_audit_events(self, limit: int = 100) -> list[dict[str, Any]]:
        safe_limit = max(1, min(limit, 500))
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, provider, event_type, actor_name, actor_email, actor_subject, actor_tenant_id,
                       route, method, status_code, details, created_at
                FROM identity_audit_events
                ORDER BY id DESC
                LIMIT ?
                """,
                (safe_limit,),
            ).fetchall()
        events: list[dict[str, Any]] = []
        for row in rows:
            item = dict(row)
            try:
                item["details"] = json.loads(str(item.get("details") or "{}"))
            except json.JSONDecodeError:
                item["details"] = {}
            events.append(item)
        return events

    def _default_project_id(self) -> Optional[int]:
        projects = self.list_projects()
        return int(projects[0]["id"]) if projects else None

    def list_smes(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, name, persona_key,
                       CASE WHEN whatsapp_phone LIKE 'contact:%' THEN '' ELSE whatsapp_phone END AS whatsapp_phone,
                       teams_user_id, teams_upn, teams_chat_id,
                       email,
                       linkedin_url,
                       COALESCE(NULLIF(linkedin_content, ''), linkedin_url, '') AS linkedin_content,
                       title, organization, team, role_mode, vertical, expertise, notes,
                       created_by, updated_by, created_at, updated_at
                FROM sme_profiles
                ORDER BY updated_at DESC, name ASC
                """
            ).fetchall()
        return [dict(row) for row in rows]

    def get_sme_by_id(self, profile_id: int) -> Optional[dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT id, name, persona_key,
                       CASE WHEN whatsapp_phone LIKE 'contact:%' THEN '' ELSE whatsapp_phone END AS whatsapp_phone,
                       teams_user_id, teams_upn, teams_chat_id,
                       email,
                       linkedin_url,
                       COALESCE(NULLIF(linkedin_content, ''), linkedin_url, '') AS linkedin_content,
                       title, organization, team, role_mode, vertical, expertise, notes,
                       created_by, updated_by, created_at, updated_at
                FROM sme_profiles
                WHERE id = ?
                """,
                (profile_id,),
            ).fetchone()
        return dict(row) if row else None

    def assign_sme_to_project(
        self,
        *,
        project_id: int,
        sme_profile_id: int,
        scope: str = "",
        notes: str = "",
        actor_name: str = "",
    ) -> dict[str, Any]:
        actor = self._normalize_actor(actor_name)
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO project_smes (project_id, sme_profile_id, scope, notes, created_by, updated_by)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(project_id, sme_profile_id) DO UPDATE SET
                    scope = excluded.scope,
                    notes = excluded.notes,
                    updated_by = excluded.updated_by,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (project_id, sme_profile_id, scope.strip(), notes.strip(), actor, actor),
            )
            row = conn.execute(
                """
                SELECT ps.id, ps.project_id, ps.sme_profile_id, ps.scope, ps.notes, ps.created_by, ps.updated_by, ps.created_at, ps.updated_at,
                       sp.name, sp.persona_key,
                       CASE WHEN sp.whatsapp_phone LIKE 'contact:%' THEN '' ELSE sp.whatsapp_phone END AS whatsapp_phone,
                       sp.teams_user_id, sp.teams_upn, sp.teams_chat_id,
                       sp.email,
                       sp.linkedin_url,
                       COALESCE(NULLIF(sp.linkedin_content, ''), sp.linkedin_url, '') AS linkedin_content,
                       sp.title, sp.organization, sp.team, sp.role_mode, sp.vertical,
                       sp.expertise, sp.notes
                FROM project_smes ps
                JOIN sme_profiles sp ON sp.id = ps.sme_profile_id
                WHERE ps.project_id = ? AND ps.sme_profile_id = ?
                """,
                (project_id, sme_profile_id),
            ).fetchone()
        return dict(row) if row else {}

    def list_project_smes(self, project_id: int) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT ps.id AS project_sme_id, ps.project_id, ps.scope, ps.notes, ps.created_by, ps.updated_by, ps.created_at, ps.updated_at,
                       sp.id, sp.name, sp.persona_key,
                       CASE WHEN sp.whatsapp_phone LIKE 'contact:%' THEN '' ELSE sp.whatsapp_phone END AS whatsapp_phone,
                       sp.teams_user_id, sp.teams_upn, sp.teams_chat_id,
                       sp.email,
                       sp.linkedin_url,
                       COALESCE(NULLIF(sp.linkedin_content, ''), sp.linkedin_url, '') AS linkedin_content,
                       sp.title, sp.organization, sp.team, sp.role_mode, sp.vertical,
                       sp.expertise, sp.notes
                FROM project_smes ps
                JOIN sme_profiles sp ON sp.id = ps.sme_profile_id
                WHERE ps.project_id = ?
                ORDER BY sp.name ASC
                """,
                (project_id,),
            ).fetchall()
        return [dict(row) for row in rows]

    def delete_project_sme(self, project_id: int, sme_profile_id: int) -> dict[str, Any]:
        profile = self.get_sme_by_id(sme_profile_id)
        if not profile:
            return {"deleted": False, "project_id": project_id, "sme_profile_id": sme_profile_id}
        with self._connect() as conn:
            conn.execute(
                "DELETE FROM project_smes WHERE project_id = ? AND sme_profile_id = ?",
                (project_id, sme_profile_id),
            )
            membership_count = conn.execute(
                "SELECT COUNT(*) AS count FROM project_smes WHERE sme_profile_id = ?",
                (sme_profile_id,),
            ).fetchone()["count"]
            if membership_count == 0:
                conn.execute(
                    "UPDATE discovery_sessions SET sme_profile_id = NULL WHERE sme_profile_id = ?",
                    (sme_profile_id,),
                )
                conn.execute("DELETE FROM sme_profiles WHERE id = ?", (sme_profile_id,))
        return {
            "deleted": True,
            "project_id": project_id,
            "sme_profile_id": sme_profile_id,
            "profile_deleted": membership_count == 0,
            "name": profile["name"],
        }

    def list_projects_for_sme(self, sme_profile_id: int) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT p.id, p.name, p.project_type, p.jira_project_key, p.description, p.novel_features, p.potential_later_phase_features, p.creator, p.collaborators, p.plan_id, p.cr_id,
                       p.target_issue_id, p.default_agent, p.platform_context, p.organizations, p.verticals,
                       p.operating_areas, p.primary_operating_area, p.created_by, p.updated_by, p.created_at, p.updated_at
                FROM project_smes ps
                JOIN projects p ON p.id = ps.project_id
                WHERE ps.sme_profile_id = ?
                ORDER BY p.updated_at DESC, p.name ASC
                """,
                (sme_profile_id,),
            ).fetchall()
        return [self._decode_project_row(row) for row in rows if row]

    def delete_project(self, project_id: int) -> dict[str, Any]:
        project = self.get_project(project_id)
        if not project:
            return {"deleted": False, "project_id": project_id, "deleted_smes": [], "retained_smes": []}

        project_smes = self.list_project_smes(project_id)
        deleted_smes: list[int] = []
        retained_smes: list[int] = []

        with self._connect() as conn:
            artifact_ids = [
                row["id"]
                for row in conn.execute(
                    "SELECT id FROM project_artifacts WHERE project_id = ?",
                    (project_id,),
                ).fetchall()
            ]
            session_ids = [
                row["id"]
                for row in conn.execute(
                    "SELECT id FROM discovery_sessions WHERE project_id = ?",
                    (project_id,),
                ).fetchall()
            ]

            for artifact_id in artifact_ids:
                conn.execute("DELETE FROM artifact_review_feedback WHERE artifact_id = ?", (artifact_id,))

            if session_ids:
                placeholders = ",".join("?" for _ in session_ids)
                conn.execute(f"DELETE FROM session_messages WHERE session_id IN ({placeholders})", session_ids)

            conn.execute("DELETE FROM knowledge_entries WHERE project_id = ?", (project_id,))
            conn.execute("DELETE FROM project_documents WHERE project_id = ?", (project_id,))
            conn.execute("DELETE FROM project_artifacts WHERE project_id = ?", (project_id,))
            conn.execute("DELETE FROM discovery_sessions WHERE project_id = ?", (project_id,))
            conn.execute("DELETE FROM whatsapp_sessions WHERE project_id = ?", (project_id,))

            for profile in project_smes:
                sme_id = int(profile["id"])
                conn.execute(
                    "DELETE FROM project_smes WHERE project_id = ? AND sme_profile_id = ?",
                    (project_id, sme_id),
                )
                membership_count = conn.execute(
                    "SELECT COUNT(*) AS count FROM project_smes WHERE sme_profile_id = ?",
                    (sme_id,),
                ).fetchone()["count"]
                if membership_count == 0:
                    conn.execute("DELETE FROM sme_profiles WHERE id = ?", (sme_id,))
                    deleted_smes.append(sme_id)
                else:
                    retained_smes.append(sme_id)

            conn.execute("DELETE FROM projects WHERE id = ?", (project_id,))

        return {
            "deleted": True,
            "project_id": project_id,
            "project_name": project["name"],
            "deleted_smes": deleted_smes,
            "retained_smes": retained_smes,
        }

    def get_sme_by_phone(self, phone: str) -> Optional[dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT id, name, persona_key,
                       CASE WHEN whatsapp_phone LIKE 'contact:%' THEN '' ELSE whatsapp_phone END AS whatsapp_phone,
                       teams_user_id, teams_upn, teams_chat_id,
                       email,
                       linkedin_url,
                       COALESCE(NULLIF(linkedin_content, ''), linkedin_url, '') AS linkedin_content,
                       title, organization, team, role_mode, vertical, expertise, notes,
                       created_by, updated_by, created_at, updated_at
                FROM sme_profiles
                WHERE whatsapp_phone = ?
                """,
                (phone,),
            ).fetchone()
        return dict(row) if row else None

    def get_sme_by_teams_identity(self, *, teams_user_id: str = "", teams_upn: str = "", teams_chat_id: str = "") -> Optional[dict[str, Any]]:
        normalized_user_id = teams_user_id.strip()
        normalized_upn = teams_upn.strip().lower()
        normalized_chat_id = teams_chat_id.strip()
        if not normalized_user_id and not normalized_upn and not normalized_chat_id:
            return None
        conditions: list[str] = []
        params: list[str] = []
        if normalized_chat_id:
            conditions.append("teams_chat_id = ?")
            params.append(normalized_chat_id)
        if normalized_user_id:
            conditions.append("teams_user_id = ?")
            params.append(normalized_user_id)
        if normalized_upn:
            conditions.append("LOWER(teams_upn) = ?")
            params.append(normalized_upn)
        with self._connect() as conn:
            row = conn.execute(
                f"""
                SELECT id, name, persona_key,
                       CASE WHEN whatsapp_phone LIKE 'contact:%' THEN '' ELSE whatsapp_phone END AS whatsapp_phone,
                       teams_user_id, teams_upn, teams_chat_id,
                       email,
                       linkedin_url,
                       COALESCE(NULLIF(linkedin_content, ''), linkedin_url, '') AS linkedin_content,
                       title, organization, team, role_mode, vertical, expertise, notes,
                       created_by, updated_by, created_at, updated_at
                FROM sme_profiles
                WHERE {" OR ".join(conditions)}
                ORDER BY CASE WHEN teams_chat_id = ? THEN 0 ELSE 1 END,
                         CASE WHEN teams_user_id = ? THEN 0 ELSE 1 END,
                         CASE WHEN LOWER(teams_upn) = ? THEN 0 ELSE 1 END
                LIMIT 1
                """,
                [*params, normalized_chat_id, normalized_user_id, normalized_upn],
            ).fetchone()
        return dict(row) if row else None

    def get_sme_by_channel(self, *, channel_type: str, channel_key: str) -> Optional[dict[str, Any]]:
        if channel_type == "whatsapp":
            return self.get_sme_by_phone(channel_key)
        if channel_type == "teams":
            normalized = channel_key.strip()
            if normalized.startswith("teams:chat:"):
                return self.get_sme_by_teams_identity(teams_chat_id=normalized.removeprefix("teams:chat:"))
            if normalized.startswith("teams:user:"):
                return self.get_sme_by_teams_identity(teams_user_id=normalized.removeprefix("teams:user:"))
            if normalized.startswith("teams:upn:"):
                return self.get_sme_by_teams_identity(teams_upn=normalized.removeprefix("teams:upn:"))
        return None

    def recommend_smes(self, topic: str, limit: int = 5, project_id: Optional[int] = None) -> list[dict[str, Any]]:
        topic_tokens = self._tokens(topic)
        profiles = self.list_project_smes(project_id) if project_id else self.list_smes()
        ranked: list[tuple[int, dict[str, Any]]] = []
        for profile in profiles:
            corpus = " ".join(
                [
                    profile.get("name", ""),
                    profile.get("email", ""),
                    profile.get("title", ""),
                    profile.get("organization", ""),
                    profile.get("team", ""),
                    profile.get("role_mode", ""),
                    profile.get("vertical", ""),
                    profile.get("expertise", ""),
                    profile.get("notes", ""),
                ]
            )
            corpus_tokens = self._tokens(corpus)
            overlap = topic_tokens.intersection(corpus_tokens)
            score = len(overlap)
            if topic and topic.lower() in corpus.lower():
                score += 3
            if profile.get("vertical") and profile["vertical"].lower() in topic.lower():
                score += 2
            if profile.get("role_mode") and profile["role_mode"].replace("_", " ") in topic.lower():
                score += 2
            if score > 0:
                enriched = dict(profile)
                enriched["match_score"] = score
                enriched["match_terms"] = sorted(overlap)
                ranked.append((score, enriched))
        ranked.sort(key=lambda item: (-item[0], item[1]["name"].lower()))
        return [item[1] for item in ranked[:limit]]

    def _tokens(self, text: str) -> set[str]:
        return {token for token in re.findall(r"[a-z0-9]+", text.lower()) if len(token) > 2}

    def upsert_sme(
        self,
        *,
        profile_id: Optional[int] = None,
        persona_key: str = "",
        name: str,
        whatsapp_phone: str,
        teams_user_id: str = "",
        teams_upn: str = "",
        teams_chat_id: str = "",
        email: str = "",
        linkedin_url: str = "",
        linkedin_content: str = "",
        title: str = "",
        organization: str = "",
        team: str = "",
        role_mode: str = "product",
        vertical: str = "",
        expertise: str = "",
        notes: str = "",
        actor_name: str = "",
    ) -> dict[str, Any]:
        actor = self._normalize_actor(actor_name)
        payload = {
            "name": name.strip(),
            "whatsapp_phone": whatsapp_phone.strip() or f"contact:{email.strip().lower()}",
            "teams_user_id": teams_user_id.strip(),
            "teams_upn": teams_upn.strip().lower(),
            "teams_chat_id": teams_chat_id.strip(),
            "persona_key": persona_key.strip(),
            "email": email.strip().lower(),
            "linkedin_url": linkedin_url.strip(),
            "linkedin_content": linkedin_content.strip(),
            "title": title.strip(),
            "organization": organization.strip(),
            "team": team.strip(),
            "role_mode": role_mode.strip() or "product",
            "vertical": vertical.strip(),
            "expertise": expertise.strip(),
            "notes": notes.strip(),
            "actor_name": actor,
        }
        with self._connect() as conn:
            if profile_id:
                update_sql = """
                    UPDATE sme_profiles
                    SET name = :name,
                        whatsapp_phone = :whatsapp_phone,
                        teams_user_id = :teams_user_id,
                        teams_upn = :teams_upn,
                        teams_chat_id = :teams_chat_id,
                        persona_key = :persona_key,
                        email = :email,
                        linkedin_url = :linkedin_url,
                        linkedin_content = :linkedin_content,
                        title = :title,
                        organization = :organization,
                        team = :team,
                        role_mode = :role_mode,
                        vertical = :vertical,
                        expertise = :expertise,
                        notes = :notes,
                        updated_at = CURRENT_TIMESTAMP
                """
                if actor:
                    update_sql += ", updated_by = :actor_name"
                update_sql += " WHERE id = :profile_id"
                conn.execute(
                    update_sql,
                    {**payload, "profile_id": profile_id},
                )
            else:
                conn.execute(
                    """
                    INSERT INTO sme_profiles
                    (name, whatsapp_phone, teams_user_id, teams_upn, teams_chat_id, persona_key, email, linkedin_url, linkedin_content, title, organization, team, role_mode, vertical, expertise, notes, created_by, updated_by)
                    VALUES (:name, :whatsapp_phone, :teams_user_id, :teams_upn, :teams_chat_id, :persona_key, :email, :linkedin_url, :linkedin_content, :title, :organization, :team, :role_mode, :vertical, :expertise, :notes, :actor_name, :actor_name)
                    ON CONFLICT(whatsapp_phone) DO UPDATE SET
                        name = excluded.name,
                        teams_user_id = excluded.teams_user_id,
                        teams_upn = excluded.teams_upn,
                        teams_chat_id = excluded.teams_chat_id,
                        persona_key = excluded.persona_key,
                        email = excluded.email,
                        linkedin_url = excluded.linkedin_url,
                        linkedin_content = excluded.linkedin_content,
                        title = excluded.title,
                        organization = excluded.organization,
                        team = excluded.team,
                        role_mode = excluded.role_mode,
                        vertical = excluded.vertical,
                        expertise = excluded.expertise,
                        notes = excluded.notes,
                        updated_by = excluded.updated_by,
                        updated_at = CURRENT_TIMESTAMP
                    """,
                    payload,
                )
        if profile_id:
            return self.get_sme_by_id(profile_id) or payload
        return self.get_sme_by_phone(payload["whatsapp_phone"]) or payload
