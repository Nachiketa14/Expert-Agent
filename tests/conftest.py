from __future__ import annotations

from io import BytesIO
from pathlib import Path
import sys

import pytest
from fastapi.testclient import TestClient


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app import main
from app.session_store import SessionStore


@pytest.fixture()
def isolated_store(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> SessionStore:
    store = SessionStore(tmp_path / "test_sessions.db")
    monkeypatch.setattr(main, "session_store", store)
    return store


@pytest.fixture()
def client(isolated_store: SessionStore) -> TestClient:
    return TestClient(main.app)


@pytest.fixture()
def sample_docx_bytes() -> bytes:
    from docx import Document

    document = Document()
    document.add_paragraph("Hello from DOCX")
    buffer = BytesIO()
    document.save(buffer)
    return buffer.getvalue()
