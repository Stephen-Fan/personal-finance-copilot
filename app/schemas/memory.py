from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


class BusinessMemoryExtractRequest(BaseModel):
    user_id: Optional[int] = None
    user_code: Optional[str] = None


class ConversationMemoryExtractRequest(BaseModel):
    user_id: int
    recent_limit: int = Field(default=10, ge=1, le=50)


class ConversationMemoryCreate(BaseModel):
    user_id: int
    session_id: str
    role: str
    content: str
    multimodal_payload: Optional[dict[str, Any]] = None


class ConversationMemoryRead(BaseModel):
    id: int
    user_id: int
    session_id: str
    role: str
    content: str
    multimodal_payload: Optional[dict[str, Any]] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class FinancialEventRead(BaseModel):
    id: int
    user_id: int
    event_type: str
    event_time: datetime
    title: str
    summary: Optional[str] = None
    source_type: str
    source_id: Optional[str] = None

    model_config = {"from_attributes": True}


class FinancialEventSearchRequest(BaseModel):
    user_id: Optional[int] = None
    user_code: Optional[str] = None
    query: str
    top_n: int = Field(default=5, ge=1, le=20)


class FinancialEventSearchItem(FinancialEventRead):
    retrieval_score: float
    retrieval_sources: list[str]
    retrieval_label: str
    matched_by_keyword: bool
    matched_by_vector: bool
    keyword_score: float
    vector_score: float


class FinancialEventSearchResponse(BaseModel):
    user_id: int
    query: str
    top_n: int
    results: list[FinancialEventSearchItem]


class UserProfileRead(BaseModel):
    id: int
    user_id: int
    profile_summary: Optional[str] = None
    communication_style: Optional[str] = None
    preferred_topics: Optional[str] = None
    stable_preferences: Optional[str] = None
    source_summary: Optional[str] = None
    refreshed_at: datetime
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class BusinessMemoryExtractResponse(BaseModel):
    user_id: int
    event_count: int
    financial_events: list[FinancialEventRead]


class ConversationMemoryExtractResponse(BaseModel):
    user_id: int
    event_count: int
    profile_updated: bool
    financial_events: list[FinancialEventRead]
    user_profile: Optional[UserProfileRead] = None
