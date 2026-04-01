from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI

from app.core.cache import TTLCache
from app.core.rate_limit import InMemoryRateLimiter
from app.core.session import InMemorySessionStore
from app.routes.analyze import router as analyze_router
from app.routes.auth import router as auth_router


def _configure_logging() -> None:
    # Keep logging simple and production-friendly.
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s - %(message)s",
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Load environment variables from .env, if present.
    load_dotenv()
    _configure_logging()
    app.state.session_store = InMemorySessionStore()
    app.state.rate_limiter = InMemoryRateLimiter()
    # Cache markdown reports per sector for faster repeated queries.
    app.state.report_cache = TTLCache[str](ttl_seconds=600)
    yield


app = FastAPI(
    title="Python Assignment - Appscrip",
    version="1.0.0",
    lifespan=lifespan,
    # Enable Swagger UI and OpenAPI schema
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)
@app.get("/")
async def root():
    return {"message": "Navigate to /docs to see the APIs"}


app.include_router(auth_router)
app.include_router(analyze_router)

