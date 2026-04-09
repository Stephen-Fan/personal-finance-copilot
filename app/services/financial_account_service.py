from __future__ import annotations

from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import FinancialAccount, User
from app.schemas.financial_account import FinancialAccountCreate, FinancialAccountUpdate


def create_account(db: Session, payload: FinancialAccountCreate) -> FinancialAccount:
    account = FinancialAccount(**payload.model_dump())
    db.add(account)
    db.commit()
    db.refresh(account)
    return account


def get_account_by_id(db: Session, account_id: int) -> Optional[FinancialAccount]:
    return db.get(FinancialAccount, account_id)


def get_account_by_code(db: Session, account_code: str) -> Optional[FinancialAccount]:
    return db.scalar(select(FinancialAccount).where(FinancialAccount.account_code == account_code))


def list_accounts(
    db: Session,
    user_id: Optional[int] = None,
) -> list[FinancialAccount]:
    stmt = select(FinancialAccount).order_by(FinancialAccount.id.desc())
    if user_id is not None:
        stmt = stmt.where(FinancialAccount.user_id == user_id)
    return list(db.scalars(stmt).all())


def list_accounts_by_last4(db: Session, account_last4: str) -> list[FinancialAccount]:
    stmt = select(FinancialAccount).where(FinancialAccount.account_last4 == account_last4)
    return list(db.scalars(stmt).all())


def update_account(
    db: Session,
    account: FinancialAccount,
    payload: FinancialAccountUpdate,
) -> FinancialAccount:
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(account, field, value)
    db.add(account)
    db.commit()
    db.refresh(account)
    return account


def user_exists(db: Session, user_id: int) -> bool:
    return db.get(User, user_id) is not None
