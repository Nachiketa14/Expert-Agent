from __future__ import annotations

import csv
from io import StringIO
from pathlib import Path
import re
from typing import Any

import httpx


def _uses_scoped_atlassian_token(api_token: str) -> bool:
    return api_token.strip().startswith("ATATT")


async def _resolve_cloud_id(base_url: str) -> str:
    tenant_info_url = f"{base_url.rstrip('/')}/_edge/tenant_info"
    async with httpx.AsyncClient(timeout=15.0) as client:
        response = await client.get(tenant_info_url, headers={"Accept": "application/json"})
        response.raise_for_status()
        payload = response.json()
    cloud_id = str(payload.get("cloudId") or "").strip()
    if not cloud_id:
        raise ValueError("Atlassian cloud ID could not be resolved from the Jira base URL.")
    return cloud_id


async def _jira_api_base(base_url: str, cloud_id: str, api_token: str) -> str:
    if not _uses_scoped_atlassian_token(api_token):
        return base_url.rstrip("/")
    resolved_cloud_id = cloud_id.strip() or await _resolve_cloud_id(base_url)
    return f"https://api.atlassian.com/ex/jira/{resolved_cloud_id}"


def _extract_issue_key(issue_value: str) -> str:
    value = issue_value.strip()
    match = re.search(r"\b([A-Z][A-Z0-9]+-\d+)\b", value)
    if match:
        return match.group(1)
    return value.rsplit("/", 1)[-1]


def _adf_paragraphs(text: str) -> list[dict[str, Any]]:
    blocks: list[dict[str, Any]] = []
    current_list_items: list[str] = []

    def flush_list() -> None:
        nonlocal current_list_items
        if not current_list_items:
            return
        blocks.append(
            {
                "type": "bulletList",
                "content": [
                    {
                        "type": "listItem",
                        "content": [
                            {
                                "type": "paragraph",
                                "content": [{"type": "text", "text": item[:2000]}],
                            }
                        ],
                    }
                    for item in current_list_items
                ],
            }
        )
        current_list_items = []

    for raw_line in [line.rstrip() for line in text.splitlines()]:
        line = raw_line.strip()
        if not line:
            flush_list()
            continue
        if line.startswith("- "):
            current_list_items.append(line[2:].strip())
            continue
        flush_list()
        if line.startswith("## "):
            blocks.append(
                {
                    "type": "heading",
                    "attrs": {"level": 2},
                    "content": [{"type": "text", "text": line[3:].strip()[:2000]}],
                }
            )
            continue
        if line.startswith("# "):
            blocks.append(
                {
                    "type": "heading",
                    "attrs": {"level": 1},
                    "content": [{"type": "text", "text": line[2:].strip()[:2000]}],
                }
            )
            continue
        blocks.append(
            {
                "type": "paragraph",
                "content": [{"type": "text", "text": line[:2000]}],
            }
        )
    flush_list()
    return blocks or [{"type": "paragraph", "content": [{"type": "text", "text": "No content generated yet."}]}]


def _adf_to_text(node: Any) -> str:
    if not node:
        return ""
    if isinstance(node, str):
        return node
    if isinstance(node, list):
        parts = [_adf_to_text(item) for item in node]
        return "\n".join(part for part in parts if part).strip()
    if not isinstance(node, dict):
        return ""

    node_type = node.get("type", "")
    content = node.get("content", []) or []

    if node_type == "text":
        return str(node.get("text", ""))
    if node_type in {"paragraph", "heading"}:
        return "".join(_adf_to_text(item) for item in content).strip()
    if node_type == "hardBreak":
        return "\n"
    if node_type in {"bulletList", "orderedList"}:
        bullet_lines: list[str] = []
        for item in content:
            item_text = _adf_to_text(item).strip()
            if item_text:
                bullet_lines.append(f"- {item_text}")
        return "\n".join(bullet_lines)
    if node_type == "listItem":
        return "\n".join(part for part in (_adf_to_text(item).strip() for item in content) if part)
    if node_type == "doc":
        return "\n\n".join(part for part in (_adf_to_text(item).strip() for item in content) if part)
    return "\n".join(part for part in (_adf_to_text(item).strip() for item in content) if part)


def _build_issue_source_content(payload: dict[str, Any]) -> str:
    fields = payload.get("fields", {}) or {}
    status = (fields.get("status") or {}).get("name", "")
    description = _adf_to_text(fields.get("description"))
    comments = fields.get("comment", {}).get("comments", []) or []
    comment_blocks: list[str] = []
    for comment in comments[:10]:
        author = (comment.get("author") or {}).get("displayName", "Unknown")
        body = _adf_to_text(comment.get("body"))
        if body.strip():
            comment_blocks.append(f"{author}: {body.strip()}")

    parts = [
        f"Issue key: {payload.get('key', '')}".strip(),
        f"Summary: {fields.get('summary', '')}".strip(),
        f"Status: {status}".strip() if status else "",
        "",
        "Description:",
        description.strip() or "No description available.",
    ]
    if comment_blocks:
        parts.extend(["", "Comments:", "\n\n".join(comment_blocks)])
    return "\n".join(part for part in parts if part is not None).strip()


async def fetch_jira_issue_source(
    *,
    base_url: str,
    cloud_id: str,
    email: str,
    api_token: str,
    issue_value: str,
) -> dict[str, Any]:
    issue_key = _extract_issue_key(issue_value)
    if not issue_key:
        raise ValueError("A Jira issue key or URL is required.")

    api_base = await _jira_api_base(base_url, cloud_id, api_token)
    issue_url = f"{api_base}/rest/api/3/issue/{issue_key}"
    auth = (email, api_token)

    async with httpx.AsyncClient(timeout=30.0, auth=auth) as client:
        response = await client.get(
            issue_url,
            headers={"Accept": "application/json"},
            params={"fields": "summary,status,description,comment"},
        )
        response.raise_for_status()
        payload = response.json()

    fields = payload.get("fields", {}) or {}
    summary = str(fields.get("summary", "")).strip()
    return {
        "issue_key": payload.get("key", issue_key),
        "issue_url": f"{base_url.rstrip('/')}/browse/{payload.get('key', issue_key)}",
        "title": f"Jira: {payload.get('key', issue_key)} - {summary}".strip(" -"),
        "summary": summary,
        "content": _build_issue_source_content(payload),
    }


async def publish_change_request_to_jira(
    *,
    base_url: str,
    cloud_id: str,
    email: str,
    api_token: str,
    customer_field_id: str,
    workspace: dict[str, Any],
    description_text: str,
) -> dict[str, Any]:
    project = workspace["project"]
    issue_key = _extract_issue_key(project.get("plan_id") or project.get("target_issue_id") or project.get("cr_id") or "")
    if not issue_key:
      raise ValueError("A Jira Product Discovery issue ID or URL is required for publish.")

    api_base = await _jira_api_base(base_url, cloud_id, api_token)
    issue_url = f"{api_base}/rest/api/3/issue/{issue_key}"
    auth = (email, api_token)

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
            storage_path = str(document.get("storage_path") or "").strip()
            stored_file = Path(storage_path) if storage_path else None
            file_name = str(document.get("file_name") or "").strip()
            mime_type = str(document.get("mime_type") or "").strip() or "application/octet-stream"

            if stored_file and stored_file.exists():
                filename = file_name or stored_file.name
                file_bytes = stored_file.read_bytes()
                content_type = mime_type
            else:
                filename = f"{str(document.get('title') or 'source-material').replace('/', '-').strip() or 'source-material'}.txt"
                file_bytes = (document.get("content", "") or "").encode("utf-8")
                content_type = "text/plain"

            files = {
                "file": (
                    filename,
                    file_bytes,
                    content_type,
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
        "issue_url": f"{base_url.rstrip('/')}/browse/{issue_key}",
        "attachments": uploaded_attachments,
    }


async def validate_jira_issue_access(
    *,
    base_url: str,
    cloud_id: str,
    email: str,
    api_token: str,
    issue_value: str,
) -> dict[str, Any]:
    issue_key = _extract_issue_key(issue_value)
    if not issue_key:
        raise ValueError("A PLAN value with a Jira Product Discovery issue ID or URL is required.")

    api_base = await _jira_api_base(base_url, cloud_id, api_token)
    issue_url = f"{api_base}/rest/api/3/issue/{issue_key}"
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
        "issue_url": f"{base_url.rstrip('/')}/browse/{payload.get('key', issue_key)}",
    }


def _description_with_acceptance_adf(description_text: str, acceptance_text: str) -> dict[str, Any]:
    blocks = _adf_paragraphs(description_text.strip())
    acceptance_lines = [line.strip() for line in acceptance_text.splitlines() if line.strip()]
    if acceptance_lines:
        blocks.append(
            {
                "type": "heading",
                "attrs": {"level": 2},
                "content": [{"type": "text", "text": "Acceptance Criteria"}],
            }
        )
        blocks.append(
            {
                "type": "bulletList",
                "content": [
                    {
                        "type": "listItem",
                        "content": [
                            {
                                "type": "paragraph",
                                "content": [{"type": "text", "text": (line[2:].strip() if line.startswith("- ") else line)[:2000]}],
                            }
                        ],
                    }
                    for line in acceptance_lines
                ],
            }
        )
    return {"type": "doc", "version": 1, "content": blocks}


async def create_issues_from_jira_hierarchy_csv(
    *,
    base_url: str,
    cloud_id: str,
    email: str,
    api_token: str,
    csv_text: str,
) -> dict[str, Any]:
    reader = csv.DictReader(StringIO(csv_text))
    rows = list(reader)
    if not rows:
        raise ValueError("The Jira hierarchy CSV artifact is empty.")

    required_columns = {"Project Key", "Issue Id", "Issue Type", "Summary", "Description", "Parent", "Acceptance Criteria"}
    missing_columns = required_columns - set(reader.fieldnames or [])
    if missing_columns:
        raise ValueError(f"The Jira hierarchy CSV is missing required columns: {', '.join(sorted(missing_columns))}.")

    api_base = await _jira_api_base(base_url, cloud_id, api_token)
    create_issue_url = f"{api_base}/rest/api/3/issue"
    auth = (email, api_token)
    created_key_by_placeholder: dict[str, str] = {}
    created_issues: list[dict[str, str]] = []

    async with httpx.AsyncClient(timeout=30.0, auth=auth) as client:
        for index, row in enumerate(rows, start=1):
            project_key = str(row.get("Project Key", "")).strip()
            placeholder_id = str(row.get("Issue Id", "")).strip()
            issue_type = str(row.get("Issue Type", "")).strip()
            summary = str(row.get("Summary", "")).strip()
            description = str(row.get("Description", "")).strip()
            parent_placeholder = str(row.get("Parent", "")).strip()
            acceptance = str(row.get("Acceptance Criteria", "")).strip()

            if not project_key:
                raise ValueError(f"Row {index} is missing Project Key.")
            if not placeholder_id:
                raise ValueError(f"Row {index} is missing Issue Id.")
            if not issue_type:
                raise ValueError(f"Row {index} is missing Issue Type.")
            if not summary:
                raise ValueError(f"Row {index} is missing Summary.")

            fields: dict[str, Any] = {
                "project": {"key": project_key},
                "issuetype": {"name": issue_type},
                "summary": summary,
                "description": _description_with_acceptance_adf(description, acceptance),
            }
            if parent_placeholder:
                parent_key = created_key_by_placeholder.get(parent_placeholder)
                if not parent_key:
                    raise ValueError(f"Row {index} references parent placeholder '{parent_placeholder}' before it has been created.")
                fields["parent"] = {"key": parent_key}

            response = await client.post(
                create_issue_url,
                headers={"Accept": "application/json", "Content-Type": "application/json"},
                json={"fields": fields},
            )
            response.raise_for_status()
            payload = response.json()
            created_key = str(payload.get("key", "")).strip()
            if not created_key:
                raise ValueError(f"Jira did not return an issue key for row {index}.")
            created_key_by_placeholder[placeholder_id] = created_key
            created_issues.append(
                {
                    "placeholder_id": placeholder_id,
                    "issue_key": created_key,
                    "issue_type": issue_type,
                    "summary": summary,
                    "issue_url": f"{base_url.rstrip('/')}/browse/{created_key}",
                }
            )

    return {
        "created_count": len(created_issues),
        "issues": created_issues,
    }


async def _resolve_field_option_id(
    *,
    base_url: str,
    cloud_id: str,
    email: str,
    api_token: str,
    field_id: str,
    option_value: str,
) -> str:
    api_base = await _jira_api_base(base_url, cloud_id, api_token)
    auth = (email, api_token)

    async with httpx.AsyncClient(timeout=30.0, auth=auth) as client:
        context_response = await client.get(
            f"{api_base}/rest/api/3/field/{field_id}/context",
            headers={"Accept": "application/json"},
        )
        context_response.raise_for_status()
        contexts = context_response.json().get("values", []) or []

        for context in contexts:
            context_id = str(context.get("id", "")).strip()
            if not context_id:
                continue
            options_response = await client.get(
                f"{api_base}/rest/api/3/field/{field_id}/context/{context_id}/option",
                headers={"Accept": "application/json"},
            )
            options_response.raise_for_status()
            options = options_response.json().get("values", []) or []
            for option in options:
                if str(option.get("value", "")).strip() == option_value:
                    option_id = str(option.get("id", "")).strip()
                    if option_id:
                        return option_id

    raise ValueError(f"Could not resolve Jira option '{option_value}' for field {field_id}.")


async def submit_feedback_request_to_jira(
    *,
    base_url: str,
    cloud_id: str,
    email: str,
    api_token: str,
    service_desk_id: str,
    request_type_id: str,
    actor_name: str,
    actor_email: str,
    summary: str,
    description_text: str,
    issue_type: str,
    app_version: str,
    location_name: str,
) -> dict[str, Any]:
    if not summary.strip():
        raise ValueError("Summary is required.")
    if not description_text.strip():
        raise ValueError("Description is required.")

    issue_type_option_id = await _resolve_field_option_id(
        base_url=base_url,
        cloud_id=cloud_id,
        email=email,
        api_token=api_token,
        field_id="customfield_20886",
        option_value=issue_type,
    )
    product_option_id = await _resolve_field_option_id(
        base_url=base_url,
        cloud_id=cloud_id,
        email=email,
        api_token=api_token,
        field_id="customfield_17718",
        option_value="Expert Agent",
    )
    environment_option_id = await _resolve_field_option_id(
        base_url=base_url,
        cloud_id=cloud_id,
        email=email,
        api_token=api_token,
        field_id="customfield_17906",
        option_value="Test",
    )
    api_base = await _jira_api_base(base_url, cloud_id, api_token)
    create_url = f"{api_base}/rest/servicedeskapi/request"
    auth = (email, api_token)

    payload: dict[str, Any] = {
        "serviceDeskId": service_desk_id,
        "requestTypeId": request_type_id,
        "requestFieldValues": {
            "summary": summary.strip(),
        },
    }
    if actor_email.strip():
        payload["raiseOnBehalfOf"] = actor_email.strip()

    async with httpx.AsyncClient(timeout=30.0, auth=auth) as client:
        response = await client.post(
            create_url,
            headers={"Accept": "application/json", "Content-Type": "application/json"},
            json=payload,
        )
        response.raise_for_status()
        created = response.json()

        issue_key = str(created.get("issueKey", "")).strip()
        if not issue_key:
            raise ValueError("Jira did not return an issue key for the submitted feedback request.")

        update_response = await client.put(
            f"{api_base}/rest/api/3/issue/{issue_key}",
            headers={"Accept": "application/json", "Content-Type": "application/json"},
            json={
                "fields": {
                    "description": {
                        "type": "doc",
                        "version": 1,
                        "content": _adf_paragraphs(description_text.strip()),
                    },
                    "customfield_20886": {"id": issue_type_option_id},
                    "customfield_17718": {"id": product_option_id},
                    "customfield_17906": {"id": environment_option_id},
                    "customfield_17101": {"id": "32713"},
                    "customfield_17907": app_version.strip() or "1.0",
                    "customfield_20744": actor_name.strip() or actor_email.strip() or "Unknown reporter",
                    "customfield_10204": location_name.strip() or "Web App",
                }
            },
        )
        update_response.raise_for_status()

    issue_key = str(created.get("issueKey", "")).strip()
    return {
        "created": True,
        "issue_key": issue_key,
        "issue_url": f"{base_url.rstrip('/')}/browse/{issue_key}" if issue_key else "",
        "request_id": str(created.get("requestId", "")).strip(),
        "portal_url": str(created.get("_links", {}).get("web", "")).strip(),
    }
