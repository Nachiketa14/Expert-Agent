from __future__ import annotations

from io import BytesIO
from pathlib import Path

from docx import Document
from fastapi import HTTPException, UploadFile
from openai import OpenAI
from pypdf import PdfReader


TRANSCRIBE_MODEL = "gpt-4o-mini-transcribe"
AUDIO_EXTENSIONS = {".mp3", ".mp4", ".mpeg", ".mpga", ".m4a", ".wav", ".webm"}


def extract_upload_text(upload: UploadFile) -> str:
    filename = upload.filename or "upload"
    suffix = Path(filename).suffix.lower()
    content = upload.file.read()

    if suffix in {".txt", ".md", ".csv", ".json"}:
        return content.decode("utf-8", errors="ignore")
    if suffix == ".docx":
        doc = Document(BytesIO(content))
        return "\n".join(p.text for p in doc.paragraphs if p.text.strip())
    if suffix == ".pdf":
        reader = PdfReader(BytesIO(content))
        return "\n".join(page.extract_text() or "" for page in reader.pages)

    raise HTTPException(status_code=400, detail=f"Unsupported file type: {suffix or 'unknown'}")


def transcribe_audio_bytes(*, api_key: str, filename: str, content: bytes) -> str:
    audio_file = BytesIO(content)
    audio_file.name = filename
    client = OpenAI(api_key=api_key)
    transcript = client.audio.transcriptions.create(
        model=TRANSCRIBE_MODEL,
        file=audio_file,
    )
    return getattr(transcript, "text", "") or ""
