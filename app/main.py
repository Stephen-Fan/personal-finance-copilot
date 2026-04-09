from __future__ import annotations

import logging
from uuid import uuid4
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api.routes import router
from app.core.logging import configure_logging
from app.core.request_context import set_request_id
from app.core.settings import get_settings
from app.db.init_db import init_db


settings = get_settings()
configure_logging()
logger = logging.getLogger(__name__)

openapi_tags = [
    {"name": "Agent", "description": "Finance agent orchestration endpoints."},
    {"name": "Users", "description": "User profile and identity resources."},
    {"name": "Accounts", "description": "Financial account resources."},
    {"name": "Transactions", "description": "Transaction search and summary APIs."},
    {"name": "Subscriptions", "description": "Recurring subscription resources."},
    {"name": "Preferences", "description": "User response preference resources."},
    {"name": "Memory", "description": "Short-term memory and long-term retrieval APIs."},
]


@asynccontextmanager
async def lifespan(_: FastAPI):
    if settings.auto_init_db:
        init_db()
        logger.info("database initialized")
    yield


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description=(
        "A personal finance assistant backend with tool orchestration, memory, "
        "hybrid retrieval, multimodal input, and optional OpenAI TTS."
    ),
    openapi_tags=openapi_tags,
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.mount("/media", StaticFiles(directory=settings.media_dir), name="media")
app.include_router(router, prefix=settings.api_prefix)


@app.middleware("http")
async def add_request_id(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID") or uuid4().hex[:12]
    set_request_id(request_id)
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    return response


@app.get("/", include_in_schema=False, response_model=None)
def root():
    index_path = settings.frontend_dist_dir / "index.html"
    if index_path.exists():
        return FileResponse(index_path)
    return JSONResponse(
        {
            "name": settings.app_name,
            "docs": "/docs",
            "api_prefix": settings.api_prefix,
        }
    )


frontend_assets_dir = settings.frontend_dist_dir / "assets"
if frontend_assets_dir.exists():
    app.mount("/assets", StaticFiles(directory=frontend_assets_dir), name="assets")
