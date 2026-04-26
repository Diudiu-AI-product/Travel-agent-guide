from __future__ import annotations

import pytest

from app.services import document_parsing


def test_normalize_extracted_text_collapses_noise() -> None:
    text = "第一行  \n\n\n 第二行 \r\n   \r\n第三行"

    assert document_parsing.normalize_extracted_text(text) == "第一行\n\n第二行\n\n第三行"


def test_extract_text_from_upload_supports_text_files() -> None:
    payload = "差旅标准\n\n酒店上限 800".encode("utf-8")

    result = document_parsing.extract_text_from_upload("policy.txt", payload)

    assert "差旅标准" in result
    assert "酒店上限 800" in result


def test_extract_text_from_upload_rejects_unknown_types() -> None:
    with pytest.raises(ValueError):
        document_parsing.extract_text_from_upload("policy.docx", b"dummy")
