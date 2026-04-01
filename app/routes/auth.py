from __future__ import annotations

import os
import time
from typing import Optional

from fastapi import APIRouter, HTTPException, status
from jose import jwt
from pydantic import BaseModel


router = APIRouter(prefix="/auth", tags=["auth"])


class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


@router.post("/login", response_model=LoginResponse, summary="Issue JWT for analysis API")
async def login(body: LoginRequest) -> LoginResponse:
    """
    Simple login to obtain a JWT.

    Credentials are configured via environment variables:
    - AUTH_DEMO_USERNAME (default: demo)
    - AUTH_DEMO_PASSWORD (default: demo123)
    """
    configured_username: Optional[str] = os.getenv("AUTH_DEMO_USERNAME", "demo")
    configured_password: Optional[str] = os.getenv("AUTH_DEMO_PASSWORD", "demo123")

    if body.username != configured_username or body.password != configured_password:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password.",
        )

    jwt_secret = os.getenv("JWT_SECRET", "")
    jwt_algorithm = os.getenv("JWT_ALGORITHM", "HS256")
    if not jwt_secret:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="JWT_SECRET is not configured on the server.",
        )

    now = int(time.time())
    payload = {
        "sub": body.username,
        "sid": f"session-{body.username}-{now}",
        "iat": now,
    }

    token = jwt.encode(payload, jwt_secret, algorithm=jwt_algorithm)
    return LoginResponse(access_token=token)

