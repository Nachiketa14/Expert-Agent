from __future__ import annotations

import html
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
        raise ValueError("Atlassian cloud ID could not be resolved from the Confluence base URL.")
    return cloud_id


async def _confluence_api_base(base_url: str, cloud_id: str, api_token: str) -> str:
    if not _uses_scoped_atlassian_token(api_token):
        return base_url.rstrip("/")
    resolved_cloud_id = cloud_id.strip() or await _resolve_cloud_id(base_url)
    return f"https://api.atlassian.com/ex/confluence/{resolved_cloud_id}"


def extract_confluence_page_id(page_url: str) -> str:
    value = page_url.strip()
    query_match = re.search(r"[?&]pageId=(\d+)", value)
    if query_match:
        return query_match.group(1)
    path_match = re.search(r"/pages/(\d+)", value)
    if path_match:
        return path_match.group(1)
    raise ValueError("A Confluence page URL with a page id is required.")


def extract_confluence_target(page_url: str) -> tuple[str, str]:
    value = page_url.strip()
    folder_match = re.search(r"/folder/(\d+)", value)
    if folder_match:
        return "folder", folder_match.group(1)
    page_match = re.search(r"[?&]pageId=(\d+)", value) or re.search(r"/pages/(\d+)", value)
    if page_match:
        return "page", page_match.group(1)
    raise ValueError("A Confluence page or folder URL with a valid id is required.")


def _render_inline_markdown(text: str) -> str:
    escaped = html.escape(text, quote=False)
    escaped = re.sub(r"`([^`]+)`", r"<code>\1</code>", escaped)
    escaped = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escaped)
    escaped = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", escaped)
    escaped = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", r'<a href="\2">\1</a>', escaped)
    return escaped


def _is_table_separator(line: str) -> bool:
    stripped = line.strip()
    if "|" not in stripped:
        return False
    cells = [cell.strip() for cell in stripped.strip("|").split("|")]
    return bool(cells) and all(re.fullmatch(r":?-{3,}:?", cell or "") for cell in cells)


def _table_cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def _normalize_markdown_lines(content: str) -> list[str]:
    normalized: list[str] = []
    for raw_line in content.splitlines():
        line = raw_line.rstrip()
        stripped = line.strip()

        if re.fullmatch(r"\d+\.\s+\*\*([^*]+)\*\*", stripped):
            heading = re.sub(r"^\d+\.\s+\*\*([^*]+)\*\*$", r"\1", stripped)
            normalized.append(f"### {heading}")
            continue

        if re.fullmatch(r"\d+\.\s+[^*].*", stripped) and normalized and normalized[-1].startswith("## "):
            heading = re.sub(r"^\d+\.\s+", "", stripped)
            normalized.append(f"### {heading}")
            continue

        if re.match(r"^\s*-\s+", line):
            compact = re.sub(r"^\s*-\s+", "- ", line)
            parts = re.split(r"\s{2,}-\s+", compact)
            if len(parts) > 1:
                normalized.extend(f"- {part.removeprefix('- ').strip()}" for part in parts if part.strip())
            else:
                normalized.append(compact)
            continue

        normalized.append(line)

    return normalized


def markdown_to_storage_html(content: str) -> str:
    lines = _normalize_markdown_lines(content)
    if lines and lines[0].startswith("# "):
        lines = lines[1:]
        while lines and not lines[0].strip():
            lines = lines[1:]
    blocks: list[str] = []
    paragraph: list[str] = []
    bullet_items: list[str] = []
    numbered_items: list[str] = []
    table_lines: list[str] = []

    def flush_paragraph() -> None:
        nonlocal paragraph
        if paragraph:
            blocks.append(f"<p>{_render_inline_markdown(' '.join(paragraph).strip())}</p>")
            paragraph = []

    def flush_bullets() -> None:
        nonlocal bullet_items
        if bullet_items:
            items = "".join(f"<li>{_render_inline_markdown(item)}</li>" for item in bullet_items)
            blocks.append(f"<ul>{items}</ul>")
            bullet_items = []

    def flush_numbered() -> None:
        nonlocal numbered_items
        if numbered_items:
            items = "".join(f"<li>{_render_inline_markdown(item)}</li>" for item in numbered_items)
            blocks.append(f"<ol>{items}</ol>")
            numbered_items = []

    def flush_table() -> None:
        nonlocal table_lines
        if not table_lines:
            return
        rows = [_table_cells(line) for line in table_lines if line.strip()]
        if len(rows) >= 2 and _is_table_separator(table_lines[1]):
            header = rows[0]
            body = rows[2:]
        else:
            header = rows[0]
            body = rows[1:]
        thead = "".join(f"<th><p>{_render_inline_markdown(cell)}</p></th>" for cell in header)
        tbody_rows = []
        for row in body:
            cells = "".join(f"<td><p>{_render_inline_markdown(cell)}</p></td>" for cell in row)
            tbody_rows.append(f"<tr>{cells}</tr>")
        table_html = f"<table><tbody><tr>{thead}</tr>{''.join(tbody_rows)}</tbody></table>"
        blocks.append(table_html)
        table_lines = []

    for raw_line in lines:
        line = raw_line.rstrip()
        if not line.strip():
            flush_paragraph()
            flush_bullets()
            flush_numbered()
            flush_table()
            continue
        if "|" in line and line.strip().startswith("|"):
            flush_paragraph()
            flush_bullets()
            flush_numbered()
            table_lines.append(line)
            continue
        flush_table()
        if line.startswith("# "):
            flush_paragraph()
            flush_bullets()
            flush_numbered()
            blocks.append(f"<h1>{_render_inline_markdown(line[2:].strip())}</h1>")
            continue
        if line.startswith("## "):
            flush_paragraph()
            flush_bullets()
            flush_numbered()
            blocks.append(f"<h2>{_render_inline_markdown(line[3:].strip())}</h2>")
            continue
        if line.startswith("### "):
            flush_paragraph()
            flush_bullets()
            flush_numbered()
            blocks.append(f"<h3>{_render_inline_markdown(line[4:].strip())}</h3>")
            continue
        if line.startswith("- "):
            flush_paragraph()
            flush_numbered()
            bullet_items.append(line[2:].strip())
            continue
        if re.match(r"^\d+\.\s+", line):
            flush_paragraph()
            flush_bullets()
            numbered_items.append(re.sub(r"^\d+\.\s+", "", line).strip())
            continue
        if re.fullmatch(r"-{3,}", line.strip()):
            flush_paragraph()
            flush_bullets()
            flush_numbered()
            blocks.append("<hr />")
            continue
        paragraph.append(line)

    flush_paragraph()
    flush_bullets()
    flush_numbered()
    flush_table()
    return "\n".join(blocks) or "<p>No content generated yet.</p>"


async def publish_artifact_to_confluence(
    *,
    base_url: str,
    cloud_id: str,
    email: str,
    api_token: str,
    artifact: dict[str, Any],
    page_url: str,
) -> dict[str, Any]:
    page_id = extract_confluence_page_id(page_url)
    auth = (email, api_token)
    normalized_base = base_url.rstrip("/")
    api_base = await _confluence_api_base(base_url, cloud_id, api_token)
    api_prefix = f"{api_base}/wiki" if api_base.startswith("https://api.atlassian.com/") else api_base
    get_url = f"{api_prefix}/api/v2/pages/{page_id}"
    put_url = f"{api_prefix}/api/v2/pages/{page_id}"

    async with httpx.AsyncClient(timeout=30.0, auth=auth) as client:
        current_response = await client.get(get_url)
        current_response.raise_for_status()
        current = current_response.json()
        next_version = int(current["version"]["number"]) + 1
        title = current.get("title") or artifact["title"]
        space_id = current.get("spaceId")
        status = current.get("status", "current")

        payload = {
            "id": page_id,
            "status": status,
            "title": title,
            "spaceId": space_id,
            "body": {
                "representation": "storage",
                "value": markdown_to_storage_html(artifact.get("content", "") or ""),
            },
            "version": {
                "number": next_version,
                "message": f"Published from Expert Agent artifact: {artifact['title']}",
            },
        }

        update_response = await client.put(
            put_url,
            headers={"Accept": "application/json", "Content-Type": "application/json"},
            json=payload,
        )
        update_response.raise_for_status()

    return {
        "published": True,
        "page_id": page_id,
        "page_url": page_url,
        "title": title,
    }


async def create_artifact_page_in_confluence(
    *,
    base_url: str,
    cloud_id: str,
    email: str,
    api_token: str,
    artifact: dict[str, Any],
    destination_url: str,
    page_title: str,
) -> dict[str, Any]:
    target_type, target_id = extract_confluence_target(destination_url)
    auth = (email, api_token)
    normalized_base = base_url.rstrip("/")
    api_base = await _confluence_api_base(base_url, cloud_id, api_token)
    api_prefix = f"{api_base}/wiki" if api_base.startswith("https://api.atlassian.com/") else api_base
    storage_value = markdown_to_storage_html(artifact.get("content", "") or "")

    async with httpx.AsyncClient(timeout=30.0, auth=auth) as client:
        if target_type == "page":
            target_response = await client.get(f"{api_prefix}/api/v2/pages/{target_id}")
            target_response.raise_for_status()
            target = target_response.json()
            create_payload = {
                "spaceId": target["spaceId"],
                "status": "current",
                "title": page_title,
                "parentId": target_id,
                "body": {
                    "representation": "storage",
                    "value": storage_value,
                },
            }
        else:
            folder_response = await client.get(f"{api_prefix}/api/v2/folders/{target_id}")
            folder_response.raise_for_status()
            folder = folder_response.json()
            create_payload = {
                "spaceId": folder["spaceId"],
                "status": "current",
                "title": page_title,
                "body": {
                    "representation": "storage",
                    "value": storage_value,
                },
            }

        create_response = await client.post(
            f"{api_prefix}/api/v2/pages",
            headers={"Accept": "application/json", "Content-Type": "application/json"},
            json=create_payload,
        )
        create_response.raise_for_status()
        created = create_response.json()

        if target_type == "folder":
            move_response = await client.put(
                f"{api_prefix}/rest/api/content/{created['id']}/move/append/{target_id}",
                headers={"Accept": "application/json"},
            )
            move_response.raise_for_status()

    webui = created.get("_links", {}).get("webui", "")
    page_url = webui if webui.startswith("http") else f"{normalized_base}/wiki{webui}" if webui else destination_url
    return {
        "created": True,
        "page_id": created["id"],
        "page_url": page_url,
        "title": created.get("title", page_title),
        "target_type": target_type,
        "target_id": target_id,
    }
