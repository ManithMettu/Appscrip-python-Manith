from __future__ import annotations

import logging
import os
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import PlainTextResponse
from pydantic import ValidationError

from app.core.cache import TTLCache
from app.core.rate_limit import InMemoryRateLimiter, RateLimitExceeded
from app.core.security import AuthenticatedSession, get_authenticated_session
from app.core.session import InMemorySessionStore
from app.models.request import SectorRequest
from app.services.ai import LLMError, generate_sector_report
from app.services.report import build_markdown_report
from app.services.search import ExternalAPIError, fetch_sector_market_data


logger = logging.getLogger(__name__)

router = APIRouter()


def _session_store_dep(request: Request) -> InMemorySessionStore:
    return request.app.state.session_store


def _rate_limiter_dep(request: Request) -> InMemoryRateLimiter:
    return request.app.state.rate_limiter


def _report_cache_dep(request: Request) -> TTLCache[str]:
    return request.app.state.report_cache


@router.get(
    "/analyze/{sector}",
    response_class=PlainTextResponse,
    responses={
        200: {"content": {"text/markdown": {}}},
        400: {"description": "Invalid input"},
        401: {"description": "Unauthorized"},
        429: {"description": "Rate limit exceeded"},
        502: {"description": "External API failure"},
    },
)
async def analyze_sector(
    sector: str,
    auth: AuthenticatedSession = Depends(get_authenticated_session),
    session_store: InMemorySessionStore = Depends(_session_store_dep),
    rate_limiter: InMemoryRateLimiter = Depends(_rate_limiter_dep),
    report_cache: TTLCache[str] = Depends(_report_cache_dep),
) -> Any:
    """
    important :
    paste the access token in the right top corner lock icon to access the endpoint
    next, you can call the endpoint with a sector name, for example: /analyze/technology
    Analyze a sector and return a structured markdown report.
    """
    session_id = auth.session_id

    # 1) Input validation (including sanitization).
    try:
        sector_req = SectorRequest(sector=sector)
    except ValidationError as e:
        # Avoid leaking internal validation details; provide a single user-friendly error.
        msg = e.errors()[0].get("msg") if e.errors() else "Invalid sector input."
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=msg)

    # 2) Rate limit before expensive calls.
    try:
        await rate_limiter.check(session_id)
    except RateLimitExceeded as e:
        headers = {"Retry-After": str(int(e.retry_after_seconds))}
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Rate limit exceeded. Retry after ~{int(e.retry_after_seconds)} seconds.",
            headers=headers,
        )

    # 3) Session tracking (in-memory).
    await session_store.touch(session_id)

    # 3.5) Fast path: cached report by sector.
    cache_key = sector_req.sector
    cached = await report_cache.get(cache_key)
    if cached:
        return cached

    # 4) Collect data (external).
    try:
        search_timeout = float(os.getenv("SEARCH_TIMEOUT_SECONDS", "8"))
        # Keep results small to reduce latency.
        findings = await __import__("asyncio").wait_for(
            fetch_sector_market_data(sector_req.sector, max_results=5),
            timeout=search_timeout,
        )
    except ExternalAPIError as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(e),
        )
    except __import__("asyncio").TimeoutError:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Sector search timed out. Try again later.",
        )
    except Exception:
        logger.exception("Unexpected failure during sector search.")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to fetch sector data.",
        )

    # 5) Analyze data with Gemini.
    try:
        ai_timeout = float(os.getenv("AI_TIMEOUT_SECONDS", "18"))
        llm_markdown = await __import__("asyncio").wait_for(
            generate_sector_report(sector_req.sector, findings),
            timeout=ai_timeout,
        )
        report_md = build_markdown_report(sector_req.sector, llm_markdown, findings)
        await report_cache.set(cache_key, report_md)
        return report_md
    except LLMError as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(e),
        )
    except __import__("asyncio").TimeoutError:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="AI analysis timed out. Try again later.",
        )
    except Exception:
        logger.exception("Unexpected failure during Gemini analysis.")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to generate sector analysis.",
        )

