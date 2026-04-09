from __future__ import annotations

from typing import Optional

from sqlalchemy.orm import Session

from app.db.models import User
from app.services import financial_account_service, user_service


def mask_email(email: Optional[str]) -> Optional[str]:
    if not email or "@" not in email:
        return email
    local, domain = email.split("@", 1)
    if len(local) <= 2:
        masked_local = local[0] + "*"
    else:
        masked_local = local[:2] + "*" * max(len(local) - 2, 1)
    return f"{masked_local}@{domain}"


def mask_phone(phone: Optional[str]) -> Optional[str]:
    if not phone or len(phone) < 7:
        return phone
    return f"{phone[:3]}****{phone[-4:]}"


def verify_user_identity(
    db: Session,
    user_code: str,
    email: Optional[str] = None,
    phone: Optional[str] = None,
    account_last4: Optional[str] = None,
) -> dict:
    user = user_service.get_user_by_code(db, user_code)
    if user is None:
        return {"verified": False, "reason": "user not found", "user_code": user_code}

    if not email and not phone and not account_last4:
        return {
            "verified": False,
            "reason": "email, phone, or account_last4 is required",
            "user_code": user_code,
        }

    email_match = email is not None and user.email == email
    phone_match = phone is not None and user.phone == phone
    account_match = False
    if account_last4 is not None:
        account_match = any(
            account.account_last4 == account_last4
            for account in financial_account_service.list_accounts(db, user_id=user.id)
        )

    verified = email_match or phone_match or account_match
    return {
        "verified": verified,
        "reason": "ok" if verified else "credential mismatch",
        "user": serialize_user_identity(user),
    }


def serialize_user_identity(user: User) -> dict:
    return {
        "id": user.id,
        "user_code": user.user_code,
        "full_name": user.full_name,
        "email_masked": mask_email(user.email),
        "phone_masked": mask_phone(user.phone),
    }
