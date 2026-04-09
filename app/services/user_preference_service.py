from __future__ import annotations

from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import User, UserPreference
from app.schemas.user_preference import UserPreferenceUpsert


def get_user_preference_by_user_id(
    db: Session,
    user_id: int,
) -> Optional[UserPreference]:
    return db.scalar(select(UserPreference).where(UserPreference.user_id == user_id))


def get_user_preference_by_user_code(
    db: Session,
    user_code: str,
) -> Optional[UserPreference]:
    stmt = (
        select(UserPreference)
        .join(User, User.id == UserPreference.user_id)
        .where(User.user_code == user_code)
    )
    return db.scalar(stmt)


def upsert_user_preference(db: Session, payload: UserPreferenceUpsert) -> UserPreference:
    preference = get_user_preference_by_user_id(db, payload.user_id)
    if preference is None:
        preference = UserPreference(user_id=payload.user_id)
    for field, value in payload.model_dump().items():
        if field == "user_id":
            continue
        setattr(preference, field, value)
    db.add(preference)
    db.commit()
    db.refresh(preference)
    return preference
