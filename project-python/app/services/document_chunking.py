from __future__ import annotations

import re


def _normalize_whitespace(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _split_paragraphs(text: str) -> list[str]:
    normalized = _normalize_whitespace(text)
    if not normalized:
        return []

    paragraphs: list[str] = []
    for block in re.split(r"\n\s*\n", normalized):
        compact = re.sub(r"[ \t]+", " ", block).strip()
        if compact:
            paragraphs.append(compact)
    return paragraphs


def _split_long_paragraph(paragraph: str, chunk_size: int) -> list[str]:
    if len(paragraph) <= chunk_size:
        return [paragraph]

    sentences = re.split(r"(?<=[。！？；.!?;])", paragraph)
    pieces: list[str] = []
    buffer = ""

    for sentence in sentences:
        sentence = sentence.strip()
        if not sentence:
            continue
        if not buffer:
            buffer = sentence
            continue
        if len(buffer) + len(sentence) <= chunk_size:
            buffer = f"{buffer}{sentence}"
            continue
        pieces.append(buffer)
        buffer = sentence

    if buffer:
        pieces.append(buffer)

    final_pieces: list[str] = []
    for piece in pieces:
        if len(piece) <= chunk_size:
            final_pieces.append(piece)
            continue
        start = 0
        while start < len(piece):
            final_pieces.append(piece[start : start + chunk_size].strip())
            start += chunk_size
    return [piece for piece in final_pieces if piece]


def _tail_overlap(text: str, overlap: int) -> str:
    if overlap <= 0 or len(text) <= overlap:
        return text.strip()
    return text[-overlap:].strip()


def chunk_text(text: str, *, chunk_size: int = 1200, overlap: int = 150) -> list[str]:
    """Split text into paragraph-aware overlapping chunks for vector retrieval."""
    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than 0")
    if overlap < 0:
        raise ValueError("overlap must be greater than or equal to 0")
    if overlap >= chunk_size:
        raise ValueError("overlap must be smaller than chunk_size")

    paragraphs = _split_paragraphs(text)
    if not paragraphs:
        return []
    if len(paragraphs) == 1:
        normalized = paragraphs[0]
        chunks: list[str] = []
        start = 0
        step = chunk_size - overlap
        while start < len(normalized):
            chunk = normalized[start : start + chunk_size].strip()
            if chunk:
                chunks.append(chunk)
            start += step
        return chunks

    normalized_paragraphs: list[str] = []
    for paragraph in paragraphs:
        normalized_paragraphs.extend(_split_long_paragraph(paragraph, chunk_size))

    chunks: list[str] = []
    current = ""

    for paragraph in normalized_paragraphs:
        candidate = paragraph if not current else f"{current}\n\n{paragraph}"
        if len(candidate) <= chunk_size:
            current = candidate
            continue

        if current:
            chunks.append(current.strip())
            prefix = _tail_overlap(current, overlap)
            current = f"{prefix}\n\n{paragraph}".strip() if prefix else paragraph
        else:
            chunks.append(paragraph[:chunk_size].strip())
            current = paragraph[chunk_size - overlap :].strip()

    if current:
        chunks.append(current.strip())

    deduped: list[str] = []
    for chunk in chunks:
        if chunk and (not deduped or deduped[-1] != chunk):
            deduped.append(chunk)
    return deduped
