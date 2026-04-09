from __future__ import annotations

from typing import Optional

try:
    from mcp.server.fastmcp import FastMCP
except ImportError as exc:  # pragma: no cover
    raise RuntimeError(
        "The MCP server requires the `mcp` package and Python 3.10+."
    ) from exc

from app.db.session import SessionLocal
from app.services import mcp_tool_service


mcp = FastMCP("finance-assistant-mcp-server")


@mcp.tool()
def verify_user_identity(
    user_code: str,
    email: Optional[str] = None,
    phone: Optional[str] = None,
    account_last4: Optional[str] = None,
) -> dict:
    db = SessionLocal()
    try:
        return mcp_tool_service.verify_user_identity(
            db,
            user_code=user_code,
            email=email,
            phone=phone,
            account_last4=account_last4,
        )
    finally:
        db.close()


@mcp.tool()
def get_account_overview(
    user_id: Optional[int] = None,
    user_code: Optional[str] = None,
) -> dict:
    db = SessionLocal()
    try:
        return mcp_tool_service.get_account_overview(db, user_id=user_id, user_code=user_code)
    finally:
        db.close()


@mcp.tool()
def get_recent_transactions(
    user_id: Optional[int] = None,
    user_code: Optional[str] = None,
    account_id: Optional[int] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    category: Optional[str] = None,
    limit: Optional[int] = None,
) -> dict:
    db = SessionLocal()
    try:
        return mcp_tool_service.get_recent_transactions(
            db,
            user_id=user_id,
            user_code=user_code,
            account_id=account_id,
            start_date=start_date,
            end_date=end_date,
            category=category,
            limit=limit,
        )
    finally:
        db.close()


@mcp.tool()
def get_monthly_spending_summary(
    user_id: Optional[int] = None,
    user_code: Optional[str] = None,
    month: Optional[str] = None,
    category: Optional[str] = None,
) -> dict:
    db = SessionLocal()
    try:
        return mcp_tool_service.get_monthly_spending_summary(
            db,
            user_id=user_id,
            user_code=user_code,
            month=month,
            category=category,
        )
    finally:
        db.close()


@mcp.tool()
def detect_recurring_subscriptions(
    user_id: Optional[int] = None,
    user_code: Optional[str] = None,
) -> dict:
    db = SessionLocal()
    try:
        return mcp_tool_service.detect_recurring_subscriptions(
            db,
            user_id=user_id,
            user_code=user_code,
        )
    finally:
        db.close()


@mcp.tool()
def get_upcoming_bills(
    user_id: Optional[int] = None,
    user_code: Optional[str] = None,
    days: int = 30,
) -> dict:
    db = SessionLocal()
    try:
        return mcp_tool_service.get_upcoming_bills(
            db,
            user_id=user_id,
            user_code=user_code,
            days=days,
        )
    finally:
        db.close()


@mcp.tool()
def search_financial_events(
    query: str,
    user_id: Optional[int] = None,
    user_code: Optional[str] = None,
    top_n: int = 5,
) -> dict:
    db = SessionLocal()
    try:
        return mcp_tool_service.search_financial_events(
            db,
            query=query,
            user_id=user_id,
            user_code=user_code,
            top_n=top_n,
        )
    finally:
        db.close()


if __name__ == "__main__":
    mcp.run()
