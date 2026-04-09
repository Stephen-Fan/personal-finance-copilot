from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Transaction, User
from app.schemas.transaction import TransactionCreate, TransactionUpdate


def create_transaction(db: Session, payload: TransactionCreate) -> Transaction:
    transaction = Transaction(**payload.model_dump())
    db.add(transaction)
    db.commit()
    db.refresh(transaction)
    return transaction


def get_transaction_by_id(db: Session, transaction_id: int) -> Optional[Transaction]:
    return db.get(Transaction, transaction_id)


def list_transactions(
    db: Session,
    user_id: Optional[int] = None,
    account_id: Optional[int] = None,
    category: Optional[str] = None,
    direction: Optional[str] = None,
    start_date: Optional[datetime | date] = None,
    end_date: Optional[datetime | date] = None,
    limit: Optional[int] = None,
) -> list[Transaction]:
    stmt = select(Transaction).order_by(Transaction.transaction_date.desc(), Transaction.id.desc())
    if user_id is not None:
        stmt = stmt.where(Transaction.user_id == user_id)
    if account_id is not None:
        stmt = stmt.where(Transaction.account_id == account_id)
    if category is not None:
        stmt = stmt.where(Transaction.category == category)
    if direction is not None:
        stmt = stmt.where(Transaction.direction == direction)
    if start_date is not None:
        stmt = stmt.where(Transaction.transaction_date >= _normalize_dt(start_date, floor=True))
    if end_date is not None:
        stmt = stmt.where(Transaction.transaction_date <= _normalize_dt(end_date, floor=False))
    if limit is not None and limit > 0:
        stmt = stmt.limit(limit)
    return list(db.scalars(stmt).all())


def update_transaction(
    db: Session,
    transaction: Transaction,
    payload: TransactionUpdate,
) -> Transaction:
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(transaction, field, value)
    db.add(transaction)
    db.commit()
    db.refresh(transaction)
    return transaction


def user_exists(db: Session, user_id: int) -> bool:
    return db.get(User, user_id) is not None


def get_monthly_spending_summary(
    db: Session,
    user_id: int,
    month: str,
    category: Optional[str] = None,
) -> dict:
    start_dt, end_dt = _month_range(month)
    transactions = list_transactions(
        db,
        user_id=user_id,
        category=category,
        direction="expense",
        start_date=start_dt,
        end_date=end_dt,
    )
    if not transactions:
        return {
            "found": False,
            "month": month,
            "category": category,
            "total_spent": 0,
            "top_categories": [],
            "largest_expense": None,
        }

    totals: dict[str, Decimal] = defaultdict(lambda: Decimal("0"))
    for item in transactions:
        totals[item.category or "uncategorized"] += item.amount
    largest = max(transactions, key=lambda item: item.amount)
    return {
        "found": True,
        "month": month,
        "category": category,
        "transaction_count": len(transactions),
        "total_spent": float(sum(item.amount for item in transactions)),
        "top_categories": [
            {"category": name, "amount": float(amount)}
            for name, amount in sorted(totals.items(), key=lambda entry: entry[1], reverse=True)[:5]
        ],
        "largest_expense": {
            "transaction_id": largest.id,
            "merchant_name": largest.merchant_name,
            "amount": float(largest.amount),
            "transaction_date": largest.transaction_date.isoformat(),
            "category": largest.category,
        },
    }


def get_largest_expenses_since(
    db: Session,
    user_id: int,
    days: int = 7,
    limit: int = 5,
) -> list[Transaction]:
    start_dt = datetime.now(timezone.utc) - timedelta(days=days)
    transactions = list_transactions(
        db,
        user_id=user_id,
        direction="expense",
        start_date=start_dt,
    )
    return sorted(transactions, key=lambda item: item.amount, reverse=True)[:limit]


def _month_range(month: str) -> tuple[datetime, datetime]:
    year_text, month_text = month.split("-", 1)
    year = int(year_text)
    month_value = int(month_text)
    start_dt = datetime(year, month_value, 1, tzinfo=timezone.utc)
    if month_value == 12:
        next_month = datetime(year + 1, 1, 1, tzinfo=timezone.utc)
    else:
        next_month = datetime(year, month_value + 1, 1, tzinfo=timezone.utc)
    end_dt = next_month - timedelta(seconds=1)
    return start_dt, end_dt


def _normalize_dt(value: datetime | date, floor: bool) -> datetime:
    if isinstance(value, datetime):
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value
    if floor:
        return datetime.combine(value, datetime.min.time(), tzinfo=timezone.utc)
    return datetime.combine(value, datetime.max.time(), tzinfo=timezone.utc)
