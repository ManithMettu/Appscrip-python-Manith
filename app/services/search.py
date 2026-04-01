from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from typing import Any, List, Optional

try:
    # Newer package name (preferred).
    from ddgs import DDGS  # type: ignore
except Exception:  # pragma: no cover
    # Backward compatibility.
    from duckduckgo_search import DDGS  # type: ignore


logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class MarketFinding:
    title: str
    summary: str
    url: Optional[str] = None


class ExternalAPIError(Exception):
    pass


def _truncate(text: str, max_len: int = 420) -> str:
    text = (text or "").strip()
    if len(text) <= max_len:
        return text
    return text[: max_len - 1].rstrip() + "…"


def _search_sector_sync(sector: str, max_results: int) -> List[MarketFinding]:
    """
    Synchronous implementation executed in a worker thread from async code.
    """
    # India-focused query; intentionally includes "India" and common sources keywords.
    query = (
        f"{sector} India market news opportunities risks 2025 OR 2024 "
        f"policy regulation exports imports"
    )

    findings: List[MarketFinding] = []
    with DDGS() as ddgs:
        # ddgs.text returns a stream of result dicts with title/href/body (implementation varies).
        for r in ddgs.text(query, max_results=max_results):
            title = str(r.get("title") or "").strip()
            body = str(r.get("body") or "").strip()
            href = r.get("href") or r.get("url") or None
            href = str(href).strip() if href else None

            if not title and not body:
                continue

            findings.append(
                MarketFinding(
                    title=title[:200] if title else "Untitled",
                    summary=_truncate(body, 420),
                    url=href,
                )
            )

    return findings


async def fetch_sector_market_data(sector: str, max_results: int = 10) -> List[MarketFinding]:
    """
    Fetch recent sector-related headlines/snippets from DuckDuckGo.
    """
    if max_results < 1 or max_results > 20:
        max_results = 10

    try:
        findings = await asyncio.to_thread(_search_sector_sync, sector, max_results)
        if not findings:
            raise ExternalAPIError(
                "DuckDuckGo returned no results (or outbound network is blocked)."
            )
        logger.info("DuckDuckGo returned %d findings for sector=%s", len(findings), sector)
        return findings
    except ExternalAPIError:
        raise
    except Exception as e:
        # Preserve the upstream reason (common: blocked outbound tunnel).
        logger.exception("DuckDuckGo search failed: %s", e)
        raise ExternalAPIError(f"Failed to fetch sector data from DuckDuckGo: {e}") from e

