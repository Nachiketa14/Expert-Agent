from __future__ import annotations

from pathlib import Path

import pytest

from app import confluence_publish, jira_publish


class FakeResponse:
    def __init__(self, payload, status_code: int = 200):
        self._payload = payload
        self.status_code = status_code
        self.text = str(payload)
        self.reason_phrase = "OK"

    def json(self):
        return self._payload

    def raise_for_status(self):
        if self.status_code >= 400:
            raise AssertionError(f"HTTP {self.status_code}: {self.text}")


class FakeAsyncClient:
    responses: list[FakeResponse] = []
    requests: list[tuple[str, str, dict]] = []

    def __init__(self, *args, **kwargs):
        self.args = args
        self.kwargs = kwargs

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False

    @classmethod
    def reset(cls, responses: list[FakeResponse]):
        cls.responses = list(responses)
        cls.requests = []

    async def get(self, url, **kwargs):
        self.requests.append(("GET", url, kwargs))
        return self.responses.pop(0)

    async def put(self, url, **kwargs):
        self.requests.append(("PUT", url, kwargs))
        return self.responses.pop(0)

    async def post(self, url, **kwargs):
        self.requests.append(("POST", url, kwargs))
        return self.responses.pop(0)


def test_markdown_to_storage_html_supports_basic_blocks():
    markdown = """# Title

## Scope statement
- One
- Two

| Name | Value |
| --- | --- |
| A | B |

Paragraph with **bold** and `code` and [link](https://example.com)
"""
    html = confluence_publish.markdown_to_storage_html(markdown)

    assert "<h2>Scope statement</h2>" in html
    assert "<ul>" in html
    assert "<table>" in html
    assert "<strong>bold</strong>" in html
    assert "<code>code</code>" in html
    assert '<a href="https://example.com">link</a>' in html


@pytest.mark.anyio
async def test_confluence_publish_helpers_and_page_update(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(confluence_publish.httpx, "AsyncClient", FakeAsyncClient)
    FakeAsyncClient.reset(
        [
            FakeResponse({"cloudId": "cloud-1"}),
            FakeResponse({"version": {"number": 2}, "title": "Existing", "spaceId": "SPACE", "status": "current"}),
            FakeResponse({"id": "123"}),
        ]
    )

    assert confluence_publish.extract_confluence_page_id("https://example/wiki/pages/123/Page") == "123"
    assert confluence_publish.extract_confluence_target("https://example/wiki/folder/456") == ("folder", "456")
    api_base = await confluence_publish._confluence_api_base("https://example.atlassian.net", "", "ATATT-token")
    assert api_base.endswith("/cloud-1")

    result = await confluence_publish.publish_artifact_to_confluence(
        base_url="https://example.atlassian.net",
        cloud_id="cloud-1",
        email="test@example.com",
        api_token="ATATT-token",
        artifact={"title": "PRD draft", "content": "## Scope statement\n- Keep it simple"},
        page_url="https://example.atlassian.net/wiki/pages/123/Page",
    )

    assert result["published"] is True
    assert result["page_id"] == "123"
    assert any(request[0] == "PUT" for request in FakeAsyncClient.requests)


@pytest.mark.anyio
async def test_confluence_create_artifact_page_for_page_and_folder(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(confluence_publish.httpx, "AsyncClient", FakeAsyncClient)

    FakeAsyncClient.reset(
        [
            FakeResponse({"spaceId": "SPACE"}),
            FakeResponse({"id": "777", "title": "Child Page", "_links": {"webui": "/spaces/PM/pages/777/Child"}}),
        ]
    )
    page_result = await confluence_publish.create_artifact_page_in_confluence(
        base_url="https://example.atlassian.net",
        cloud_id="cloud-1",
        email="test@example.com",
        api_token="plain-token",
        artifact={"content": "# Title"},
        destination_url="https://example.atlassian.net/wiki/pages/123/Parent",
        page_title="Child Page",
    )
    assert page_result["created"] is True
    assert page_result["target_type"] == "page"

    FakeAsyncClient.reset(
        [
            FakeResponse({"spaceId": "SPACE"}),
            FakeResponse({"id": "888", "title": "Folder Child", "_links": {"webui": "/spaces/PM/pages/888/FolderChild"}}),
            FakeResponse({"ok": True}),
        ]
    )
    folder_result = await confluence_publish.create_artifact_page_in_confluence(
        base_url="https://example.atlassian.net",
        cloud_id="cloud-1",
        email="test@example.com",
        api_token="plain-token",
        artifact={"content": "# Title"},
        destination_url="https://example.atlassian.net/wiki/folder/456",
        page_title="Folder Child",
    )
    assert folder_result["target_type"] == "folder"
    assert any("/move/append/456" in request[1] for request in FakeAsyncClient.requests if request[0] == "PUT")


def test_jira_adf_helpers_cover_text_and_lists():
    blocks = jira_publish._adf_paragraphs("# Title\n## Section\n- Alpha\nPlain paragraph")
    assert blocks[0]["type"] == "heading"
    assert any(block["type"] == "bulletList" for block in blocks)

    text = jira_publish._adf_to_text(
        {
            "type": "doc",
            "content": [
                {"type": "heading", "content": [{"type": "text", "text": "Header"}]},
                {
                    "type": "bulletList",
                    "content": [
                        {
                            "type": "listItem",
                            "content": [{"type": "paragraph", "content": [{"type": "text", "text": "Item"}]}],
                        }
                    ],
                },
            ],
        }
    )
    assert "Header" in text
    assert "- Item" in text


@pytest.mark.anyio
async def test_jira_fetch_publish_and_validate(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    monkeypatch.setattr(jira_publish.httpx, "AsyncClient", FakeAsyncClient)

    FakeAsyncClient.reset(
        [
            FakeResponse(
                {
                    "key": "ABC-123",
                    "fields": {
                        "summary": "Pilot story",
                        "status": {"name": "In Progress"},
                        "description": {"type": "doc", "content": [{"type": "paragraph", "content": [{"type": "text", "text": "Description"}]}]},
                        "comment": {"comments": [{"author": {"displayName": "Pat"}, "body": {"type": "doc", "content": [{"type": "paragraph", "content": [{"type": "text", "text": "Looks good"}]}]}}]},
                    },
                }
            )
        ]
    )
    source = await jira_publish.fetch_jira_issue_source(
        base_url="https://example.atlassian.net",
        cloud_id="cloud-1",
        email="test@example.com",
        api_token="plain-token",
        issue_value="https://example.atlassian.net/browse/ABC-123",
    )
    assert source["issue_key"] == "ABC-123"
    assert "Looks good" in source["content"]

    upload_file = tmp_path / "source.txt"
    upload_file.write_text("Attachment body", encoding="utf-8")
    workspace = {
        "project": {"name": "Pilot", "plan_id": "ABC-123", "target_issue_id": "", "cr_id": "", "organizations": ["BCLC"]},
        "documents": [
            {"title": "Uploaded", "storage_path": str(upload_file), "file_name": "source.txt", "mime_type": "text/plain"},
            {"title": "Generated", "content": "Generated content", "storage_path": "", "file_name": "", "mime_type": ""},
        ],
    }
    FakeAsyncClient.reset([FakeResponse({}), FakeResponse({}), FakeResponse({})])
    publish_result = await jira_publish.publish_change_request_to_jira(
        base_url="https://example.atlassian.net",
        cloud_id="cloud-1",
        email="test@example.com",
        api_token="plain-token",
        customer_field_id="customfield_10000",
        workspace=workspace,
        description_text="## Customer Value\n- Better workflow",
    )
    assert publish_result["published"] is True
    assert publish_result["attachments"] == ["source.txt", "Generated.txt"]

    FakeAsyncClient.reset([FakeResponse({"key": "ABC-123", "fields": {"summary": "Pilot story", "status": {"name": "Done"}}})])
    validation = await jira_publish.validate_jira_issue_access(
        base_url="https://example.atlassian.net",
        cloud_id="cloud-1",
        email="test@example.com",
        api_token="plain-token",
        issue_value="ABC-123",
    )
    assert validation["valid"] is True
    assert validation["status"] == "Done"
