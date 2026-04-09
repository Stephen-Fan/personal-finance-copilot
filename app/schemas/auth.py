from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, model_validator


class IdentityVerificationRequest(BaseModel):
    user_code: str
    email: Optional[str] = None
    phone: Optional[str] = None
    account_last4: Optional[str] = None

    @model_validator(mode="after")
    def validate_credentials(self) -> "IdentityVerificationRequest":
        if not self.email and not self.phone and not self.account_last4:
            raise ValueError("email, phone, or account_last4 is required")
        return self


class VerifiedIdentity(BaseModel):
    user_id: int
    user_code: str
    full_name: str
    email_masked: Optional[str] = None
    phone_masked: Optional[str] = None
    verification_method: str
    expires_at: datetime


class IdentityVerificationResponse(BaseModel):
    verified: bool
    reason: str
    verification_token: Optional[str] = None
    identity: Optional[VerifiedIdentity] = None
