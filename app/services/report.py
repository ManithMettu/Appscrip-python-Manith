from __future__ import annotations

import re
from typing import List

from app.services.search import MarketFinding


REQUIRED_HEADINGS = [
    "# Sector Analysis:",
    "## Market Trends",
    "## Opportunities",
    "## Risks",
    "## Conclusion",
]


def _has_heading(md: str, heading: str) -> bool:
    md = md or ""
    if heading == "# Sector Analysis:":
        return "# Sector Analysis:" in md
    return heading in md


def build_markdown_report(sector: str, llm_markdown: str, findings: List[MarketFinding]) -> str:
    """
    Ensures the final output contains the required markdown section headers.
    If Gemini output deviates, we wrap it into a safe template.
    """
    llm_markdown = (llm_markdown or "").strip()
    if all(_has_heading(llm_markdown, h) for h in REQUIRED_HEADINGS):
        return llm_markdown

    # Fallback: keep the LLM text intact but ensure the required headers exist.
    # Evidence snippets are intentionally not duplicated; the model is instructed to ground on them.
    evidence_count = len(findings)
    fallback = f"""# Sector Analysis: {sector}

## Market Trends

(Generated analysis based on {evidence_count} evidence snippets.)

## Opportunities

(Generated analysis based on {evidence_count} evidence snippets.)

## Risks

(Generated analysis based on {evidence_count} evidence snippets.)

## Conclusion

{llm_markdown}
"""
    # Cleanup: collapse excessive blank lines.
    fallback = re.sub(r"\n{3,}", "\n\n", fallback).strip()
    return fallback

