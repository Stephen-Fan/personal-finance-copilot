from __future__ import annotations

import base64
import hashlib
import hmac
import json
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy.orm import Session

from app.core.settings import get_settings
from app.schemas.auth import IdentityVerificationRequest
from app.services import identity_service


def verify_identity_and_issue_token(
    db: Session,
    payload: IdentityVerificationRequest,
) -> dict[str, Any]:
    verification_result = identity_service.verify_user_identity(
        db,
        user_code=payload.user_code,
        email=payload.email,
        phone=payload.phone,
        account_last4=payload.account_last4,
    )
    if not verification_result.get("verified"):
        return {
            "verified": False,
            "reason": verification_result.get("reason", "identity verification failed"),
            "verification_token": None,
            "identity": None,
        }

    user = verification_result["user"]
    verification_method = _detect_verification_method(payload)
    expires_at = datetime.now(UTC) + timedelta(minutes=get_settings().verification_token_ttl_minutes)
    token = _sign_token(
        {
            "user_id": user["id"],
            "user_code": user["user_code"],
            "verification_method": verification_method,
            "exp": int(expires_at.timestamp()),
        }
    )
    return {
        "verified": True,
        "reason": "ok",
        "verification_token": token,
        "identity": {
            "user_id": user["id"],
            "user_code": user["user_code"],
            "full_name": user["full_name"],
            "email_masked": user.get("email_masked"),
            "phone_masked": user.get("phone_masked"),
            "verification_method": verification_method,
            "expires_at": expires_at,
        },
    }


def validate_verification_token(token: str) -> dict[str, Any]:
    try:
        payload_b64, signature = token.split(".", 1)
    except ValueError:
        return {"verified": False, "reason": "invalid token format"}

    expected_signature = _sign_value(payload_b64)
    if not hmac.compare_digest(signature, expected_signature):
        return {"verified": False, "reason": "invalid token signature"}

    try:
        payload = json.loads(_b64decode(payload_b64))
    except (json.JSONDecodeError, ValueError):
        return {"verified": False, "reason": "invalid token payload"}

    expires_at = datetime.fromtimestamp(payload["exp"], tz=UTC)
    if expires_at <= datetime.now(UTC):
        return {"verified": False, "reason": "verification expired"}

    return {
        "verified": True,
        "identity": {
            "user_id": payload["user_id"],
            "user_code": payload["user_code"],
            "verification_method": payload["verification_method"],
            "expires_at": expires_at,
        },
    }


def _detect_verification_method(payload: IdentityVerificationRequest) -> str:
    if payload.email:
        return "email"
    if payload.phone:
        return "phone"
    return "account_last4"


def _sign_token(payload: dict[str, Any]) -> str:
    payload_b64 = _b64encode(json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8"))
    signature = _sign_value(payload_b64)
    return f"{payload_b64}.{signature}"


def _sign_value(value: str) -> str:
    secret = get_settings().verification_token_secret.encode("utf-8")
    return hmac.new(secret, value.encode("utf-8"), hashlib.sha256).hexdigest()


def _b64encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode("utf-8").rstrip("=")


def _b64decode(raw: str) -> str:
    padded = raw + "=" * (-len(raw) % 4)
    return base64.urlsafe_b64decode(padded.encode("utf-8")).decode("utf-8")
