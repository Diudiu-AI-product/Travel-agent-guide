from __future__ import annotations

from pathlib import Path


def normalize_extracted_text(text: str) -> str:
    cleaned_lines: list[str] = []
    blank_run = 0
    for raw_line in text.replace("\r", "\n").split("\n"):
        line = " ".join(raw_line.strip().split())
        if not line:
            blank_run += 1
            if blank_run <= 1 and cleaned_lines:
                cleaned_lines.append("")
            continue
        blank_run = 0
        cleaned_lines.append(line)
    return "\n".join(cleaned_lines).strip()


def extract_text_from_pdf(path: str | Path) -> str:
    from pypdf import PdfReader

    reader = PdfReader(str(path))
    pages: list[str] = []
    for page in reader.pages:
        page_text = page.extract_text() or ""
        normalized = normalize_extracted_text(page_text)
        if normalized:
            pages.append(normalized)
    return "\n\n".join(pages).strip()


def extract_text_from_upload(filename: str, payload: bytes) -> str:
    suffix = Path(filename).suffix.lower()
    if suffix == ".pdf":
        from io import BytesIO

        from pypdf import PdfReader

        reader = PdfReader(BytesIO(payload))
        pages: list[str] = []
        for page in reader.pages:
            page_text = page.extract_text() or ""
            normalized = normalize_extracted_text(page_text)
            if normalized:
                pages.append(normalized)
        return "\n\n".join(pages).strip()
    if suffix in {".txt", ".md"}:
        return normalize_extracted_text(payload.decode("utf-8"))
    raise ValueError(f"unsupported file type: {suffix or 'unknown'}")


def extract_text_from_path(path: str | Path) -> str:
    resolved = Path(path)
    suffix = resolved.suffix.lower()
    if suffix == ".pdf":
        return extract_text_from_pdf(resolved)
    if suffix in {".txt", ".md"}:
        return normalize_extracted_text(resolved.read_text(encoding="utf-8"))
    raise ValueError(f"unsupported file type: {suffix or 'unknown'}")


def infer_document_title(path: str | Path, text: str) -> str:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if lines:
        for line in lines[:8]:
            if len(line) <= 40 and any(keyword in line for keyword in ["制度", "差旅", "出差", "管理"]):
                return line
        if len(lines) >= 2:
            combo = f"{lines[0]}{lines[1]}"
            if len(combo) <= 40:
                return combo
        if len(lines[0]) <= 40:
            return lines[0]
    return Path(path).stem
