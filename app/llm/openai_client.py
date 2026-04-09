from __future__ import annotations

import json
import re
from datetime import datetime, timedelta
from typing import Any

from openai import OpenAI

from app.core.settings import get_settings


class OpenAIClient:
    def __init__(self) -> None:
        settings = get_settings()
        self.model = settings.openai_model
        self.mock_mode = not settings.openai_api_key or settings.openai_api_key == "test-key"
        self.client = None if self.mock_mode else OpenAI(api_key=settings.openai_api_key)

    def complete_with_tools(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
        tool_choice: str = "auto",
        temperature: float = 0,
    ) -> dict[str, Any]:
        if self.mock_mode:
            return self._mock_complete_with_tools(messages)
        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            tools=tools,
            tool_choice=tool_choice,
            temperature=temperature,
        )
        message = response.choices[0].message
        tool_calls = []
        for call in message.tool_calls or []:
            try:
                arguments = json.loads(call.function.arguments)
            except json.JSONDecodeError:
                arguments = {}
            tool_calls.append(
                {
                    "id": call.id,
                    "name": call.function.name,
                    "arguments": arguments,
                }
            )
        return {
            "content": message.content or "",
            "assistant_message": {
                "role": "assistant",
                "content": message.content or "",
                "tool_calls": [
                    {
                        "id": call.id,
                        "type": "function",
                        "function": {
                            "name": call.function.name,
                            "arguments": call.function.arguments,
                        },
                    }
                    for call in (message.tool_calls or [])
                ],
            },
            "tool_calls": tool_calls,
            "raw_response": response.model_dump(),
        }

    def complete(
        self,
        messages: list[dict[str, Any]],
        temperature: float = 0,
    ) -> dict[str, Any]:
        if self.mock_mode:
            return self._mock_complete(messages)
        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=temperature,
        )
        message = response.choices[0].message
        return {
            "content": message.content or "",
            "raw_response": response.model_dump(),
        }

    def _mock_complete_with_tools(self, messages: list[dict[str, Any]]) -> dict[str, Any]:
        latest_user_text = self._extract_latest_user_text(messages)
        tool_messages = [message for message in messages if message.get("role") == "tool"]
        if tool_messages:
            return {
                "content": self._mock_draft_answer(tool_messages[-1].get("content", "")),
                "assistant_message": {"role": "assistant", "content": "", "tool_calls": []},
                "tool_calls": [],
                "raw_response": {"mock": True},
            }

        tool_name, arguments = self._select_mock_tool(latest_user_text)
        tool_call = {
            "id": "mock-tool-call",
            "name": tool_name,
            "arguments": arguments,
        }
        return {
            "content": "",
            "assistant_message": {
                "role": "assistant",
                "content": "",
                "tool_calls": [
                    {
                        "id": "mock-tool-call",
                        "type": "function",
                        "function": {
                            "name": tool_name,
                            "arguments": json.dumps(arguments),
                        },
                    }
                ],
            },
            "tool_calls": [tool_call],
            "raw_response": {"mock": True},
        }

    def _mock_complete(self, messages: list[dict[str, Any]]) -> dict[str, Any]:
        system_prompt = messages[0]["content"].lower() if messages else ""
        user_content = messages[-1]["content"] if messages else ""

        if "internal planner" in system_prompt:
            user_text = str(user_content)
            tool_name, arguments = self._select_mock_tool(user_text)
            response = {
                "objective": "Answer the user finance question with tool-grounded evidence",
                "need_identity_verification": tool_name
                in {"get_account_overview", "get_recent_transactions", "get_monthly_spending_summary"},
                "image_reasoning": "image" in user_text.lower() or "receipt" in user_text.lower(),
                "tool_sequence": [tool_name],
                "steps": ["Resolve the user", "Call the finance tool", "Summarize the result"],
                "final_answer_focus": ["Direct answer", "Evidence", "Limits if data is missing"],
            }
            return {"content": json.dumps(response), "raw_response": {"mock": True}}

        if "final response composer" in system_prompt:
            payload = json.loads(str(user_content))
            return {
                "content": self._mock_finalize_from_payload(payload),
                "raw_response": {"mock": True},
            }

        return {"content": "Mock response", "raw_response": {"mock": True}}

    def _extract_latest_user_text(self, messages: list[dict[str, Any]]) -> str:
        for message in reversed(messages):
            if message.get("role") != "user":
                continue
            content = message.get("content", "")
            if isinstance(content, str):
                return content
            if isinstance(content, list):
                text_parts = [item.get("text", "") for item in content if item.get("type") == "text"]
                return " ".join(text_parts)
        return ""

    def _select_mock_tool(self, user_text: str) -> tuple[str, dict[str, Any]]:
        text = user_text.lower()
        user_code_match = re.search(r"u\d{4,}", user_text, flags=re.IGNORECASE)
        user_code = user_code_match.group(0).upper() if user_code_match else "U0001"

        if "subscription" in text:
            return "detect_recurring_subscriptions", {"user_code": user_code}
        if "bill" in text or "due" in text:
            return "get_upcoming_bills", {"user_code": user_code, "days": 30}
        if "account" in text:
            return "get_account_overview", {"user_code": user_code}
        if "event" in text or "recently" in text:
            return "search_financial_events", {"user_code": user_code, "query": user_text, "top_n": 5}
        if "spend" in text or "summary" in text or "dining" in text:
            return "get_monthly_spending_summary", {
                "user_code": user_code,
                "month": self._infer_month(text),
                "category": "dining" if "dining" in text else None,
            }
        return "get_recent_transactions", {"user_code": user_code, "limit": 5}

    def _infer_month(self, text: str) -> str:
        named_months = {
            "january": "01",
            "february": "02",
            "march": "03",
            "april": "04",
            "may": "05",
            "june": "06",
            "july": "07",
            "august": "08",
            "september": "09",
            "october": "10",
            "november": "11",
            "december": "12",
        }
        for month_name, month_number in named_months.items():
            if month_name in text:
                return f"2026-{month_number}"
        if "last month" in text:
            current = datetime(2026, 4, 5)
            previous_month = current.replace(day=1) - timedelta(days=1)
            return previous_month.strftime("%Y-%m")
        return "2026-04"

    def _mock_draft_answer(self, tool_content: str) -> str:
        try:
            payload = json.loads(tool_content)
        except json.JSONDecodeError:
            return "Tool call completed."
        if payload.get("found") is False:
            return payload.get("reason", "No result found.")
        return "Tool call completed with usable evidence."

    def _mock_finalize_from_payload(self, payload: dict[str, Any]) -> str:
        tool_outputs = payload.get("tool_outputs", [])
        if not tool_outputs:
            return payload.get("draft_answer") or "I could not find enough evidence."
        latest = tool_outputs[-1]
        tool_name = latest.get("tool_name")
        result = latest.get("result", {})

        if tool_name == "detect_recurring_subscriptions":
            subscriptions = result.get("subscriptions", [])
            merchants = ", ".join(item.get("merchant_name", "unknown") for item in subscriptions[:5])
            return f"You have {len(subscriptions)} recurring subscriptions on file: {merchants}."
        if tool_name == "get_monthly_spending_summary":
            if not result.get("found"):
                return "I could not find spending data for that month."
            total = result.get("total_spent", 0)
            largest = result.get("largest_expense") or {}
            merchant = largest.get("merchant_name", "unknown merchant")
            amount = largest.get("amount", 0)
            return f"You spent ${total:.2f}. Your largest expense was ${amount:.2f} at {merchant}."
        if tool_name == "get_account_overview":
            accounts = result.get("accounts", [])
            institutions = ", ".join(item.get("institution_name", "unknown") for item in accounts)
            return f"You have {len(accounts)} linked accounts across {institutions}."
        if tool_name == "get_upcoming_bills":
            bills = result.get("bills", [])
            if not bills:
                return "You do not have any upcoming bills in the selected window."
            names = ", ".join(item.get("merchant_name", "unknown") for item in bills)
            return f"You have {len(bills)} upcoming bills: {names}."
        if tool_name == "search_financial_events":
            results = result.get("results", [])
            if not results:
                return "I could not find matching financial events."
            first = results[0]["event"]
            return f"The closest financial event is '{first['title']}', which says: {first.get('summary') or 'no summary'}."
        if tool_name == "get_recent_transactions":
            transactions = result.get("transactions", [])
            if not transactions:
                return "I could not find recent transactions."
            first = transactions[0]
            return f"I found {len(transactions)} recent transactions. The latest is {first.get('merchant_name')} for ${first.get('amount'):.2f}."
        return payload.get("draft_answer") or "I gathered the requested finance data."
