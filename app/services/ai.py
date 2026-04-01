from __future__ import annotations

import asyncio
import json
import logging
import os
from typing import List

from groq import Groq

from app.services.search import MarketFinding


logger = logging.getLogger(__name__)


class LLMError(Exception):
    pass


def _build_prompt(sector: str, findings: List[MarketFinding]) -> str:
    payload = [
        {"title": f.title, "summary": f.summary, "url": f.url} for f in findings
    ]

    return f"""
You are an expert in sector analysis and trade opportunity research for India.
Use the provided evidence snippets as your grounding. Do not invent specific citations.

Return ONLY valid markdown with the exact section headers below.

# Sector Analysis: {sector}

## Market Trends

## Opportunities

## Risks

## Conclusion

Guidelines:
- Keep each section clear and scannable.
- Opportunities should include potential trade/business angles (e.g., imports/exports, supply chain, regulation-driven shifts).
- Risks should include regulatory, demand/supply, pricing, and operational risks.
- Where useful, mention that evidence is based on the provided search snippets.

Evidence snippets (DuckDuckGo search results):
{json.dumps(payload, ensure_ascii=False, indent=2)}
""".strip()


def _generate_markdown_sync(sector: str, findings: List[MarketFinding]) -> str:
    api_key = os.getenv("GROQ_API_KEY", "")
    model_name = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

    if not api_key:
        raise LLMError("GROQ_API_KEY is not configured on the server.")

    client = Groq(api_key=api_key)
    prompt = _build_prompt(sector, findings)

    try:
        response = client.chat.completions.create(
            model=model_name,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.35,
            max_tokens=1024,
        )
    except Exception as e:
        raise LLMError(f"Groq API call failed: {e}") from e

    text = response.choices[0].message.content or ""
    return text.strip()


async def generate_sector_report(sector: str, findings: List[MarketFinding]) -> str:
    """
    Use Groq to generate a structured markdown report.
    """
    try:
        markdown = await asyncio.to_thread(_generate_markdown_sync, sector, findings)
        if not markdown:
            raise LLMError("Groq returned an empty response.")
        logger.info("Groq generated report for sector=%s", sector)
        return markdown
    except LLMError:
        raise
    except Exception as e:
        logger.exception("Groq request failed: %s", e)
        raise LLMError("Failed to generate sector analysis using Groq.") from e
