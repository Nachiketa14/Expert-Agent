from __future__ import annotations

from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
import re
from xml.etree import ElementTree as ET

from docx import Document
from fastapi import HTTPException, UploadFile
from openai import OpenAI
from pypdf import PdfReader


TRANSCRIBE_MODEL = "gpt-4o-mini-transcribe"
AUDIO_EXTENSIONS = {".mp3", ".mp4", ".mpeg", ".mpga", ".m4a", ".wav", ".webm"}


def _excel_col_index(cell_ref: str) -> int:
    letters = "".join(char for char in cell_ref if char.isalpha()).upper()
    value = 0
    for char in letters:
        value = value * 26 + (ord(char) - 64)
    return max(value - 1, 0)


def _clean_sheet_value(value: str) -> str:
    text = re.sub(r"\s+", " ", value or "").strip()
    if len(text) > 120:
        return f"{text[:117].rstrip()}..."
    return text


def _summarize_xlsx(content: bytes) -> str:
    ns = {
        "main": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
        "rel": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
        "pkgrel": "http://schemas.openxmlformats.org/package/2006/relationships",
    }
    with ZipFile(BytesIO(content)) as archive:
        shared_strings: list[str] = []
        if "xl/sharedStrings.xml" in archive.namelist():
            shared_root = ET.fromstring(archive.read("xl/sharedStrings.xml"))
            for item in shared_root.findall("main:si", ns):
                text_parts = [node.text or "" for node in item.findall(".//main:t", ns)]
                shared_strings.append("".join(text_parts))

        sheet_targets: dict[str, str] = {}
        rel_root = ET.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
        for rel in rel_root.findall("pkgrel:Relationship", ns):
            rel_id = rel.attrib.get("Id", "")
            target = rel.attrib.get("Target", "")
            if rel_id and target:
                sheet_targets[rel_id] = target.lstrip("/")

        workbook_root = ET.fromstring(archive.read("xl/workbook.xml"))
        sheet_blocks: list[str] = []
        for sheet in workbook_root.findall("main:sheets/main:sheet", ns):
            name = sheet.attrib.get("name", "Sheet")
            rel_id = sheet.attrib.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id", "")
            target = sheet_targets.get(rel_id, "")
            if not target:
                continue
            worksheet_path = target if target.startswith("xl/") else f"xl/{target}"
            if worksheet_path not in archive.namelist():
                continue

            worksheet_root = ET.fromstring(archive.read(worksheet_path))
            rows: list[list[str]] = []
            for row in worksheet_root.findall(".//main:sheetData/main:row", ns):
                rendered: list[str] = []
                for cell in row.findall("main:c", ns):
                    cell_ref = cell.attrib.get("r", "")
                    col_index = _excel_col_index(cell_ref)
                    while len(rendered) <= col_index:
                        rendered.append("")
                    cell_type = cell.attrib.get("t", "")
                    value = ""
                    if cell_type == "inlineStr":
                        parts = [node.text or "" for node in cell.findall(".//main:t", ns)]
                        value = "".join(parts)
                    else:
                        value_node = cell.find("main:v", ns)
                        if value_node is not None and value_node.text:
                            value = value_node.text
                            if cell_type == "s":
                                try:
                                    value = shared_strings[int(value)]
                                except Exception:
                                    pass
                    rendered[col_index] = _clean_sheet_value(value)
                compact = [item for item in rendered if item]
                if compact:
                    rows.append(compact)

            if not rows:
                continue

            header = rows[0]
            sample_rows = rows[1:4] if len(rows) > 1 else []
            block_lines = [f"Sheet: {name}", f"Columns: {', '.join(header[:8])}"]
            for index, sample in enumerate(sample_rows, start=1):
                paired = []
                for position, value in enumerate(sample[: min(len(sample), len(header), 6)]):
                    label = header[position] if position < len(header) and header[position] else f"Column {position + 1}"
                    paired.append(f"{label}={value}")
                if paired:
                    block_lines.append(f"Sample row {index}: " + "; ".join(paired))
            if len(rows) > 1:
                block_lines.append(f"Data rows detected: {max(len(rows) - 1, 0)}")
            sheet_blocks.append("\n".join(block_lines))

        if sheet_blocks:
            return "\n\n".join(sheet_blocks)
    return ""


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
    if suffix == ".pptx":
        slide_text: list[str] = []
        with ZipFile(BytesIO(content)) as archive:
            slide_names = sorted(name for name in archive.namelist() if name.startswith("ppt/slides/slide") and name.endswith(".xml"))
            for slide_name in slide_names:
                raw = archive.read(slide_name).decode("utf-8", errors="ignore")
                texts = re.findall(r"<a:t>(.*?)</a:t>", raw)
                if texts:
                    slide_text.append("\n".join(texts))
        extracted = "\n\n".join(block for block in slide_text if block.strip())
        if extracted.strip():
            return extracted
    if suffix == ".xlsx":
        extracted = _summarize_xlsx(content)
        if extracted.strip():
            return extracted

    fallback = content.decode("utf-8", errors="ignore").strip()
    if fallback:
        return fallback
    return f"Binary file uploaded: {filename}\n\nThis file type could not be text-extracted automatically, but it was loaded as source material for reference."


def transcribe_audio_bytes(*, api_key: str, filename: str, content: bytes) -> str:
    audio_file = BytesIO(content)
    audio_file.name = filename
    client = OpenAI(api_key=api_key)
    transcript = client.audio.transcriptions.create(
        model=TRANSCRIBE_MODEL,
        file=audio_file,
    )
    return getattr(transcript, "text", "") or ""
