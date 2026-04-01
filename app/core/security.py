from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any, Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt


@dataclass(frozen=True)
class AuthenticatedSession:
    session_id: str
    claims: dict[str, Any]


_bearer_scheme = HTTPBearer(auto_error=False)


def _parse_bearer_token(credentials: Optional[HTTPAuthorizationCredentials]) -> str:
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing Authorization header.",
        )

    if credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization header must be a Bearer token.",
        )

    token = (credentials.credentials or "").strip()
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Bearer token is empty.",
        )
    return token


def _extract_session_id(claims: dict[str, Any]) -> Optional[str]:
    sid = claims.get("sid")
    if isinstance(sid, str) and sid.strip():
        return sid.strip()
    sub = claims.get("sub")
    if isinstance(sub, str) and sub.strip():
        return sub.strip()
    return None


def get_authenticated_session(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer_scheme),
) -> AuthenticatedSession:
    # Read from environment at request time, so .env loaded during startup is honored.
    jwt_secret = os.getenv("JWT_SECRET", "")
    jwt_algorithm = os.getenv("JWT_ALGORITHM", "HS256")

    if not jwt_secret:
        # Treat misconfiguration as server error.
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="JWT_SECRET is not configured on the server.",
        )

    token = _parse_bearer_token(credentials)
    try:
        claims = jwt.decode(token, jwt_secret, algorithms=[jwt_algorithm])
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired JWT token.",
        )

    session_id = _extract_session_id(claims)
    if not session_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="JWT token is missing a valid 'sid' or 'sub' claim.",
        )

    return AuthenticatedSession(session_id=session_id, claims=claims)


def auth_dependency() -> Any:
    """
    A small helper to make dependency injection explicit in routes.
    """
    return Depends(get_authenticated_session)

