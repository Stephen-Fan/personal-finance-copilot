from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class FinancialAccountBase(BaseModel):
    user_id: int
    account_code: str
    account_type: str
    institution_name: str
    account_last4: Optional[str] = None
    currency: str = "USD"
    status: str = "active"


class FinancialAccountCreate(FinancialAccountBase):
    pass


class FinancialAccountUpdate(BaseModel):
    account_type: Optional[str] = None
    institution_name: Optional[str] = None
    account_last4: Optional[str] = None
    currency: Optional[str] = None
    status: Optional[str] = None


class FinancialAccountRead(FinancialAccountBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    updated_at: datetime
