from __future__ import annotations

import re
from typing import Any


def _tokenize(text: str) -> list[str]:
    return [token for token in re.findall(r"[a-z0-9]+", text.lower()) if token]


def _score_text(query_tokens: list[str], text: str) -> int:
    haystack = text.lower()
    return sum(1 for token in query_tokens if token in haystack)


def _join_text(values: list[Any]) -> str:
    return " ".join(str(value) for value in values if value)


def project_context_manifest(workspace: dict[str, Any]) -> dict[str, Any]:
    return {
        "project_id": workspace["project"]["id"],
        "project_name": workspace["project"]["name"],
        "available_scopes": ["project", "smes", "sessions", "knowledge", "artifacts", "documents"],
        "counts": {
            "smes": len(workspace["smes"]),
            "sessions": len(workspace["sessions"]),
            "knowledge": len(workspace["knowledge"]),
            "artifacts": len(workspace["artifacts"]),
            "documents": len(workspace["documents"]),
        },
    }


def query_project_context(
    workspace: dict[str, Any],
    query: str,
    scopes: list[str] | None = None,
    limit: int = 8,
) -> dict[str, Any]:
    query_tokens = _tokenize(query)
    allowed_scopes = set(scopes or ["project", "smes", "sessions", "knowledge", "artifacts", "documents"])
    matches: list[dict[str, Any]] = []

    def add_match(scope: str, item_id: int | None, title: str, snippet: str, text: str, source_label: str = ""):
        score = _score_text(query_tokens, text)
        if score <= 0 and query_tokens:
            return
        matches.append(
            {
                "scope": scope,
                "item_id": item_id,
                "title": title,
                "snippet": snippet.strip(),
                "source_label": source_label,
                "score": score,
            }
        )

    project = workspace["project"]
    if "project" in allowed_scopes:
        add_match(
            "project",
            project["id"],
            project["name"],
            project.get("description") or project.get("platform_context") or "Project context",
            _join_text(
                [
                    project.get("name"),
                    project.get("description"),
                    project.get("platform_context"),
                    project.get("project_type"),
                    project.get("target_issue_id"),
                ]
            ),
        )

    if "smes" in allowed_scopes:
        for profile in workspace["smes"]:
            text = _join_text(
                [
                    profile.get("name"),
                    profile.get("title"),
                    profile.get("team"),
                    profile.get("vertical"),
                    profile.get("expertise"),
                    profile.get("role_mode"),
                ]
            )
            add_match(
                "smes",
                profile["id"],
                profile["name"],
                profile.get("expertise") or profile.get("title") or profile.get("team") or "SME profile",
                text,
                source_label=profile.get("role_mode", ""),
            )

    if "sessions" in allowed_scopes:
        for session in workspace["sessions"]:
            text = _join_text(
                [
                    session.get("title"),
                    session.get("summary"),
                    session.get("interaction_mode"),
                    session.get("status"),
                    session.get("sme_name"),
                    session.get("sme_role"),
                ]
            )
            add_match(
                "sessions",
                session["id"],
                session["title"],
                session.get("summary") or "Discovery session",
                text,
                source_label=session.get("interaction_mode", ""),
            )

    if "knowledge" in allowed_scopes:
        for entry in workspace["knowledge"]:
            text = _join_text(
                [
                    entry.get("entry_type"),
                    entry.get("title"),
                    entry.get("content"),
                    entry.get("review_status"),
                    entry.get("source_session_title"),
                    entry.get("source_document_title"),
                    entry.get("source_sme_name"),
                ]
            )
            add_match(
                "knowledge",
                entry["id"],
                entry["title"],
                entry.get("content") or entry.get("provenance_note") or "Knowledge entry",
                text,
                source_label=entry.get("entry_type", ""),
            )

    if "artifacts" in allowed_scopes:
        for artifact in workspace["artifacts"]:
            text = _join_text(
                [
                    artifact.get("artifact_type"),
                    artifact.get("title"),
                    artifact.get("content"),
                    artifact.get("review_status"),
                    artifact.get("generation_status"),
                ]
            )
            add_match(
                "artifacts",
                artifact["id"],
                artifact["title"],
                artifact.get("content") or "Generated artifact",
                text,
                source_label=artifact.get("artifact_type", ""),
            )

    if "documents" in allowed_scopes:
        for document in workspace["documents"]:
            text = _join_text(
                [
                    document.get("title"),
                    document.get("source_type"),
                    document.get("content"),
                ]
            )
            add_match(
                "documents",
                document["id"],
                document["title"],
                document.get("content") or "Source material",
                text,
                source_label=document.get("source_type", ""),
            )

    sorted_matches = sorted(matches, key=lambda item: (-item["score"], item["scope"], item["title"]))[:limit]
    return {
        "query": query,
        "scopes": sorted(allowed_scopes),
        "results": sorted_matches,
        "manifest": project_context_manifest(workspace),
    }
