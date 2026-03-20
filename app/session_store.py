from __future__ import annotations

import re
import sqlite3
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DB_PATH = DATA_DIR / "sessions.db"


class SessionStore:
    def __init__(self, db_path: Path = DB_PATH) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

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
                    description TEXT NOT NULL DEFAULT '',
                    default_agent TEXT NOT NULL DEFAULT 'Expert Agent',
                    platform_context TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS project_documents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    project_id INTEGER NOT NULL,
                    title TEXT NOT NULL,
                    source_type TEXT NOT NULL DEFAULT 'uploaded',
                    content TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(project_id) REFERENCES projects(id)
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS sme_profiles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    whatsapp_phone TEXT NOT NULL UNIQUE,
                    linkedin_url TEXT NOT NULL DEFAULT '',
                    title TEXT NOT NULL DEFAULT '',
                    team TEXT NOT NULL DEFAULT '',
                    role_mode TEXT NOT NULL DEFAULT 'product',
                    vertical TEXT NOT NULL DEFAULT '',
                    expertise TEXT NOT NULL DEFAULT '',
                    notes TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )

    def get_session(self, phone: str, project_id: int | None = None) -> dict[str, Any]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM whatsapp_sessions WHERE phone = ?",
                (phone,),
            ).fetchone()
            if row:
                return dict(row)
            profile = self.get_sme_by_phone(phone)
            default = {
                "phone": phone,
                "participant_name": profile["name"] if profile else "",
                "participant_role": profile["role_mode"] if profile else "product",
                "project_id": project_id,
                "initiative_name": "",
                "topic": "",
                "supporting_context": self._combined_context(
                    profile,
                    self.project_context(project_id) if project_id else "",
                ),
            }
            conn.execute(
                """
                INSERT INTO whatsapp_sessions
                (phone, participant_name, participant_role, project_id, initiative_name, topic, supporting_context)
                VALUES (:phone, :participant_name, :participant_role, :project_id, :initiative_name, :topic, :supporting_context)
                """,
                default,
            )
            return default

    def _profile_context(self, profile: dict[str, Any] | None) -> str:
        if not profile:
            return ""
        parts = [
            f"SME profile: {profile.get('name', '')}",
            f"Title: {profile.get('title', '')}",
            f"Team: {profile.get('team', '')}",
            f"Vertical: {profile.get('vertical', '')}",
            f"Expertise: {profile.get('expertise', '')}",
            f"LinkedIn: {profile.get('linkedin_url', '')}",
            f"Notes: {profile.get('notes', '')}",
        ]
        return "\n".join(part for part in parts if part.split(": ", 1)[-1].strip())

    def _combined_context(self, profile: dict[str, Any] | None, project_context: str) -> str:
        parts = []
        profile_context = self._profile_context(profile)
        if project_context:
            parts.append(project_context)
        if profile_context:
            parts.append(profile_context)
        return "\n\n".join(parts)

    def update_session(self, phone: str, **fields: Any) -> dict[str, Any]:
        session = self.get_session(phone, fields.get("project_id"))
        session.update({k: v for k, v in fields.items() if v is not None})
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE whatsapp_sessions
                SET participant_name = :participant_name,
                    participant_role = :participant_role,
                    project_id = :project_id,
                    initiative_name = :initiative_name,
                    topic = :topic,
                    supporting_context = :supporting_context,
                    updated_at = CURRENT_TIMESTAMP
                WHERE phone = :phone
                """,
                session,
            )
        return session

    def add_message(self, phone: str, role: str, content: str) -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO whatsapp_messages (phone, role, content) VALUES (?, ?, ?)",
                (phone, role, content),
            )
            conn.execute(
                "UPDATE whatsapp_sessions SET updated_at = CURRENT_TIMESTAMP WHERE phone = ?",
                (phone,),
            )

    def get_messages(self, phone: str, limit: int = 24) -> list[dict[str, str]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT role, content
                FROM whatsapp_messages
                WHERE phone = ?
                ORDER BY id DESC
                LIMIT ?
                """,
                (phone, limit),
            ).fetchall()
        return [dict(row) for row in reversed(rows)]

    def reset_session(self, phone: str) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM whatsapp_messages WHERE phone = ?", (phone,))
            conn.execute(
                """
                UPDATE whatsapp_sessions
                SET participant_name = '',
                    participant_role = 'product',
                    project_id = NULL,
                    initiative_name = '',
                    topic = '',
                    supporting_context = '',
                    updated_at = CURRENT_TIMESTAMP
                WHERE phone = ?
                """,
                (phone,),
            )

    def export_session(self, phone: str) -> dict[str, Any]:
        return {
            "session": self.get_session(phone),
            "messages": self.get_messages(phone, limit=200),
        }

    def list_projects(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, name, description, default_agent, platform_context, created_at, updated_at
                FROM projects
                ORDER BY updated_at DESC, name ASC
                """
            ).fetchall()
        return [dict(row) for row in rows]

    def get_project(self, project_id: int) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT id, name, description, default_agent, platform_context, created_at, updated_at
                FROM projects
                WHERE id = ?
                """,
                (project_id,),
            ).fetchone()
        return dict(row) if row else None

    def upsert_project(
        self,
        *,
        name: str,
        description: str = "",
        default_agent: str = "Expert Agent",
        platform_context: str = "",
    ) -> dict[str, Any]:
        payload = {
            "name": name.strip(),
            "description": description.strip(),
            "default_agent": default_agent.strip() or "Expert Agent",
            "platform_context": platform_context.strip(),
        }
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO projects (name, description, default_agent, platform_context)
                VALUES (:name, :description, :default_agent, :platform_context)
                ON CONFLICT(name) DO UPDATE SET
                    description = excluded.description,
                    default_agent = excluded.default_agent,
                    platform_context = excluded.platform_context,
                    updated_at = CURRENT_TIMESTAMP
                """,
                payload,
            )
            row = conn.execute(
                "SELECT id, name, description, default_agent, platform_context, created_at, updated_at FROM projects WHERE name = ?",
                (payload["name"],),
            ).fetchone()
        return dict(row) if row else payload

    def list_project_documents(self, project_id: int) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, project_id, title, source_type, content, created_at, updated_at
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
    ) -> dict[str, Any]:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO project_documents (project_id, title, source_type, content)
                VALUES (?, ?, ?, ?)
                """,
                (project_id, title.strip(), source_type.strip() or "uploaded", content.strip()),
            )
            row = conn.execute(
                """
                SELECT id, project_id, title, source_type, content, created_at, updated_at
                FROM project_documents
                WHERE id = last_insert_rowid()
                """
            ).fetchone()
        return dict(row) if row else {}

    def project_context(self, project_id: int | None) -> str:
        if not project_id:
            return ""
        project = self.get_project(project_id)
        if not project:
            return ""
        docs = self.list_project_documents(project_id)
        parts = [
            f"Project: {project['name']}",
            f"Project description: {project.get('description', '')}",
            f"Assigned agent: {project.get('default_agent', '')}",
            f"Platform context: {project.get('platform_context', '')}",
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

    def list_smes(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, name, whatsapp_phone, linkedin_url, title, team, role_mode, vertical, expertise, notes,
                       created_at, updated_at
                FROM sme_profiles
                ORDER BY updated_at DESC, name ASC
                """
            ).fetchall()
        return [dict(row) for row in rows]

    def get_sme_by_id(self, profile_id: int) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT id, name, whatsapp_phone, linkedin_url, title, team, role_mode, vertical, expertise, notes,
                       created_at, updated_at
                FROM sme_profiles
                WHERE id = ?
                """,
                (profile_id,),
            ).fetchone()
        return dict(row) if row else None

    def get_sme_by_phone(self, phone: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT id, name, whatsapp_phone, linkedin_url, title, team, role_mode, vertical, expertise, notes,
                       created_at, updated_at
                FROM sme_profiles
                WHERE whatsapp_phone = ?
                """,
                (phone,),
            ).fetchone()
        return dict(row) if row else None

    def recommend_smes(self, topic: str, limit: int = 5) -> list[dict[str, Any]]:
        topic_tokens = self._tokens(topic)
        profiles = self.list_smes()
        ranked: list[tuple[int, dict[str, Any]]] = []
        for profile in profiles:
            corpus = " ".join(
                [
                    profile.get("name", ""),
                    profile.get("title", ""),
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
        name: str,
        whatsapp_phone: str,
        linkedin_url: str = "",
        title: str = "",
        team: str = "",
        role_mode: str = "product",
        vertical: str = "",
        expertise: str = "",
        notes: str = "",
    ) -> dict[str, Any]:
        payload = {
            "name": name.strip(),
            "whatsapp_phone": whatsapp_phone.strip(),
            "linkedin_url": linkedin_url.strip(),
            "title": title.strip(),
            "team": team.strip(),
            "role_mode": role_mode.strip() or "product",
            "vertical": vertical.strip(),
            "expertise": expertise.strip(),
            "notes": notes.strip(),
        }
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO sme_profiles
                (name, whatsapp_phone, linkedin_url, title, team, role_mode, vertical, expertise, notes)
                VALUES (:name, :whatsapp_phone, :linkedin_url, :title, :team, :role_mode, :vertical, :expertise, :notes)
                ON CONFLICT(whatsapp_phone) DO UPDATE SET
                    name = excluded.name,
                    linkedin_url = excluded.linkedin_url,
                    title = excluded.title,
                    team = excluded.team,
                    role_mode = excluded.role_mode,
                    vertical = excluded.vertical,
                    expertise = excluded.expertise,
                    notes = excluded.notes,
                    updated_at = CURRENT_TIMESTAMP
                """,
                payload,
            )
        return self.get_sme_by_phone(payload["whatsapp_phone"]) or payload
