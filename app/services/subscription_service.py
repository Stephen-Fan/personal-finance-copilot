from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Subscription, Transaction, User
from app.schemas.subscription import SubscriptionCreate, SubscriptionUpdate


def create_subscription(db: Session, payload: SubscriptionCreate) -> Subscription:
    subscription = Subscription(**payload.model_dump())
    db.add(subscription)
    db.commit()
    db.refresh(subscription)
    return subscription


def get_subscription_by_id(db: Session, subscription_id: int) -> Optional[Subscription]:
    return db.get(Subscription, subscription_id)


def list_subscriptions(db: Session, user_id: Optional[int] = None) -> list[Subscription]:
    stmt = select(Subscription).order_by(Subscription.next_due_date.asc(), Subscription.id.desc())
    if user_id is not None:
        stmt = stmt.where(Subscription.user_id == user_id)
    return list(db.scalars(stmt).all())


def update_subscription(
    db: Session,
    subscription: Subscription,
    payload: SubscriptionUpdate,
) -> Subscription:
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(subscription, field, value)
    db.add(subscription)
    db.commit()
    db.refresh(subscription)
    return subscription


def user_exists(db: Session, user_id: int) -> bool:
    return db.get(User, user_id) is not None


def detect_recurring_subscriptions(db: Session, user_id: int) -> list[dict]:
    subscriptions = list_subscriptions(db, user_id=user_id)
    results = [
        {
            "merchant_name": item.merchant_name,
            "amount": float(item.amount),
            "billing_cycle": item.billing_cycle,
            "next_due_date": item.next_due_date.isoformat() if item.next_due_date else None,
            "status": item.status,
            "source": "subscriptions_table",
        }
        for item in subscriptions
    ]

    transactions = list(
        db.scalars(
            select(Transaction)
            .where(Transaction.user_id == user_id, Transaction.direction == "expense")
            .order_by(Transaction.transaction_date.asc())
        ).all()
    )
    grouped: dict[str, list[Transaction]] = defaultdict(list)
    for transaction in transactions:
        if transaction.merchant_name:
            grouped[transaction.merchant_name.lower()].append(transaction)

    for merchant_key, merchant_transactions in grouped.items():
        if len(merchant_transactions) < 2:
            continue
        intervals = []
        amounts = [item.amount for item in merchant_transactions]
        for previous, current in zip(merchant_transactions, merchant_transactions[1:]):
            intervals.append((current.transaction_date.date() - previous.transaction_date.date()).days)
        if not intervals:
            continue
        avg_interval = sum(intervals) / len(intervals)
        amount_span = max(amounts) - min(amounts)
        if 20 <= avg_interval <= 40 and amount_span <= Decimal("3.00"):
            merchant_name = merchant_transactions[-1].merchant_name or merchant_key
            if any(item["merchant_name"].lower() == merchant_name.lower() for item in results):
                continue
            results.append(
                {
                    "merchant_name": merchant_name,
                    "amount": float(sum(amounts) / len(amounts)),
                    "billing_cycle": "monthly",
                    "next_due_date": None,
                    "status": "detected",
                    "source": "transaction_pattern",
                }
            )
    return sorted(results, key=lambda item: (item["merchant_name"], item["source"]))


def get_upcoming_bills(
    db: Session,
    user_id: int,
    days: int = 30,
) -> list[dict]:
    today = date.today()
    cutoff = today + timedelta(days=days)
    subscriptions = list(
        db.scalars(
            select(Subscription)
            .where(
                Subscription.user_id == user_id,
                Subscription.status.in_(["active", "detected"]),
            )
            .order_by(Subscription.next_due_date.asc(), Subscription.id.asc())
        ).all()
    )
    return [
        {
            "subscription_id": item.id,
            "merchant_name": item.merchant_name,
            "amount": float(item.amount),
            "billing_cycle": item.billing_cycle,
            "next_due_date": item.next_due_date.isoformat() if item.next_due_date else None,
            "status": item.status,
        }
        for item in subscriptions
        if item.next_due_date is not None and today <= item.next_due_date <= cutoff
    ]
