from __future__ import annotations

from datetime import date, datetime
from typing import Optional

from sqlalchemy.orm import Session

from app.db.models import FinancialAccount, FinancialEvent, Transaction, User
from app.services import (
    financial_account_service,
    identity_service,
    memory_service,
    subscription_service,
    transaction_service,
    user_service,
)


def verify_user_identity(
    db: Session,
    user_code: str,
    email: Optional[str] = None,
    phone: Optional[str] = None,
    account_last4: Optional[str] = None,
) -> dict:
    return identity_service.verify_user_identity(
        db,
        user_code=user_code,
        email=email,
        phone=phone,
        account_last4=account_last4,
    )


def get_account_overview(
    db: Session,
    user_id: Optional[int] = None,
    user_code: Optional[str] = None,
) -> dict:
    user = _resolve_user(db, user_id=user_id, user_code=user_code)
    if user is None:
        return {"found": False, "reason": "user not found", "accounts": []}
    accounts = financial_account_service.list_accounts(db, user_id=user.id)
    return {
        "found": True,
        "user": identity_service.serialize_user_identity(user),
        "accounts": [serialize_account(item) for item in accounts],
    }


def get_recent_transactions(
    db: Session,
    user_id: Optional[int] = None,
    user_code: Optional[str] = None,
    account_id: Optional[int] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    category: Optional[str] = None,
    limit: Optional[int] = None,
) -> dict:
    user = _resolve_user(db, user_id=user_id, user_code=user_code)
    if user is None:
        return {"found": False, "reason": "user not found", "transactions": []}
    transactions = transaction_service.list_transactions(
        db,
        user_id=user.id,
        account_id=account_id,
        start_date=_parse_datetime(start_date),
        end_date=_parse_datetime(end_date),
        category=category,
        limit=limit,
    )
    return {
        "found": True,
        "user": identity_service.serialize_user_identity(user),
        "count": len(transactions),
        "transactions": [serialize_transaction(item) for item in transactions],
    }


def get_monthly_spending_summary(
    db: Session,
    user_id: Optional[int] = None,
    user_code: Optional[str] = None,
    month: Optional[str] = None,
    category: Optional[str] = None,
) -> dict:
    user = _resolve_user(db, user_id=user_id, user_code=user_code)
    if user is None:
        return {"found": False, "reason": "user not found"}
    if not month:
        month = datetime.utcnow().strftime("%Y-%m")
    summary = transaction_service.get_monthly_spending_summary(
        db,
        user_id=user.id,
        month=month,
        category=category,
    )
    return {
        **summary,
        "user": identity_service.serialize_user_identity(user),
    }


def detect_recurring_subscriptions(
    db: Session,
    user_id: Optional[int] = None,
    user_code: Optional[str] = None,
) -> dict:
    user = _resolve_user(db, user_id=user_id, user_code=user_code)
    if user is None:
        return {"found": False, "reason": "user not found", "subscriptions": []}
    subscriptions = subscription_service.detect_recurring_subscriptions(db, user.id)
    return {
        "found": True,
        "user": identity_service.serialize_user_identity(user),
        "count": len(subscriptions),
        "subscriptions": subscriptions,
    }


def get_upcoming_bills(
    db: Session,
    user_id: Optional[int] = None,
    user_code: Optional[str] = None,
    days: int = 30,
) -> dict:
    user = _resolve_user(db, user_id=user_id, user_code=user_code)
    if user is None:
        return {"found": False, "reason": "user not found", "bills": []}
    bills = subscription_service.get_upcoming_bills(db, user.id, days=days)
    return {
        "found": True,
        "user": identity_service.serialize_user_identity(user),
        "count": len(bills),
        "bills": bills,
    }


def search_financial_events(
    db: Session,
    query: str,
    user_id: Optional[int] = None,
    user_code: Optional[str] = None,
    top_n: int = 5,
) -> dict:
    user = _resolve_user(db, user_id=user_id, user_code=user_code)
    if user is None:
        return {"found": False, "reason": "user not found", "results": []}
    results = memory_service.search_financial_events(
        db,
        user_id=user.id,
        query=query,
        top_n=top_n,
    )
    return {
        "found": True,
        "user": identity_service.serialize_user_identity(user),
        "count": len(results),
        "results": [
            {
                "event": serialize_financial_event(item["event"]),
                "retrieval_score": item["retrieval_score"],
                "retrieval_sources": item["retrieval_sources"],
                "keyword_score": item.get("keyword_score", 0.0),
                "vector_score": item.get("vector_score", 0.0),
            }
            for item in results
        ],
    }


def serialize_user(user: User) -> dict:
    return {
        "id": user.id,
        "user_code": user.user_code,
        "full_name": user.full_name,
        "email": user.email,
        "phone": user.phone,
        "address": user.address,
        "created_at": user.created_at.isoformat(),
        "updated_at": user.updated_at.isoformat(),
    }


def serialize_account(account: FinancialAccount) -> dict:
    return {
        "id": account.id,
        "user_id": account.user_id,
        "account_code": account.account_code,
        "account_type": account.account_type,
        "institution_name": account.institution_name,
        "account_last4": account.account_last4,
        "currency": account.currency,
        "status": account.status,
        "created_at": account.created_at.isoformat(),
        "updated_at": account.updated_at.isoformat(),
    }


def serialize_transaction(transaction: Transaction) -> dict:
    return {
        "id": transaction.id,
        "user_id": transaction.user_id,
        "account_id": transaction.account_id,
        "transaction_code": transaction.transaction_code,
        "transaction_date": transaction.transaction_date.isoformat(),
        "merchant_name": transaction.merchant_name,
        "category": transaction.category,
        "amount": float(transaction.amount),
        "direction": transaction.direction,
        "payment_method": transaction.payment_method,
        "description": transaction.description,
        "created_at": transaction.created_at.isoformat(),
        "updated_at": transaction.updated_at.isoformat(),
    }


def serialize_financial_event(event: FinancialEvent) -> dict:
    return {
        "id": event.id,
        "user_id": event.user_id,
        "event_type": event.event_type,
        "event_time": event.event_time.isoformat(),
        "title": event.title,
        "summary": event.summary,
        "source_type": event.source_type,
        "source_id": event.source_id,
    }


def _resolve_user(
    db: Session,
    user_id: Optional[int] = None,
    user_code: Optional[str] = None,
) -> Optional[User]:
    if user_id is not None:
        return user_service.get_user_by_id(db, user_id)
    if user_code is not None:
        return user_service.get_user_by_code(db, user_code)
    return None


def _parse_datetime(value: Optional[str]) -> Optional[datetime | date]:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        try:
            return date.fromisoformat(value)
        except ValueError:
            return None
