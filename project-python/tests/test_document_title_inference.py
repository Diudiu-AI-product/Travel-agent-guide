from __future__ import annotations

from pathlib import Path

from app.services.document_parsing import infer_document_title


def test_infer_document_title_prefers_policy_line() -> None:
    text = "商至信集团\n公务出差管理制度\n编制部门 集团企管部"

    title = infer_document_title(Path("GG2020720135754154.pdf"), text)

    assert title == "公务出差管理制度"


def test_infer_document_title_falls_back_to_filename() -> None:
    title = infer_document_title(Path("policy.pdf"), "")

    assert title == "policy"
