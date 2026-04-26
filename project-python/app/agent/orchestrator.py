from __future__ import annotations

import json
import time
import uuid
from collections.abc import AsyncIterator
from datetime import date
from decimal import Decimal
from typing import Any, Dict, List, Optional, Protocol

from app.config import settings
from app.core.logging import get_logger
from app.domain.schemas import ChatMessage, MessageRole, StreamChunk, StreamChunkType
from app.domain.travel.itinerary import build_draft_itinerary, summarize_itinerary_text
from app.domain.travel.models import EmployeeGrade, TripPurpose, TravelRequest, TravelClass
from app.domain.travel.policy import apply_policy_to_itinerary, default_corporate_policy
from app.services.booking_assistant import (
    reserve_ticket_draft,
    search_ticket_options,
    summarize_booking_options,
)
from app.services.embeddings import EmbeddingService
from app.services.llm import LLMService
from pydantic import BaseModel, ValidationError

SYSTEM_PROMPT = """你是企业差旅助手「商旅-agent-guide」，帮助员工规划行程、解释差标与审批要求。
回答简洁专业，涉及金额与政策时标注「以公司制度为准」。必要时调用工具生成行程或校验差标。"""

logger = get_logger(__name__)

RETRIEVAL_HINTS: dict[str, list[str]] = {
    "住宿": ["住宿费", "酒店", "协议酒店", "A类地区", "B类地区"],
    "酒店": ["住宿费", "协议酒店", "A类地区", "B类地区"],
    "飞机": ["交通工具", "经济舱", "火车", "长距离", "5小时"],
    "补贴": ["补助", "元/天", "出差费用标准"],
    "报销": ["费用报销", "7个工作日", "费用报销单", "原始发票"],
    "出租车": ["出租车费", "公交车", "地铁", "机场大巴"],
}


class KnowledgeStore(Protocol):
    connected: bool

    def search(self, vector: list[float], top_k: int = 5) -> list[dict[str, Any]]: ...


class Embedder(Protocol):
    async def embed_text(self, text: str) -> list[float]: ...


class PlanTravelItineraryArgs(BaseModel):
    employee_id: str
    grade: EmployeeGrade
    origin_city: str
    destination_city: str
    departure_date: date
    return_date: date | None = None
    purpose: TripPurpose
    preferred_class: TravelClass | None = None


class CheckTravelPolicyArgs(BaseModel):
    employee_id: str
    grade: EmployeeGrade
    origin_city: str
    destination_city: str
    departure_date: date
    return_date: date | None = None
    estimated_total_cny: Decimal
    preferred_class: TravelClass | None = None


class SearchTicketOptionsArgs(BaseModel):
    employee_id: str
    grade: EmployeeGrade
    origin_city: str
    destination_city: str
    departure_date: date
    preferred_class: TravelClass | None = None


class ReserveTicketDraftArgs(BaseModel):
    employee_id: str
    option_id: str
    traveler_name: str
    estimated_total_cny: Decimal


def _travel_tools() -> List[Dict[str, Any]]:
    return [
        {
            "type": "function",
            "function": {
                "name": "plan_travel_itinerary",
                "description": "根据结构化差旅需求生成草稿行程与费用预估。",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "employee_id": {"type": "string"},
                        "grade": {
                            "type": "string",
                            "enum": [g.value for g in EmployeeGrade],
                        },
                        "origin_city": {"type": "string"},
                        "destination_city": {"type": "string"},
                        "departure_date": {"type": "string", "description": "YYYY-MM-DD"},
                        "return_date": {"type": "string", "description": "YYYY-MM-DD，可选"},
                        "purpose": {
                            "type": "string",
                            "enum": [p.value for p in TripPurpose],
                        },
                        "preferred_class": {
                            "type": "string",
                            "enum": [c.value for c in TravelClass],
                        },
                    },
                    "required": [
                        "employee_id",
                        "grade",
                        "origin_city",
                        "destination_city",
                        "departure_date",
                        "purpose",
                    ],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "check_travel_policy",
                "description": "对已有行程草稿执行差标校验（舱位、预算、提前预订等）。",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "employee_id": {"type": "string"},
                        "grade": {
                            "type": "string",
                            "enum": [g.value for g in EmployeeGrade],
                        },
                        "origin_city": {"type": "string"},
                        "destination_city": {"type": "string"},
                        "departure_date": {"type": "string"},
                        "return_date": {"type": "string"},
                        "estimated_total_cny": {"type": "number"},
                        "preferred_class": {
                            "type": "string",
                            "enum": [c.value for c in TravelClass],
                        },
                    },
                    "required": [
                        "employee_id",
                        "grade",
                        "origin_city",
                        "destination_city",
                        "departure_date",
                        "estimated_total_cny",
                    ],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "search_ticket_options",
                "description": "Find travel booking candidates that fit the requested route and travel policy.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "employee_id": {"type": "string"},
                        "grade": {
                            "type": "string",
                            "enum": [g.value for g in EmployeeGrade],
                        },
                        "origin_city": {"type": "string"},
                        "destination_city": {"type": "string"},
                        "departure_date": {"type": "string", "description": "YYYY-MM-DD"},
                        "preferred_class": {
                            "type": "string",
                            "enum": [c.value for c in TravelClass],
                        },
                    },
                    "required": [
                        "employee_id",
                        "grade",
                        "origin_city",
                        "destination_city",
                        "departure_date",
                    ],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "reserve_ticket_draft",
                "description": "Create a held booking draft from a selected booking option.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "employee_id": {"type": "string"},
                        "option_id": {"type": "string"},
                        "traveler_name": {"type": "string"},
                        "estimated_total_cny": {"type": "number"},
                    },
                    "required": [
                        "employee_id",
                        "option_id",
                        "traveler_name",
                        "estimated_total_cny",
                    ],
                },
            },
        },
    ]


def _to_openai_messages(messages: List[ChatMessage]) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    for m in messages:
        d: dict[str, Any] = {"role": m.role.value, "content": m.content}
        if m.name:
            d["name"] = m.name
        if m.tool_call_id:
            d["tool_call_id"] = m.tool_call_id
        out.append(d)
    return out


def _parse_date(s: str) -> date:
    y, mo, d = (int(x) for x in s.split("-", 2))
    return date(y, mo, d)


def _format_validation_error(exc: ValidationError) -> str:
    details = []
    for err in exc.errors():
        loc = ".".join(str(part) for part in err.get("loc", ())) or "arguments"
        details.append(f"{loc}: {err.get('msg', 'invalid value')}")
    return "tool arguments validation failed: " + "; ".join(details)


def _expand_retrieval_query(query: str) -> str:
    expanded_terms: list[str] = []
    for keyword, hints in RETRIEVAL_HINTS.items():
        if keyword in query:
            expanded_terms.extend(hints)
    if not expanded_terms:
        return query

    deduped: list[str] = []
    seen = {query}
    for term in expanded_terms:
        if term not in seen:
            deduped.append(term)
            seen.add(term)
    return f"{query} {' '.join(deduped)}".strip()


def _rerank_citations(query: str, hits: list[dict[str, Any]]) -> list[dict[str, Any]]:
    query_terms = [term for term in RETRIEVAL_HINTS if term in query]
    reranked: list[tuple[float, dict[str, Any]]] = []

    for hit in hits:
        score = float(hit.get("score") or 0.0)
        title = str(hit.get("title") or "")
        content = str(hit.get("content") or "")
        bonus = 0.0

        for term in query_terms:
            if term in title:
                bonus += 0.08
            if term in content:
                bonus += 0.12
            for hint in RETRIEVAL_HINTS.get(term, []):
                if hint in content:
                    bonus += 0.04
                if hint in title:
                    bonus += 0.03

        reranked.append((score + bonus, hit))

    reranked.sort(key=lambda item: item[0], reverse=True)
    return [item[1] for item in reranked]


class TravelOrchestrator:
    def __init__(
        self,
        llm: Optional[LLMService] = None,
        *,
        knowledge_store: KnowledgeStore | None = None,
        embedder: Embedder | None = None,
    ) -> None:
        self._llm = llm or LLMService()
        self._policy = default_corporate_policy()
        self._knowledge_store = knowledge_store
        self._embedder = embedder or EmbeddingService()

    async def _maybe_summarize_thread(self, messages: list[ChatMessage]) -> list[ChatMessage]:
        if len(messages) <= settings.memory_summary_threshold:
            return messages
        head = messages[: -settings.memory_window_size]
        tail = messages[-settings.memory_window_size :]
        summary_req = [
            {
                "role": "system",
                "content": "将下列对话压缩为不超过200字的中文摘要，保留城市、日期、政策与金额。",
            },
            {"role": "user", "content": "\n".join(f"{m.role.value}: {m.content}" for m in head)},
        ]
        summary = await self._llm.chat_completion(summary_req, temperature=0.0)
        text = summary.choices[0].message.content or ""
        merged: List[ChatMessage] = [
            ChatMessage(role=MessageRole.SYSTEM, content=f"[历史摘要] {text}")
        ]
        merged.extend(tail)
        return merged

    def _trim_window(self, messages: list[ChatMessage]) -> list[ChatMessage]:
        if len(messages) <= settings.memory_window_size:
            return messages
        return messages[-settings.memory_window_size :]

    def _last_user_message(self, messages: list[ChatMessage]) -> str:
        for msg in reversed(messages):
            if msg.role is MessageRole.USER:
                return msg.content
        return messages[-1].content if messages else ""

    async def _retrieve_citations(self, query: str) -> list[dict[str, Any]]:
        if not query or self._knowledge_store is None or not self._knowledge_store.connected:
            return []
        try:
            retrieval_query = _expand_retrieval_query(query)
            vector = await self._embedder.embed_text(retrieval_query)
            candidate_top_k = max(settings.rag_top_k * 4, 8)
            hits = self._knowledge_store.search(vector, top_k=candidate_top_k)
        except Exception as exc:  # noqa: BLE001
            logger.warning("rag.retrieve_failed", error=str(exc))
            return []
        filtered = [
            hit
            for hit in hits
            if hit.get("content") and float(hit.get("score") or 0.0) >= settings.rag_min_score
        ]
        return _rerank_citations(query, filtered)[: settings.rag_top_k]

    def _knowledge_context_message(self, citations: list[dict[str, Any]]) -> dict[str, str] | None:
        if not citations:
            return None
        blocks: list[str] = []
        for idx, item in enumerate(citations, start=1):
            title = item.get("title") or f"文档 {idx}"
            doc_type = item.get("doc_type") or "unknown"
            score = float(item.get("score") or 0.0)
            content = str(item.get("content") or "")[:1000]
            blocks.append(f"[{idx}] {title} ({doc_type}, score={score:.3f})\n{content}")
        return {
            "role": "system",
            "content": (
                "企业知识库参考资料如下。回答时优先依据这些资料；"
                "若资料不足，请说明需要进一步确认，不要编造制度。\n\n"
                + "\n\n".join(blocks)
            ),
        }

    async def _execute_tool(self, name: str, arguments: str) -> str:
        try:
            args: dict[str, Any] = json.loads(arguments) if arguments else {}
        except json.JSONDecodeError as exc:
            return f"tool arguments invalid JSON: {exc.msg}"

        if name == "plan_travel_itinerary":
            try:
                parsed = PlanTravelItineraryArgs.model_validate(args)
            except ValidationError as exc:
                return _format_validation_error(exc)
            req = TravelRequest(
                request_id=str(uuid.uuid4()),
                employee_id=parsed.employee_id,
                grade=parsed.grade,
                origin_city=parsed.origin_city,
                destination_city=parsed.destination_city,
                departure_date=parsed.departure_date,
                return_date=parsed.return_date,
                purpose=parsed.purpose,
                preferred_class=parsed.preferred_class,
            )
            it = build_draft_itinerary(req)
            pc = req.preferred_class
            it = apply_policy_to_itinerary(self._policy, req, it, preferred_class=pc)
            return summarize_itinerary_text(it)

        if name == "check_travel_policy":
            try:
                parsed = CheckTravelPolicyArgs.model_validate(args)
            except ValidationError as exc:
                return _format_validation_error(exc)
            req = TravelRequest(
                request_id=str(uuid.uuid4()),
                employee_id=parsed.employee_id,
                grade=parsed.grade,
                origin_city=parsed.origin_city,
                destination_city=parsed.destination_city,
                departure_date=parsed.departure_date,
                return_date=parsed.return_date,
                purpose=TripPurpose.CLIENT,
            )
            dummy = build_draft_itinerary(req)
            dummy = dummy.model_copy(update={"total_estimated_cny": parsed.estimated_total_cny})
            pc = parsed.preferred_class
            checked = apply_policy_to_itinerary(self._policy, req, dummy, preferred_class=pc)
            return "差标校验结果：\n" + "\n".join(f"- {w}" for w in checked.policy_warnings)

        if name == "search_ticket_options":
            try:
                parsed = SearchTicketOptionsArgs.model_validate(args)
            except ValidationError as exc:
                return _format_validation_error(exc)
            options = search_ticket_options(
                employee_id=parsed.employee_id,
                grade=parsed.grade,
                origin_city=parsed.origin_city,
                destination_city=parsed.destination_city,
                departure_date=parsed.departure_date,
                preferred_class=parsed.preferred_class,
            )
            return summarize_booking_options(options, employee_id=parsed.employee_id)

        if name == "reserve_ticket_draft":
            try:
                parsed = ReserveTicketDraftArgs.model_validate(args)
            except ValidationError as exc:
                return _format_validation_error(exc)
            return reserve_ticket_draft(
                employee_id=parsed.employee_id,
                option_id=parsed.option_id,
                traveler_name=parsed.traveler_name,
                estimated_total_cny=parsed.estimated_total_cny,
            )

        return json.dumps({"error": f"unknown tool {name}"}, ensure_ascii=False)

    async def run_completion(self, messages: list[ChatMessage]) -> dict[str, Any]:
        msgs = await self._maybe_summarize_thread(messages)
        msgs = self._trim_window(msgs)
        openai_msgs: List[Dict[str, Any]] = [{"role": "system", "content": SYSTEM_PROMPT}]
        citations = await self._retrieve_citations(self._last_user_message(msgs))
        knowledge_context = self._knowledge_context_message(citations)
        if knowledge_context is not None:
            openai_msgs.append(knowledge_context)
        openai_msgs.extend(_to_openai_messages(msgs))

        tools = _travel_tools()
        for _ in range(settings.max_react_iterations):
            resp = await self._llm.chat_completion(openai_msgs, tools=tools, tool_choice="auto")
            choice = resp.choices[0]
            msg = choice.message

            if msg.tool_calls:
                assistant_msg: Dict[str, Any] = {
                    "role": "assistant",
                    "content": msg.content,
                    "tool_calls": [
                        {
                            "id": tc.id,
                            "type": "function",
                            "function": {
                                "name": tc.function.name,
                                "arguments": tc.function.arguments or "{}",
                            },
                        }
                        for tc in msg.tool_calls
                    ],
                }
                openai_msgs.append(assistant_msg)
                for tc in msg.tool_calls:
                    out = await self._execute_tool(tc.function.name, tc.function.arguments)
                    openai_msgs.append(
                        {
                            "role": "tool",
                            "tool_call_id": tc.id,
                            "content": out,
                        }
                    )
                continue

            content = msg.content or ""
            return {
                "id": getattr(resp, "id", str(uuid.uuid4())),
                "created": int(time.time()),
                "model": self._llm.model,
                "choices": [{"index": 0, "message": {"role": "assistant", "content": content}}],
                "usage": {
                    "prompt_tokens": resp.usage.prompt_tokens if resp.usage else 0,
                    "completion_tokens": resp.usage.completion_tokens if resp.usage else 0,
                    "total_tokens": resp.usage.total_tokens if resp.usage else 0,
                },
                "citations": citations,
            }

        return {
            "id": str(uuid.uuid4()),
            "created": int(time.time()),
            "model": self._llm.model,
            "choices": [
                {
                    "index": 0,
                    "message": {
                        "role": "assistant",
                        "content": "已达到最大推理轮次，请简化问题后重试。",
                    },
                }
            ],
            "usage": None,
            "citations": citations,
        }

    async def stream_completion(
        self, messages: list[ChatMessage]
    ) -> AsyncIterator[StreamChunk]:
        result = await self.run_completion(messages)
        text = result["choices"][0]["message"]["content"]
        for i, ch in enumerate(text):
            yield StreamChunk(type=StreamChunkType.CONTENT, index=i, delta=ch)
        yield StreamChunk(
            type=StreamChunkType.DONE,
            index=len(text),
            finish_reason="stop",
            citations=result.get("citations", []),
        )
