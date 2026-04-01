from __future__ import annotations

import re

from pydantic import BaseModel, Field
from pydantic import field_validator


_SECTOR_SANITIZE_WHITESPACE = re.compile(r"\s+")
_SECTOR_ALLOWED_CHARS = re.compile(r"[^a-z0-9\s&/\-]+")


def sanitize_sector_name(raw: str) -> str:
    """
    Sanitize the incoming sector string to reduce injection risk and ensure stable prompting.
    """
    if raw is None:
        raise ValueError("Sector is required")

    cleaned = raw.strip().lower()
    cleaned = cleaned.replace("_", " ")
    cleaned = _SECTOR_SANITIZE_WHITESPACE.sub(" ", cleaned)
    cleaned = _SECTOR_ALLOWED_CHARS.sub("", cleaned)

    cleaned = cleaned.strip()
    if not cleaned:
        raise ValueError("Sector must contain valid characters")
    if len(cleaned) < 2 or len(cleaned) > 60:
        raise ValueError("Sector length must be between 2 and 60 characters")

    # Must contain at least one letter/number to avoid prompt noise.
    if not re.search(r"[a-z0-9]", cleaned):
        raise ValueError("Sector must contain alphanumeric characters")

    return cleaned


class SectorRequest(BaseModel):
    sector: str = Field(..., description="Sector name (sanitized).")

    @field_validator("sector")
    @classmethod
    def _validate_sector(cls, v: str) -> str:
        return sanitize_sector_name(v)


class AnalyzeResponse(BaseModel):
    # Returned as plain markdown text by the API. This model is used internally for type clarity.
    markdown: str

