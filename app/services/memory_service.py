from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
from decimal import Decimal
import logging
import re
from typing import Optional

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.db.models import ConversationMemory, FinancialEvent, Subscription, Transaction, User, UserProfile
from app.services import (
    conversation_memory_service,
    memory_vector_service,
    subscription_service,
    transaction_service,
    user_preference_service,
    user_service,
)

logger = logging.getLogger(__name__)

CATEGORY_KEYWORDS = [
    "dining",
    "groceries",
    "travel",
    "subscriptions",
    "rent",
    "bills",
    "salary",
    "refund",
]
STYLE_KEYWORDS = {
    "concise": "concise",
    "short": "concise",
    "brief": "concise",
    "detailed": "detailed",
    "plain english": "plain_english",
}


def get_user(db: Session, user_id: Optional[int], user_code: Optional[str]) -> Optional[User]:
    if user_id is not None:
        return user_service.get_user_by_id(db, user_id)
    if user_code is not None:
        return user_service.get_user_by_code(db, user_code)
    return None


def list_financial_events(db: Session, user_id: int) -> list[FinancialEvent]:
    stmt = (
        select(FinancialEvent)
        .where(FinancialEvent.user_id == user_id)
        .order_by(FinancialEvent.event_time.desc(), FinancialEvent.id.desc())
    )
    return list(db.scalars(stmt).all())


def get_user_profile(db: Session, user_id: int) -> Optional[UserProfile]:
    return db.scalar(select(UserProfile).where(UserProfile.user_id == user_id))


def get_relevant_financial_events(
    db: Session,
    user_id: int,
    query: str,
    limit: int = 5,
) -> list[FinancialEvent]:
    return [item["event"] for item in search_financial_events(db, user_id, query, limit)]


def get_conversation_texts_for_extraction(
    db: Session,
    user_id: int,
    session_id: Optional[str] = None,
    limit: int = 10,
) -> list[str]:
    memories = conversation_memory_service.list_conversation_memories(
        db,
        user_id=user_id,
        session_id=session_id,
        limit=limit,
    )
    memories.reverse()
    return [memory.content for memory in memories if memory.content.strip()]


def refresh_business_memory(
    db: Session,
    user: User,
) -> list[FinancialEvent]:
    events = _rebuild_business_events(db, user)
    db.commit()
    logger.info("business memory refreshed user_id=%s event_count=%s", user.id, len(events))
    return events


def refresh_conversation_memory(
    db: Session,
    user: User,
    conversation_texts: list[str],
) -> tuple[list[FinancialEvent], UserProfile]:
    events = _rebuild_conversation_events(db, user, conversation_texts)
    profile = _upsert_user_profile(db, user, conversation_texts)
    db.commit()
    logger.info(
        "conversation memory refreshed user_id=%s event_count=%s conversation_count=%s",
        user.id,
        len(events),
        len(conversation_texts),
    )
    db.refresh(profile)
    return events, profile


def search_financial_events(
    db: Session,
    user_id: int,
    query: str,
    top_n: int = 5,
) -> list[dict]:
    events = list_financial_events(db, user_id)
    if not events:
        return []

    query_terms = _tokenize(query)
    ranked: dict[int, dict] = {}
    for event in events:
        haystack = f"{event.title} {event.summary or ''}".lower()
        keyword_hits = sum(1 for term in query_terms if term in haystack)
        if keyword_hits > 0:
            keyword_score = 0.6 + min(keyword_hits, 5) * 0.08
            ranked[event.id] = {
                "event": event,
                "retrieval_score": keyword_score,
                "retrieval_sources": ["keyword"],
                "keyword_score": keyword_score,
                "vector_score": 0.0,
            }

    vector_rows = memory_vector_service.rank_documents(
        query,
        [(event.id, event.embedding) for event in events],
    )[: top_n * 2]
    event_map = {event.id: event for event in events}
    for row in vector_rows:
        event = event_map[row["event_id"]]
        vector_score = row["vector_score"] * 0.7
        existing = ranked.get(event.id)
        if existing is None:
            ranked[event.id] = {
                "event": event,
                "retrieval_score": vector_score,
                "retrieval_sources": ["vector"],
                "keyword_score": 0.0,
                "vector_score": vector_score,
            }
            continue
        existing["retrieval_score"] += vector_score
        existing["vector_score"] += vector_score
        if "vector" not in existing["retrieval_sources"]:
            existing["retrieval_sources"].append("vector")

    if ranked:
        return sorted(
            ranked.values(),
            key=lambda item: (item["retrieval_score"], item["event"].event_time, item["event"].id),
            reverse=True,
        )[:top_n]

    return [
        {
            "event": event,
            "retrieval_score": 0.0,
            "retrieval_sources": ["recent"],
            "keyword_score": 0.0,
            "vector_score": 0.0,
        }
        for event in events[:top_n]
    ]


def _rebuild_business_events(db: Session, user: User) -> list[FinancialEvent]:
    db.execute(
        delete(FinancialEvent).where(
            FinancialEvent.user_id == user.id,
            FinancialEvent.source_type.in_(["transaction", "subscription", "system_summary"]),
        )
    )

    events: list[FinancialEvent] = []
    transactions = transaction_service.list_transactions(db, user_id=user.id)
    subscriptions = subscription_service.list_subscriptions(db, user_id=user.id)

    for transaction in transactions:
        summary = transaction.description or transaction.merchant_name or transaction.category or ""
        if transaction.direction == "income" and _looks_like_salary(transaction):
            events.append(
                _build_event(
                    user.id,
                    "salary_deposit",
                    transaction.transaction_date,
                    f"Salary deposit from {transaction.merchant_name or 'income source'}",
                    f"Received ${float(transaction.amount):.2f} on {transaction.transaction_date.date().isoformat()}",
                    "transaction",
                    transaction.id,
                )
            )
        if transaction.direction == "expense" and transaction.amount >= Decimal("200.00"):
            events.append(
                _build_event(
                    user.id,
                    "large_expense",
                    transaction.transaction_date,
                    f"Large expense at {transaction.merchant_name or 'merchant'}",
                    f"Spent ${float(transaction.amount):.2f} on {transaction.category or 'uncategorized'}",
                    "transaction",
                    transaction.id,
                )
            )
        if transaction.direction == "income" and (
            (transaction.category or "").lower() == "refund" or "refund" in summary.lower()
        ):
            events.append(
                _build_event(
                    user.id,
                    "refund_received",
                    transaction.transaction_date,
                    f"Refund from {transaction.merchant_name or 'merchant'}",
                    f"Refund amount ${float(transaction.amount):.2f}",
                    "transaction",
                    transaction.id,
                )
            )

    monthly_totals: dict[str, Decimal] = defaultdict(lambda: Decimal("0"))
    for transaction in transactions:
        if transaction.direction != "expense":
            continue
        month_key = transaction.transaction_date.strftime("%Y-%m")
        monthly_totals[month_key] += transaction.amount
    for month_key, total in monthly_totals.items():
        month_transactions = [
            transaction
            for transaction in transactions
            if transaction.direction == "expense" and transaction.transaction_date.strftime("%Y-%m") == month_key
        ]
        if not month_transactions:
            continue
        event_time = max(item.transaction_date for item in month_transactions)
        top_category = _top_category(month_transactions)
        events.append(
            _build_event(
                user.id,
                "monthly_summary",
                event_time,
                f"{month_key} spending summary",
                f"Total spend ${float(total):.2f}; top category {top_category}",
                "system_summary",
                month_key,
            )
        )

    for subscription in subscriptions:
        events.append(
            _build_event(
                user.id,
                "subscription_detected",
                datetime.combine(
                    subscription.next_due_date or datetime.now().date(),
                    datetime.min.time(),
                    tzinfo=timezone.utc,
                ),
                f"Recurring subscription: {subscription.merchant_name}",
                f"{subscription.billing_cycle} charge around ${float(subscription.amount):.2f}",
                "subscription",
                subscription.id,
            )
        )
        if subscription.next_due_date is not None:
            events.append(
                _build_event(
                    user.id,
                    "bill_due",
                    datetime.combine(subscription.next_due_date, datetime.min.time(), tzinfo=timezone.utc),
                    f"Upcoming bill for {subscription.merchant_name}",
                    f"Next charge ${float(subscription.amount):.2f} due on {subscription.next_due_date.isoformat()}",
                    "subscription",
                    subscription.id,
                )
            )

    _attach_embeddings(events)
    for event in events:
        db.add(event)
    db.flush()
    return [
        event
        for event in list_financial_events(db, user.id)
        if event.source_type in {"transaction", "subscription", "system_summary"}
    ]


def _rebuild_conversation_events(
    db: Session,
    user: User,
    conversation_texts: list[str],
) -> list[FinancialEvent]:
    db.execute(
        delete(FinancialEvent).where(
            FinancialEvent.user_id == user.id,
            FinancialEvent.source_type == "conversation",
        )
    )
    events: list[FinancialEvent] = []
    for index, text in enumerate(conversation_texts, start=1):
        lowered = text.lower()
        if "subscription" in lowered:
            events.append(
                _build_event(
                    user.id,
                    "subscription_detected",
                    datetime.now(timezone.utc),
                    "User frequently asks about subscriptions",
                    text[:300],
                    "conversation",
                    f"conversation-{index}",
                )
            )
        elif "bill" in lowered:
            events.append(
                _build_event(
                    user.id,
                    "bill_due",
                    datetime.now(timezone.utc),
                    "User frequently asks about bills",
                    text[:300],
                    "conversation",
                    f"conversation-{index}",
                )
            )
        elif "monthly" in lowered or "summary" in lowered:
            events.append(
                _build_event(
                    user.id,
                    "monthly_summary",
                    datetime.now(timezone.utc),
                    "User asks for monthly summaries",
                    text[:300],
                    "conversation",
                    f"conversation-{index}",
                )
            )
    _attach_embeddings(events)
    for event in events:
        db.add(event)
    db.flush()
    return [event for event in list_financial_events(db, user.id) if event.source_type == "conversation"]


def _upsert_user_profile(
    db: Session,
    user: User,
    conversation_texts: list[str],
) -> UserProfile:
    profile = get_user_profile(db, user.id)
    if profile is None:
        profile = UserProfile(user_id=user.id)
    preference = user_preference_service.get_user_preference_by_user_id(db, user.id)
    blob = "\n".join(conversation_texts).lower()
    topics = _extract_topics(preference.focus_topics if preference else None, blob)
    style = _extract_style(preference.response_style if preference else None, blob)
    stable_preferences = _build_stable_preferences(preference, style)
    profile.profile_summary = (
        f"{user.full_name} ({user.user_code}) typically focuses on {topics} and prefers {style} answers."
    )
    profile.communication_style = style
    profile.preferred_topics = topics
    profile.stable_preferences = stable_preferences
    profile.source_summary = _build_source_summary(preference is not None, len(conversation_texts))
    profile.refreshed_at = datetime.now(timezone.utc)
    db.add(profile)
    db.flush()
    return profile


def _extract_topics(preference_topics: Optional[str], blob: str) -> str:
    topics: list[str] = []
    if preference_topics:
        topics.extend(_split_items(preference_topics))
    for keyword in CATEGORY_KEYWORDS:
        if keyword in blob and keyword not in topics:
            topics.append(keyword)
    return ", ".join(topics[:6]) or "spending summaries"


def _extract_style(preference_style: Optional[str], blob: str) -> str:
    if preference_style:
        return preference_style
    for keyword, style in STYLE_KEYWORDS.items():
        if keyword in blob:
            return style
    return "clear, concise"


def _build_stable_preferences(preference, style: str) -> str:
    parts: list[str] = [f"communication_style={style}"]
    if preference:
        if preference.preferred_name:
            parts.append(f"preferred_name={preference.preferred_name}")
        if preference.response_length:
            parts.append(f"response_length={preference.response_length}")
        if preference.preferred_language:
            parts.append(f"language={preference.preferred_language}")
        if preference.additional_preferences:
            parts.append(f"notes={preference.additional_preferences}")
    return "; ".join(parts)


def _build_source_summary(has_preference: bool, conversation_count: int) -> str:
    parts = ["conversation memory"]
    if has_preference:
        parts.append("user preference settings")
    parts.append(f"{conversation_count} recent messages")
    return "; ".join(parts)


def _build_event(
    user_id: int,
    event_type: str,
    event_time: datetime,
    title: str,
    summary: str,
    source_type: str,
    source_id,
) -> FinancialEvent:
    if event_time.tzinfo is None:
        event_time = event_time.replace(tzinfo=timezone.utc)
    return FinancialEvent(
        user_id=user_id,
        event_type=event_type,
        event_time=event_time,
        title=title,
        summary=summary,
        source_type=source_type,
        source_id=str(source_id),
    )


def _attach_embeddings(events: list[FinancialEvent]) -> None:
    if not events:
        return
    documents = [
        "\n".join(part for part in [event.event_type, event.title, event.summary or "", event.source_type] if part)
        for event in events
    ]
    embeddings = memory_vector_service.embed_texts(documents)
    for event, embedding in zip(events, embeddings):
        event.embedding = embedding


def _looks_like_salary(transaction: Transaction) -> bool:
    summary = " ".join(
        [
            transaction.merchant_name or "",
            transaction.category or "",
            transaction.description or "",
        ]
    ).lower()
    return "salary" in summary or "payroll" in summary or "deposit" in summary


def _top_category(transactions: list[Transaction]) -> str:
    totals: dict[str, Decimal] = defaultdict(lambda: Decimal("0"))
    for item in transactions:
        totals[item.category or "uncategorized"] += item.amount
    return max(totals.items(), key=lambda entry: entry[1])[0]


def _split_items(text: str) -> list[str]:
    normalized = text.replace("，", ",").replace("、", ",").replace("；", ",")
    return [item.strip() for item in normalized.split(",") if item.strip()]


def _tokenize(text: str) -> list[str]:
    return [token for token in re.findall(r"[a-z0-9_]+", text.lower()) if len(token) > 2]
