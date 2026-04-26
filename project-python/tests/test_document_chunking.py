from __future__ import annotations

from app.services.document_chunking import chunk_text


def test_chunk_text_keeps_short_document_as_single_chunk() -> None:
    chunks = chunk_text("short policy text", chunk_size=50, overlap=10)

    assert chunks == ["short policy text"]


def test_chunk_text_splits_long_document_with_overlap() -> None:
    text = "abcdefghijklmnopqrstuvwxyz"

    chunks = chunk_text(text, chunk_size=10, overlap=3)

    assert chunks == ["abcdefghij", "hijklmnopq", "opqrstuvwx", "vwxyz"]


def test_chunk_text_ignores_empty_whitespace_chunks() -> None:
    chunks = chunk_text("  first paragraph\n\n   second paragraph  ", chunk_size=20, overlap=5)

    assert chunks
    assert all(chunk.strip() == chunk for chunk in chunks)
    assert all(chunk for chunk in chunks)


def test_chunk_text_prefers_paragraph_boundaries_for_chinese_policy_text() -> None:
    text = (
        "第一条 员工出差应提前至少7天提交申请，并说明目的地与预算。\n\n"
        "第二条 staff 职级默认乘坐经济舱，特殊情况需额外审批。\n\n"
        "第三条 上海等一线城市酒店标准不超过每晚800元。"
    )

    chunks = chunk_text(text, chunk_size=60, overlap=10)

    assert len(chunks) >= 2
    assert any("第一条" in chunk for chunk in chunks)
    assert any("第三条" in chunk for chunk in chunks)
