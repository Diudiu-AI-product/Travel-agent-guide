from __future__ import annotations

from types import SimpleNamespace

import pytest

from app.agent.orchestrator import TravelOrchestrator
from app.domain.schemas import ChatMessage, MessageRole


class FakeLLM:
    model = "test-model"

    def __init__(self) -> None:
        self.messages: list[dict] = []

    async def chat_completion(self, messages: list[dict], **_: object) -> object:
        self.messages = messages
        return SimpleNamespace(
            id="chatcmpl-test",
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(content="差旅标准来自知识库。", tool_calls=None)
                )
            ],
            usage=SimpleNamespace(prompt_tokens=1, completion_tokens=1, total_tokens=2),
        )


class FakeEmbedder:
    def __init__(self) -> None:
        self.queries: list[str] = []

    async def embed_text(self, text: str) -> list[float]:
        self.queries.append(text)
        return [0.1, 0.2, 0.3]


class FakeKnowledgeStore:
    connected = True

    def search(self, vector: list[float], top_k: int = 3) -> list[dict]:
        return [
            {
                "id": "doc-1",
                "title": "差旅标准",
                "doc_type": "policy",
                "score": 0.91,
                "content": "差旅标准是企业关于交通、住宿、餐饮等差旅消费的规则集合。",
            }
        ]


class TravelPolicyStore:
    connected = True

    def search(self, vector: list[float], top_k: int = 3) -> list[dict]:
        return [
            {
                "id": "doc-weak",
                "title": "公务出差管理制度",
                "doc_type": "policy",
                "score": 0.88,
                "content": "员工出差时应填写出差申请单，并按审批权限进行审批。",
            },
            {
                "id": "doc-strong",
                "title": "公务出差管理制度",
                "doc_type": "policy",
                "score": 0.83,
                "content": "住宿费标准：A类地区500元/天，B类地区300元/天；主管及以下A类地区200元/天。",
            },
        ]


class DeepTravelPolicyStore:
    connected = True

    def search(self, vector: list[float], top_k: int = 3) -> list[dict]:
        hits = [
            {
                "id": "doc-1",
                "title": "公务出差管理制度",
                "doc_type": "policy",
                "score": 0.90,
                "content": "员工出差时应填写出差申请单，并按审批权限进行审批。",
            },
            {
                "id": "doc-2",
                "title": "商旅业务知识",
                "doc_type": "other",
                "score": 0.89,
                "content": "企业差旅管理覆盖申请、审批、预订、执行和报销。",
            },
            {
                "id": "doc-3",
                "title": "公务出差管理制度",
                "doc_type": "policy",
                "score": 0.88,
                "content": "出差人员因特殊原因无法在预定期限返回销差而必须延长滞留。",
            },
            {
                "id": "doc-4",
                "title": "公务出差管理制度",
                "doc_type": "policy",
                "score": 0.87,
                "content": "出差时的招待费用需要提前审批。",
            },
            {
                "id": "doc-strong",
                "title": "公务出差管理制度",
                "doc_type": "policy",
                "score": 0.81,
                "content": "住宿费标准：A类地区500元/天，B类地区300元/天；主管及以下A类地区200元/天。",
            },
        ]
        return hits[:top_k]


class VeryDeepTravelPolicyStore:
    connected = True

    def search(self, vector: list[float], top_k: int = 3) -> list[dict]:
        hits = [
            {
                "id": f"doc-{index}",
                "title": "公务出差管理制度",
                "doc_type": "policy",
                "score": 0.95 - index * 0.01,
                "content": f"通用制度说明 {index}",
            }
            for index in range(1, 9)
        ]
        hits.append(
            {
                "id": "doc-strong",
                "title": "公务出差管理制度",
                "doc_type": "policy",
                "score": 0.81,
                "content": "住宿费标准：A类地区500元/天，B类地区300元/天；主管及以下A类地区200元/天。",
            }
        )
        return hits[:top_k]


@pytest.mark.asyncio
async def test_chat_injects_knowledge_context_and_returns_citations() -> None:
    llm = FakeLLM()
    embedder = FakeEmbedder()
    orch = TravelOrchestrator(
        llm=llm,  # type: ignore[arg-type]
        knowledge_store=FakeKnowledgeStore(),
        embedder=embedder,
    )

    result = await orch.run_completion(
        [ChatMessage(role=MessageRole.USER, content="什么是差旅标准？")]
    )

    system_context = "\n".join(m["content"] for m in llm.messages if m["role"] == "system")
    assert "企业知识库参考资料如下" in system_context
    assert "差旅标准是企业关于交通、住宿、餐饮等差旅消费的规则集合" in system_context
    assert result["citations"][0]["id"] == "doc-1"


@pytest.mark.asyncio
async def test_retrieval_expands_travel_keywords_for_lodging_questions() -> None:
    llm = FakeLLM()
    embedder = FakeEmbedder()
    orch = TravelOrchestrator(
        llm=llm,  # type: ignore[arg-type]
        knowledge_store=TravelPolicyStore(),
        embedder=embedder,
    )

    await orch.run_completion(
        [ChatMessage(role=MessageRole.USER, content="出差住宿标准是多少？")]
    )

    assert embedder.queries
    assert "住宿费" in embedder.queries[0]
    assert "酒店" in embedder.queries[0]


@pytest.mark.asyncio
async def test_retrieval_reranks_hits_that_directly_match_lodging_policy() -> None:
    llm = FakeLLM()
    orch = TravelOrchestrator(
        llm=llm,  # type: ignore[arg-type]
        knowledge_store=TravelPolicyStore(),
        embedder=FakeEmbedder(),
    )

    result = await orch.run_completion(
        [ChatMessage(role=MessageRole.USER, content="出差住宿标准是多少？")]
    )

    assert result["citations"][0]["id"] == "doc-strong"


@pytest.mark.asyncio
async def test_retrieval_fetches_deeper_candidates_before_reranking() -> None:
    llm = FakeLLM()
    orch = TravelOrchestrator(
        llm=llm,  # type: ignore[arg-type]
        knowledge_store=DeepTravelPolicyStore(),
        embedder=FakeEmbedder(),
    )

    result = await orch.run_completion(
        [ChatMessage(role=MessageRole.USER, content="出差住宿标准是多少？")]
    )

    assert result["citations"][0]["id"] == "doc-strong"


@pytest.mark.asyncio
async def test_retrieval_fetches_very_deep_candidates_before_reranking() -> None:
    llm = FakeLLM()
    orch = TravelOrchestrator(
        llm=llm,  # type: ignore[arg-type]
        knowledge_store=VeryDeepTravelPolicyStore(),
        embedder=FakeEmbedder(),
    )

    result = await orch.run_completion(
        [ChatMessage(role=MessageRole.USER, content="出差住宿标准是多少？")]
    )

    assert result["citations"][0]["id"] == "doc-strong"
