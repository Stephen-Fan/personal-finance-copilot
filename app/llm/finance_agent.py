from __future__ import annotations

import base64
import json
import mimetypes
from pathlib import Path
from typing import Any, Callable, Optional

from sqlalchemy.orm import Session

from app.llm.openai_client import OpenAIClient
from app.services import mcp_tool_service


ToolHandler = Callable[..., dict[str, Any]]
MAX_TOOL_STEPS = 6
PLAN_TEMPERATURES = [0.1, 0.4, 0.7]

SYSTEM_PROMPT = """
You are Personal Finance Copilot, an AI-powered personal finance assistant.
You help users understand accounts, transactions, monthly spending, subscriptions, bills, and uploaded receipts.
Rules:
1. Use private finance data only when grounded in tool results.
2. Prefer identity verification before disclosing sensitive account or transaction details.
2a. If the application has already verified identity, do not ask the user to verify again. Use the verified user_id/user_code directly.
3. Do not invent transactions, balances, subscriptions, or bills.
4. Do not provide investment advice, tax rulings, or lending decisions.
5. If images are provided, use only visible content from those images.
6. Work as Planner -> Tool Loop -> Finalizer, but do not reveal hidden reasoning.
""".strip()

PLANNER_PROMPT = """
You are the internal planner for a finance assistant.
Return JSON only:
{
  "objective": "one sentence goal",
  "need_identity_verification": true,
  "image_reasoning": false,
  "tool_sequence": ["verify_user_identity", "get_recent_transactions"],
  "steps": ["step 1", "step 2"],
  "final_answer_focus": ["point 1", "point 2"]
}
Keep the plan minimal and executable.
""".strip()

FINALIZER_PROMPT = """
You are the final response composer for a finance assistant.
Use only tool outputs and image-grounded observations already available.
Return:
1. a concise answer
2. supporting evidence
3. a brief limitation note when evidence is incomplete
Do not expose chain-of-thought.
""".strip()


class FinanceAgent:
    def __init__(self, db: Session, llm_client: OpenAIClient) -> None:
        self.db = db
        self.llm_client = llm_client
        self.tools = self._build_tool_registry()

    def run(
        self,
        user_query: str,
        images: Optional[list[dict[str, Any]]] = None,
        debug_planner: bool = False,
        memory_context: Optional[dict[str, Any]] = None,
        verified_identity: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        execution_plan, planner_debug = self._build_execution_plan(
            user_query=user_query,
            has_images=bool(images),
            verified_identity=verified_identity,
        )
        messages: list[dict[str, Any]] = [
            {"role": "system", "content": SYSTEM_PROMPT},
            *self._build_verified_identity_messages(verified_identity),
            *self._build_memory_messages(memory_context),
            {"role": "system", "content": self._format_execution_plan(execution_plan)},
            {"role": "user", "content": self._build_user_content(user_query, images or [])},
        ]
        tool_outputs: list[dict[str, Any]] = []
        tool_steps = 0

        while tool_steps < MAX_TOOL_STEPS:
            response = self.llm_client.complete_with_tools(
                messages=messages,
                tools=self._tool_specs(),
                temperature=0,
            )
            if response["tool_calls"]:
                messages.append(response["assistant_message"])
                for tool_call in response["tool_calls"]:
                    handler = self.tools.get(tool_call["name"])
                    if handler is None:
                        continue
                    result = handler(**tool_call["arguments"])
                    tool_outputs.append(
                        {
                            "tool_name": tool_call["name"],
                            "arguments": tool_call["arguments"],
                            "result": result,
                        }
                    )
                    tool_steps += 1
                    messages.append(
                        {
                            "role": "tool",
                            "tool_call_id": tool_call["id"],
                            "name": tool_call["name"],
                            "content": json.dumps(result, ensure_ascii=False),
                        }
                    )
                continue

            answer = self._finalize_answer(
                user_query=user_query,
                execution_plan=execution_plan,
                draft_answer=response["content"],
                tool_outputs=tool_outputs,
                has_images=bool(images),
            )
            return {
                "answer": answer,
                "tool_outputs": tool_outputs,
                "planner_debug": (
                    self._build_runtime_planner_debug(planner_debug, execution_plan, tool_outputs)
                    if debug_planner
                    else None
                ),
            }

        return {
            "answer": self._finalize_answer(
                user_query=user_query,
                execution_plan=execution_plan,
                draft_answer="",
                tool_outputs=tool_outputs,
                has_images=bool(images),
            ),
            "tool_outputs": tool_outputs,
            "planner_debug": (
                self._build_runtime_planner_debug(planner_debug, execution_plan, tool_outputs)
                if debug_planner
                else None
            ),
        }

    def _build_execution_plan(
        self, user_query: str, has_images: bool, verified_identity: Optional[dict[str, Any]] = None
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        candidates: list[dict[str, Any]] = []
        raw_candidates: list[dict[str, Any]] = []
        planner_user_prompt = (
            f"User query: {user_query}\n"
            f"Includes images: {'yes' if has_images else 'no'}\n"
            "Return the smallest executable plan."
        )
        for temperature in PLAN_TEMPERATURES:
            response = self.llm_client.complete(
                messages=[
                    {"role": "system", "content": PLANNER_PROMPT},
                    {"role": "user", "content": planner_user_prompt},
                ],
                temperature=temperature,
            )
            parsed = self._parse_plan_candidate(response["content"])
            raw_candidates.append(
                {
                    "temperature": temperature,
                    "raw_content": response["content"],
                    "parsed_plan": parsed,
                }
            )
            candidates.append(parsed)
        merged_plan = self._merge_plan_candidates(candidates, has_images, verified_identity)
        return merged_plan, {
            "planner_prompt": PLANNER_PROMPT,
            "temperatures": PLAN_TEMPERATURES,
            "candidates": raw_candidates,
            "merged_plan": merged_plan,
        }

    def _parse_plan_candidate(self, content: str) -> dict[str, Any]:
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            start = content.find("{")
            end = content.rfind("}")
            if start != -1 and end != -1 and end > start:
                try:
                    return json.loads(content[start : end + 1])
                except json.JSONDecodeError:
                    pass
        return {
            "objective": "Answer the finance question with grounded evidence",
            "need_identity_verification": False,
            "image_reasoning": False,
            "tool_sequence": [],
            "steps": ["Analyze the question", "Call tools if needed", "Compose grounded answer"],
            "final_answer_focus": ["Answer directly", "State evidence and limits"],
        }

    def _merge_plan_candidates(
        self,
        candidates: list[dict[str, Any]],
        has_images: bool,
        verified_identity: Optional[dict[str, Any]],
    ) -> dict[str, Any]:
        verification_votes = sum(
            1 for candidate in candidates if candidate.get("need_identity_verification")
        )
        image_votes = sum(1 for candidate in candidates if candidate.get("image_reasoning"))
        tool_scores: dict[str, int] = {}
        steps: list[str] = []
        focus: list[str] = []

        for candidate in candidates:
            for tool_name in candidate.get("tool_sequence", []):
                if tool_name in self.tools:
                    tool_scores[tool_name] = tool_scores.get(tool_name, 0) + 1
            for item in candidate.get("steps", []):
                if item not in steps:
                    steps.append(item)
            for item in candidate.get("final_answer_focus", []):
                if item not in focus:
                    focus.append(item)

        ranked_tools = [
            tool_name
            for tool_name, _ in sorted(tool_scores.items(), key=lambda item: (-item[1], item[0]))
        ]
        return {
            "objective": candidates[0].get("objective", "Answer the finance question"),
            "need_identity_verification": False if verified_identity else verification_votes >= 2,
            "identity_preverified": bool(verified_identity),
            "image_reasoning": has_images or image_votes >= 2,
            "tool_sequence": ranked_tools,
            "steps": steps[:5] or ["Analyze the question", "Call tools if needed", "Compose answer"],
            "final_answer_focus": focus[:5] or ["Answer directly", "State evidence and limits"],
        }

    def _format_execution_plan(self, execution_plan: dict[str, Any]) -> str:
        return (
            "Execution plan:\n"
            f"- objective: {execution_plan['objective']}\n"
            f"- identity verification first: {execution_plan['need_identity_verification']}\n"
            f"- image reasoning: {execution_plan['image_reasoning']}\n"
            f"- recommended tools: {', '.join(execution_plan['tool_sequence']) or 'dynamic'}\n"
            f"- steps: {'; '.join(execution_plan['steps'])}\n"
            f"- answer focus: {'; '.join(execution_plan['final_answer_focus'])}"
        )

    def _finalize_answer(
        self,
        user_query: str,
        execution_plan: dict[str, Any],
        draft_answer: str,
        tool_outputs: list[dict[str, Any]],
        has_images: bool,
    ) -> str:
        response = self.llm_client.complete(
            messages=[
                {"role": "system", "content": FINALIZER_PROMPT},
                {
                    "role": "user",
                    "content": json.dumps(
                        {
                            "user_query": user_query,
                            "has_images": has_images,
                            "execution_plan": execution_plan,
                            "draft_answer": draft_answer,
                            "tool_outputs": tool_outputs,
                        },
                        ensure_ascii=False,
                    ),
                },
            ],
            temperature=0,
        )
        return response["content"] or draft_answer

    def _build_memory_messages(self, memory_context: Optional[dict[str, Any]]) -> list[dict[str, str]]:
        if not memory_context:
            return []
        lines: list[str] = []
        short_term_memories = memory_context.get("short_term_memories", [])
        if short_term_memories:
            formatted = []
            for item in short_term_memories:
                payload = item.get("multimodal_payload")
                suffix = f" [multimodal={json.dumps(payload, ensure_ascii=False)}]" if payload else ""
                formatted.append(f"{item.get('role', 'unknown')}: {item.get('content', '')}{suffix}")
            lines.append("Recent conversation:\n" + "\n".join(formatted))
        user_profile = memory_context.get("user_profile")
        if user_profile:
            lines.append(
                "Long-term user profile:\n"
                f"- summary: {user_profile.get('profile_summary') or 'n/a'}\n"
                f"- preferences: {user_profile.get('stable_preferences') or 'n/a'}\n"
                f"- focus topics: {user_profile.get('preferred_topics') or 'n/a'}"
            )
        relevant_events = memory_context.get("relevant_events", [])
        if relevant_events:
            lines.append(
                "Relevant financial events:\n"
                + "\n".join(
                    f"{event.get('event_time')}: {event.get('title')} - {event.get('summary') or ''}"
                    for event in relevant_events
                )
            )
        return [{"role": "system", "content": "\n\n".join(lines)}] if lines else []

    def _build_runtime_planner_debug(
        self,
        planner_debug: dict[str, Any],
        execution_plan: dict[str, Any],
        tool_outputs: list[dict[str, Any]],
    ) -> dict[str, Any]:
        return {
            **planner_debug,
            "execution_plan_prompt": self._format_execution_plan(execution_plan),
            "executed_tools": [
                {"tool_name": item["tool_name"], "arguments": item["arguments"]}
                for item in tool_outputs
            ],
        }

    def _build_verified_identity_messages(
        self,
        verified_identity: Optional[dict[str, Any]],
    ) -> list[dict[str, str]]:
        if not verified_identity:
            return []
        return [
            {
                "role": "system",
                "content": (
                    "Application identity verification status: verified.\n"
                    f"user_id: {verified_identity['user_id']}\n"
                    f"user_code: {verified_identity['user_code']}\n"
                    f"verification_method: {verified_identity['verification_method']}\n"
                    f"expires_at: {verified_identity['expires_at']}\n"
                    "Use this verified identity directly for finance tools and do not ask the user to verify again."
                ),
            }
        ]

    def _build_user_content(self, user_query: str, images: list[dict[str, Any]]) -> Any:
        if not images:
            return user_query
        content: list[dict[str, Any]] = [{"type": "text", "text": user_query}]
        for image in images:
            image_url = image.get("image_url")
            image_base64 = image.get("image_base64")
            mime_type = image.get("mime_type", "image/png")
            if image_url and not image_base64:
                image_base64, mime_type = self._try_load_local_image(image_url, mime_type)
            if image_base64:
                image_url = f"data:{mime_type};base64,{image_base64}"
            if image_url:
                content.append({"type": "image_url", "image_url": {"url": image_url}})
        return content

    def _try_load_local_image(
        self,
        image_url: str,
        mime_type: str,
    ) -> tuple[Optional[str], str]:
        image_path = Path(image_url).expanduser()
        if not image_path.is_file():
            return None, mime_type
        detected_mime_type, _ = mimetypes.guess_type(image_path.name)
        with image_path.open("rb") as image_file:
            encoded = base64.b64encode(image_file.read()).decode("utf-8")
        return encoded, detected_mime_type or mime_type

    def _build_tool_registry(self) -> dict[str, ToolHandler]:
        return {
            "verify_user_identity": lambda **kwargs: mcp_tool_service.verify_user_identity(self.db, **kwargs),
            "get_account_overview": lambda **kwargs: mcp_tool_service.get_account_overview(self.db, **kwargs),
            "get_recent_transactions": lambda **kwargs: mcp_tool_service.get_recent_transactions(self.db, **kwargs),
            "get_monthly_spending_summary": (
                lambda **kwargs: mcp_tool_service.get_monthly_spending_summary(self.db, **kwargs)
            ),
            "detect_recurring_subscriptions": (
                lambda **kwargs: mcp_tool_service.detect_recurring_subscriptions(self.db, **kwargs)
            ),
            "get_upcoming_bills": lambda **kwargs: mcp_tool_service.get_upcoming_bills(self.db, **kwargs),
            "search_financial_events": lambda **kwargs: mcp_tool_service.search_financial_events(self.db, **kwargs),
        }

    def _tool_specs(self) -> list[dict[str, Any]]:
        return [
            {
                "type": "function",
                "function": {
                    "name": "verify_user_identity",
                    "description": "Verify user identity with user_code plus email, phone, or account_last4.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "user_code": {"type": "string"},
                            "email": {"type": "string"},
                            "phone": {"type": "string"},
                            "account_last4": {"type": "string"},
                        },
                        "required": ["user_code"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "get_account_overview",
                    "description": "Retrieve a user's account overview and linked institutions.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "user_id": {"type": "integer"},
                            "user_code": {"type": "string"},
                        },
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "get_recent_transactions",
                    "description": "Retrieve recent transactions for a user with optional filters.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "user_id": {"type": "integer"},
                            "user_code": {"type": "string"},
                            "account_id": {"type": "integer"},
                            "start_date": {"type": "string"},
                            "end_date": {"type": "string"},
                            "category": {"type": "string"},
                            "limit": {"type": "integer"},
                        },
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "get_monthly_spending_summary",
                    "description": "Summarize monthly spending totals, top categories, and largest expense.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "user_id": {"type": "integer"},
                            "user_code": {"type": "string"},
                            "month": {"type": "string"},
                            "category": {"type": "string"},
                        },
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "detect_recurring_subscriptions",
                    "description": "Detect recurring subscriptions from subscriptions and transaction history.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "user_id": {"type": "integer"},
                            "user_code": {"type": "string"},
                        },
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "get_upcoming_bills",
                    "description": "Return bills or subscriptions due soon.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "user_id": {"type": "integer"},
                            "user_code": {"type": "string"},
                            "days": {"type": "integer"},
                        },
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "search_financial_events",
                    "description": "Search long-term financial events with hybrid retrieval.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "user_id": {"type": "integer"},
                            "user_code": {"type": "string"},
                            "query": {"type": "string"},
                            "top_n": {"type": "integer"},
                        },
                        "required": ["query"],
                    },
                },
            },
        ]
