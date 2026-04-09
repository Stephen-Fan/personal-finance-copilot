from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class SubscriptionBase(BaseModel):
    user_id: int
    merchant_name: str
    amount: Decimal = Field(decimal_places=2)
    billing_cycle: str
    next_due_date: date | None = None
    status: str = "active"


class SubscriptionCreate(SubscriptionBase):
    pass


class SubscriptionUpdate(BaseModel):
    merchant_name: str | None = None
    amount: Decimal | None = Field(default=None, decimal_places=2)
    billing_cycle: str | None = None
    next_due_date: date | None = None
    status: str | None = None


class SubscriptionRead(SubscriptionBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    updated_at: datetime
