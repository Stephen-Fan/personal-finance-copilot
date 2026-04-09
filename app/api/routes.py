from __future__ import annotations

import base64
import json
import logging
import re
from datetime import date, datetime
from typing import Optional
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from openai import BadRequestError
from sqlalchemy.orm import Session

from app.core.settings import get_settings
from app.db.session import get_db
from app.llm.finance_agent import FinanceAgent
from app.llm.openai_client import OpenAIClient
from app.llm.openai_tts_client import OpenAITTSClient
from app.schemas.agent import AgentQueryRequest, AgentQueryResponse
from app.schemas.auth import IdentityVerificationRequest, IdentityVerificationResponse
from app.schemas.financial_account import (
    FinancialAccountCreate,
    FinancialAccountRead,
    FinancialAccountUpdate,
)
from app.schemas.memory import (
    BusinessMemoryExtractRequest,
    BusinessMemoryExtractResponse,
    ConversationMemoryCreate,
    ConversationMemoryExtractRequest,
    ConversationMemoryExtractResponse,
    ConversationMemoryRead,
    FinancialEventRead,
    FinancialEventSearchItem,
    FinancialEventSearchRequest,
    FinancialEventSearchResponse,
    UserProfileRead,
)
from app.schemas.subscription import SubscriptionCreate, SubscriptionRead, SubscriptionUpdate
from app.schemas.transaction import TransactionCreate, TransactionRead, TransactionUpdate
from app.schemas.user import UserCreate, UserRead, UserUpdate
from app.schemas.user_preference import UserPreferenceRead, UserPreferenceUpsert
from app.services import (
    conversation_memory_service,
    financial_account_service,
    memory_service,
    subscription_service,
    transaction_service,
    user_preference_service,
    user_service,
    verification_service,
)


router = APIRouter()
logger = logging.getLogger(__name__)
settings = get_settings()
SHORT_TERM_ROUND_TRIGGER = 5
MESSAGES_PER_ROUND = 2
SHORT_TERM_TRIGGER_MESSAGE_COUNT = SHORT_TERM_ROUND_TRIGGER * MESSAGES_PER_ROUND


def _save_speech_audio(audio_base64: str, mime_type: str) -> tuple[str, str]:
    suffix = ".mp3" if mime_type in {"audio/mpeg", "audio/mp3"} else ".bin"
    filename = f"speech_{uuid4().hex}{suffix}"
    output_path = settings.generated_audio_dir / filename
    output_path.write_bytes(base64.b64decode(audio_base64))
    return str(output_path), f"/media/generated_audio/{filename}"


def _extract_user_code_from_query(query: str) -> Optional[str]:
    match = re.search(r"U\d{4,}", query, flags=re.IGNORECASE)
    return match.group(0).upper() if match else None


def _extract_email_from_query(query: str) -> Optional[str]:
    match = re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", query)
    return match.group(0) if match else None


def _extract_phone_from_query(query: str) -> Optional[str]:
    match = re.search(r"\b\d{10,11}\b", query)
    return match.group(0) if match else None


def _extract_account_last4(query: str) -> Optional[str]:
    match = re.search(r"(?:last\\s*4|ending in)\\D*(\\d{4})", query, flags=re.IGNORECASE)
    return match.group(1) if match else None


def _build_user_multimodal_payload(payload: AgentQueryRequest) -> Optional[dict]:
    if not payload.images:
        return None
    return {
        "images": [
            {
                "mime_type": image.mime_type,
                "image_url": image.image_url,
                "has_base64": bool(image.image_base64),
            }
            for image in payload.images
        ]
    }


def _build_assistant_multimodal_payload(result: dict) -> Optional[dict]:
    if not result.get("speech_download_url") and not result.get("speech_file_path"):
        return None
    return {
        "speech": {
            "speech_mime_type": result.get("speech_mime_type"),
            "speech_model": result.get("speech_model"),
            "speech_voice": result.get("speech_voice"),
            "speech_file_path": result.get("speech_file_path"),
            "speech_download_url": result.get("speech_download_url"),
        }
    }


def _validate_verification_token(token: Optional[str]) -> Optional[dict]:
    if not token:
        return None
    validation = verification_service.validate_verification_token(token)
    if not validation.get("verified"):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=validation["reason"])
    return validation["identity"]


def _build_retrieval_label(retrieval_sources: list[str]) -> str:
    sources = set(retrieval_sources)
    if {"keyword", "vector"}.issubset(sources):
        return "hybrid"
    if "keyword" in sources:
        return "keyword"
    if "vector" in sources:
        return "vector"
    return "recent"


def _resolve_user_from_agent_result(db: Session, query: str, result: dict):
    for tool_output in result.get("tool_outputs", []):
        tool_result = tool_output.get("result", {})
        user_data = tool_result.get("user")
        if isinstance(user_data, dict):
            user_id = user_data.get("id")
            if user_id is not None:
                user = user_service.get_user_by_id(db, user_id)
                if user is not None:
                    return user
            user_code = user_data.get("user_code")
            if user_code:
                user = user_service.get_user_by_code(db, user_code)
                if user is not None:
                    return user

    user_code = _extract_user_code_from_query(query)
    if user_code is not None:
        user = user_service.get_user_by_code(db, user_code)
        if user is not None:
            return user

    email = _extract_email_from_query(query)
    if email is not None:
        user = user_service.get_user_by_email(db, email)
        if user is not None:
            return user

    phone = _extract_phone_from_query(query)
    if phone is not None:
        user = user_service.get_user_by_phone(db, phone)
        if user is not None:
            return user
    return None


def _build_memory_context(db: Session, user, query: str) -> dict:
    if not memory_service.list_financial_events(db, user.id):
        memory_service.refresh_business_memory(db, user)
        db.refresh(user)
    short_term_memories = conversation_memory_service.list_recent_conversation_memories(
        db,
        user_id=user.id,
        limit=6,
    )
    user_profile = memory_service.get_user_profile(db, user.id)
    relevant_events = memory_service.get_relevant_financial_events(db, user.id, query, limit=5)
    return {
        "short_term_memories": [
            {
                "role": memory.role,
                "content": memory.content,
                "multimodal_payload": memory.multimodal_payload,
            }
            for memory in short_term_memories
        ],
        "user_profile": (
            {
                "profile_summary": user_profile.profile_summary,
                "stable_preferences": user_profile.stable_preferences,
                "preferred_topics": user_profile.preferred_topics,
            }
            if user_profile is not None
            else None
        ),
        "relevant_events": [
            {
                "event_time": event.event_time.isoformat(),
                "title": event.title,
                "summary": event.summary,
            }
            for event in relevant_events
        ],
    }


@router.get("/health", summary="Health check")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@router.post(
    "/auth/verify-identity",
    response_model=IdentityVerificationResponse,
    tags=["Users"],
    summary="Verify identity and issue a short-lived verification token",
)
def verify_identity(
    payload: IdentityVerificationRequest,
    db: Session = Depends(get_db),
) -> IdentityVerificationResponse:
    return IdentityVerificationResponse(**verification_service.verify_identity_and_issue_token(db, payload))


@router.post(
    "/agent/query",
    response_model=AgentQueryResponse,
    tags=["Agent"],
    summary="Run the finance agent",
    description=(
        "Primary multimodal finance assistant entrypoint. Accepts natural language, "
        "optional images, and optional speech output."
    ),
)
def agent_query(
    request: Request,
    payload: AgentQueryRequest,
    db: Session = Depends(get_db),
) -> AgentQueryResponse:
    try:
        llm_client = OpenAIClient()
        speech_client = OpenAITTSClient() if payload.enable_speech else None
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc))

    agent = FinanceAgent(db=db, llm_client=llm_client)
    verified_identity = _validate_verification_token(payload.verification_token)
    try:
        pre_resolved_user = (
            user_service.get_user_by_id(db, verified_identity["user_id"])
            if verified_identity is not None
            else _resolve_user_from_agent_result(db, payload.query, {"tool_outputs": []})
        )
        memory_context = (
            _build_memory_context(db, pre_resolved_user, payload.query)
            if pre_resolved_user is not None
            else None
        )
        result = agent.run(
            payload.query,
            images=[image.model_dump() for image in payload.images],
            debug_planner=payload.debug_planner,
            memory_context=memory_context,
            verified_identity=verified_identity,
        )
    except BadRequestError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    if payload.enable_speech and speech_client is not None:
        try:
            speech_result = speech_client.synthesize(
                result["answer"],
                voice=payload.speech_voice,
                audio_format=payload.speech_format,
            )
        except (BadRequestError, ValueError) as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
        speech_file_path, speech_download_url = _save_speech_audio(
            speech_result["audio_base64"],
            speech_result["mime_type"],
        )
        result.update(
            {
                "speech_mime_type": speech_result["mime_type"],
                "speech_model": speech_result["model"],
                "speech_voice": speech_result["voice"],
                "speech_file_path": speech_file_path,
                "speech_download_url": str(request.base_url).rstrip("/") + speech_download_url,
            }
        )

    user = _resolve_user_from_agent_result(db, payload.query, result)
    if user is not None:
        session_id = f"agent-{uuid4().hex}"
        conversation_memory_service.create_conversation_memory(
            db,
            ConversationMemoryCreate(
                user_id=user.id,
                session_id=session_id,
                role="user",
                content=payload.query,
                multimodal_payload=_build_user_multimodal_payload(payload),
            ),
        )
        conversation_memory_service.create_conversation_memory(
            db,
            ConversationMemoryCreate(
                user_id=user.id,
                session_id=session_id,
                role="assistant",
                content=result["answer"],
                multimodal_payload=_build_assistant_multimodal_payload(result),
            ),
        )
        short_term_count = conversation_memory_service.count_conversation_memories(db, user.id)
        if (
            short_term_count >= SHORT_TERM_TRIGGER_MESSAGE_COUNT
            and short_term_count % SHORT_TERM_TRIGGER_MESSAGE_COUNT == 0
        ):
            conversation_texts = memory_service.get_conversation_texts_for_extraction(
                db=db,
                user_id=user.id,
                limit=SHORT_TERM_TRIGGER_MESSAGE_COUNT,
            )
            memory_service.refresh_conversation_memory(db=db, user=user, conversation_texts=conversation_texts)
        logger.info(
            "agent_query completed user_id=%s tool_call_count=%s",
            user.id,
            len(result.get("tool_outputs", [])),
        )
    return AgentQueryResponse(**result)


@router.get(
    "/preferences",
    response_model=UserPreferenceRead,
    tags=["Preferences"],
    summary="Get user response preferences",
)
def get_user_preference(
    user_id: Optional[int] = Query(default=None),
    user_code: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
) -> UserPreferenceRead:
    if user_id is None and user_code is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="user_id or user_code is required")
    preference = (
        user_preference_service.get_user_preference_by_user_id(db, user_id)
        if user_id is not None
        else user_preference_service.get_user_preference_by_user_code(db, user_code or "")
    )
    if preference is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="user preference not found")
    return preference


@router.put(
    "/preferences",
    response_model=UserPreferenceRead,
    tags=["Preferences"],
    summary="Create or update user response preferences",
)
def upsert_user_preference(
    payload: UserPreferenceUpsert,
    db: Session = Depends(get_db),
) -> UserPreferenceRead:
    user = user_service.get_user_by_id(db, payload.user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="user not found")
    return user_preference_service.upsert_user_preference(db, payload)


@router.post(
    "/memory/conversations",
    response_model=ConversationMemoryRead,
    tags=["Memory"],
    summary="Create a short-term conversation memory",
)
def create_conversation_memory(
    payload: ConversationMemoryCreate,
    db: Session = Depends(get_db),
) -> ConversationMemoryRead:
    user = user_service.get_user_by_id(db, payload.user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="user not found")
    return conversation_memory_service.create_conversation_memory(db, payload)


@router.get(
    "/memory/conversations",
    response_model=list[ConversationMemoryRead],
    tags=["Memory"],
    summary="List short-term conversation memories",
)
def list_conversation_memories(
    user_id: int,
    session_id: Optional[str] = Query(default=None),
    limit: Optional[int] = Query(default=10),
    db: Session = Depends(get_db),
) -> list[ConversationMemoryRead]:
    user = user_service.get_user_by_id(db, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="user not found")
    return conversation_memory_service.list_conversation_memories(
        db,
        user_id=user_id,
        session_id=session_id,
        limit=limit,
    )


@router.post(
    "/memory/extract/business",
    response_model=BusinessMemoryExtractResponse,
    tags=["Memory"],
    summary="Extract long-term financial events from business data",
)
def extract_business_memory(
    payload: BusinessMemoryExtractRequest,
    db: Session = Depends(get_db),
) -> BusinessMemoryExtractResponse:
    user = memory_service.get_user(db, payload.user_id, payload.user_code)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="user not found")
    events = memory_service.refresh_business_memory(db=db, user=user)
    return BusinessMemoryExtractResponse(
        user_id=user.id,
        event_count=len(events),
        financial_events=events,
    )


@router.post(
    "/memory/extract/conversation",
    response_model=ConversationMemoryExtractResponse,
    tags=["Memory"],
    summary="Extract profile and financial events from conversation memory",
)
def extract_conversation_memory(
    payload: ConversationMemoryExtractRequest,
    db: Session = Depends(get_db),
) -> ConversationMemoryExtractResponse:
    user = user_service.get_user_by_id(db, payload.user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="user not found")
    conversation_texts = memory_service.get_conversation_texts_for_extraction(
        db=db,
        user_id=user.id,
        limit=payload.recent_limit,
    )
    events, profile = memory_service.refresh_conversation_memory(
        db=db,
        user=user,
        conversation_texts=conversation_texts,
    )
    return ConversationMemoryExtractResponse(
        user_id=user.id,
        event_count=len(events),
        profile_updated=True,
        financial_events=events,
        user_profile=profile,
    )


@router.get(
    "/memory/events",
    response_model=list[FinancialEventRead],
    tags=["Memory"],
    summary="List long-term financial events",
)
def list_financial_events(
    user_id: int,
    db: Session = Depends(get_db),
) -> list[FinancialEventRead]:
    user = user_service.get_user_by_id(db, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="user not found")
    return memory_service.list_financial_events(db, user_id)


@router.post(
    "/memory/search/events",
    response_model=FinancialEventSearchResponse,
    tags=["Memory"],
    summary="Hybrid search over long-term financial events",
)
def search_financial_events(
    payload: FinancialEventSearchRequest,
    db: Session = Depends(get_db),
) -> FinancialEventSearchResponse:
    user = memory_service.get_user(db, payload.user_id, payload.user_code)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="user not found")
    results = memory_service.search_financial_events(db=db, user_id=user.id, query=payload.query, top_n=payload.top_n)
    return FinancialEventSearchResponse(
        user_id=user.id,
        query=payload.query,
        top_n=payload.top_n,
        results=[
            FinancialEventSearchItem(
                **FinancialEventRead.model_validate(item["event"]).model_dump(),
                retrieval_score=item["retrieval_score"],
                retrieval_sources=item["retrieval_sources"],
                retrieval_label=_build_retrieval_label(item["retrieval_sources"]),
                matched_by_keyword="keyword" in item["retrieval_sources"],
                matched_by_vector="vector" in item["retrieval_sources"],
                keyword_score=item.get("keyword_score", 0.0),
                vector_score=item.get("vector_score", 0.0),
            )
            for item in results
        ],
    )


@router.get(
    "/memory/profile",
    response_model=UserProfileRead,
    tags=["Memory"],
    summary="Get the long-term user profile",
)
def get_user_profile(
    user_id: int,
    db: Session = Depends(get_db),
) -> UserProfileRead:
    user = user_service.get_user_by_id(db, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="user not found")
    profile = memory_service.get_user_profile(db, user_id)
    if profile is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="user profile not found")
    return profile


@router.post("/users", response_model=UserRead, status_code=status.HTTP_201_CREATED, tags=["Users"], summary="Create a user")
def create_user(payload: UserCreate, db: Session = Depends(get_db)) -> UserRead:
    if user_service.get_user_by_code(db, payload.user_code) is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="user_code already exists")
    return user_service.create_user(db, payload)


@router.get("/users", response_model=list[UserRead], tags=["Users"], summary="List users")
def list_users(db: Session = Depends(get_db)) -> list[UserRead]:
    return user_service.list_users(db)


@router.get("/users/{user_id}", response_model=UserRead, tags=["Users"], summary="Get a user by id")
def get_user(user_id: int, db: Session = Depends(get_db)) -> UserRead:
    user = user_service.get_user_by_id(db, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="user not found")
    return user


@router.put("/users/{user_id}", response_model=UserRead, tags=["Users"], summary="Update a user")
def update_user(user_id: int, payload: UserUpdate, db: Session = Depends(get_db)) -> UserRead:
    user = user_service.get_user_by_id(db, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="user not found")
    return user_service.update_user(db, user, payload)


@router.post(
    "/accounts",
    response_model=FinancialAccountRead,
    status_code=status.HTTP_201_CREATED,
    tags=["Accounts"],
    summary="Create a financial account",
)
def create_account(payload: FinancialAccountCreate, db: Session = Depends(get_db)) -> FinancialAccountRead:
    if not financial_account_service.user_exists(db, payload.user_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="user not found")
    if financial_account_service.get_account_by_code(db, payload.account_code) is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="account_code already exists")
    return financial_account_service.create_account(db, payload)


@router.get("/accounts", response_model=list[FinancialAccountRead], tags=["Accounts"], summary="List accounts")
def list_accounts(
    user_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
) -> list[FinancialAccountRead]:
    return financial_account_service.list_accounts(db, user_id=user_id)


@router.get("/accounts/{account_id}", response_model=FinancialAccountRead, tags=["Accounts"], summary="Get an account")
def get_account(account_id: int, db: Session = Depends(get_db)) -> FinancialAccountRead:
    account = financial_account_service.get_account_by_id(db, account_id)
    if account is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="account not found")
    return account


@router.put("/accounts/{account_id}", response_model=FinancialAccountRead, tags=["Accounts"], summary="Update an account")
def update_account(
    account_id: int,
    payload: FinancialAccountUpdate,
    db: Session = Depends(get_db),
) -> FinancialAccountRead:
    account = financial_account_service.get_account_by_id(db, account_id)
    if account is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="account not found")
    return financial_account_service.update_account(db, account, payload)


@router.post(
    "/transactions",
    response_model=TransactionRead,
    status_code=status.HTTP_201_CREATED,
    tags=["Transactions"],
    summary="Create a transaction",
)
def create_transaction(payload: TransactionCreate, db: Session = Depends(get_db)) -> TransactionRead:
    if not transaction_service.user_exists(db, payload.user_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="user not found")
    if financial_account_service.get_account_by_id(db, payload.account_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="account not found")
    return transaction_service.create_transaction(db, payload)


@router.get("/transactions", response_model=list[TransactionRead], tags=["Transactions"], summary="List transactions")
def list_transactions(
    user_id: Optional[int] = Query(default=None),
    account_id: Optional[int] = Query(default=None),
    category: Optional[str] = Query(default=None),
    direction: Optional[str] = Query(default=None),
    start_date: Optional[datetime | date] = Query(default=None),
    end_date: Optional[datetime | date] = Query(default=None),
    limit: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
) -> list[TransactionRead]:
    return transaction_service.list_transactions(
        db,
        user_id=user_id,
        account_id=account_id,
        category=category,
        direction=direction,
        start_date=start_date,
        end_date=end_date,
        limit=limit,
    )


@router.get("/transactions/{transaction_id}", response_model=TransactionRead, tags=["Transactions"], summary="Get a transaction")
def get_transaction(transaction_id: int, db: Session = Depends(get_db)) -> TransactionRead:
    transaction = transaction_service.get_transaction_by_id(db, transaction_id)
    if transaction is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="transaction not found")
    return transaction


@router.put("/transactions/{transaction_id}", response_model=TransactionRead, tags=["Transactions"], summary="Update a transaction")
def update_transaction(
    transaction_id: int,
    payload: TransactionUpdate,
    db: Session = Depends(get_db),
) -> TransactionRead:
    transaction = transaction_service.get_transaction_by_id(db, transaction_id)
    if transaction is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="transaction not found")
    return transaction_service.update_transaction(db, transaction, payload)


@router.post(
    "/subscriptions",
    response_model=SubscriptionRead,
    status_code=status.HTTP_201_CREATED,
    tags=["Subscriptions"],
    summary="Create a subscription",
)
def create_subscription(payload: SubscriptionCreate, db: Session = Depends(get_db)) -> SubscriptionRead:
    if not subscription_service.user_exists(db, payload.user_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="user not found")
    return subscription_service.create_subscription(db, payload)


@router.get("/subscriptions", response_model=list[SubscriptionRead], tags=["Subscriptions"], summary="List subscriptions")
def list_subscriptions(
    user_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
) -> list[SubscriptionRead]:
    return subscription_service.list_subscriptions(db, user_id=user_id)


@router.get("/subscriptions/{subscription_id}", response_model=SubscriptionRead, tags=["Subscriptions"], summary="Get a subscription")
def get_subscription(subscription_id: int, db: Session = Depends(get_db)) -> SubscriptionRead:
    subscription = subscription_service.get_subscription_by_id(db, subscription_id)
    if subscription is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="subscription not found")
    return subscription


@router.put("/subscriptions/{subscription_id}", response_model=SubscriptionRead, tags=["Subscriptions"], summary="Update a subscription")
def update_subscription(
    subscription_id: int,
    payload: SubscriptionUpdate,
    db: Session = Depends(get_db),
) -> SubscriptionRead:
    subscription = subscription_service.get_subscription_by_id(db, subscription_id)
    if subscription is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="subscription not found")
    return subscription_service.update_subscription(db, subscription, payload)

