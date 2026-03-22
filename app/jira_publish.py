from __future__ import annotations

import re
from typing import Any

import httpx


def _extract_issue_key(issue_value: str) -> str:
    value = issue_value.strip()
    match = re.search(r"\b([A-Z][A-Z0-9]+-\d+)\b", value)
    if match:
        return match.group(1)
    return value.rsplit("/", 1)[-1]


def _adf_paragraphs(text: str) -> list[dict[str, Any]]:
    blocks: list[dict[str, Any]] = []
    for paragraph in [part.strip() for part in text.split("\n\n") if part.strip()]:
        blocks.append(
            {
                "type": "paragraph",
                "content": [{"type": "text", "text": paragraph[:2000]}],
            }
        )
    return blocks or [{"type": "paragraph", "content": [{"type": "text", "text": "No content generated yet."}]}]


async def publish_change_request_to_jira(
    *,
    base_url: str,
    email: str,
    api_token: str,
    customer_field_id: str,
    workspace: dict[str, Any],
) -> dict[str, Any]:
    project = workspace["project"]
    issue_key = _extract_issue_key(project.get("plan_id") or project.get("target_issue_id") or project.get("cr_id") or "")
    if not issue_key:
      raise ValueError("A Jira Product Discovery issue ID or URL is required for publish.")

    issue_url = f"{base_url.rstrip('/')}/rest/api/3/issue/{issue_key}"
    auth = (email, api_token)

    change_request_artifact = next(
        (
            artifact
            for artifact in workspace["artifacts"]
            if artifact["artifact_type"] in {"change_request_summary", "discovery_summary"}
        ),
        None,
    )
    description_text = (
        change_request_artifact["content"]
        if change_request_artifact and change_request_artifact.get("content")
        else project.get("description", "")
    )
    fields: dict[str, Any] = {
        "summary": project["name"],
        "description": {
            "type": "doc",
            "version": 1,
            "content": _adf_paragraphs(description_text),
        },
    }
    if customer_field_id:
        fields[customer_field_id] = [{"value": organization} for organization in project.get("organizations", []) if organization]

    async with httpx.AsyncClient(timeout=30.0, auth=auth) as client:
        update_response = await client.put(
            issue_url,
            headers={"Accept": "application/json", "Content-Type": "application/json"},
            json={"fields": fields},
        )
        update_response.raise_for_status()

        attachment_url = f"{issue_url}/attachments"
        uploaded_attachments: list[str] = []
        for document in workspace.get("documents", []):
            filename = f"{document['title'].replace('/', '-').strip() or 'source-material'}.txt"
            files = {
                "file": (
                    filename,
                    (document.get("content", "") or "").encode("utf-8"),
                    "text/plain",
                )
            }
            attachment_response = await client.post(
                attachment_url,
                headers={"X-Atlassian-Token": "no-check", "Accept": "application/json"},
                files=files,
            )
            attachment_response.raise_for_status()
            uploaded_attachments.append(filename)

    return {
        "published": True,
        "issue_key": issue_key,
        "issue_url": issue_url,
        "attachments": uploaded_attachments,
    }


async def validate_jira_issue_access(
    *,
    base_url: str,
    email: str,
    api_token: str,
    issue_value: str,
) -> dict[str, Any]:
    issue_key = _extract_issue_key(issue_value)
    if not issue_key:
        raise ValueError("A PLAN value with a Jira Product Discovery issue ID or URL is required.")

    issue_url = f"{base_url.rstrip('/')}/rest/api/3/issue/{issue_key}"
    auth = (email, api_token)

    async with httpx.AsyncClient(timeout=30.0, auth=auth) as client:
        response = await client.get(
            issue_url,
            headers={"Accept": "application/json"},
            params={"fields": "summary,status"},
        )
        response.raise_for_status()
        payload = response.json()

    fields = payload.get("fields", {})
    status = fields.get("status", {}) or {}
    return {
        "valid": True,
        "issue_key": payload.get("key", issue_key),
        "summary": fields.get("summary", ""),
        "status": status.get("name", ""),
        "issue_url": issue_url,
    }
