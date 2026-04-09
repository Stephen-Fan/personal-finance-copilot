from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class TransactionBase(BaseModel):
    user_id: int
    account_id: int
    transaction_code: str
    transaction_date: datetime
    merchant_name: Optional[str] = None
    category: Optional[str] = None
    amount: Decimal = Field(decimal_places=2)
    direction: str
    payment_method: Optional[str] = None
    description: Optional[str] = None


class TransactionCreate(TransactionBase):
    pass


class TransactionUpdate(BaseModel):
    transaction_date: Optional[datetime] = None
    merchant_name: Optional[str] = None
    category: Optional[str] = None
    amount: Optional[Decimal] = Field(default=None, decimal_places=2)
    direction: Optional[str] = None
    payment_method: Optional[str] = None
    description: Optional[str] = None


class TransactionRead(TransactionBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    updated_at: datetime
