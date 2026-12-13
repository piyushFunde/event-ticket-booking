from datetime import UTC, datetime, timedelta
from secrets import token_urlsafe
from typing import Annotated, Literal
from uuid import UUID

import jwt
from argon2.exceptions import VerifyMismatchError
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, ConfigDict, EmailStr, SecretStr
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import JwtSettings, jwt_settings
from app.credentials import email_key, hasher
from app.database import get_session
from app.users import User

router = APIRouter()
# Spend one password verification even when the lookup misses.
_DUMMY_HASH = hasher.hash(token_urlsafe(32))


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: EmailStr
    password: SecretStr


class LoginResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"


def authenticate(request: LoginRequest, session: Session) -> User | None:
    user = session.scalar(
        select(User).where(User.email_key == email_key(request.email))
    )
    try:
        hasher.verify(
            user.password_hash if user else _DUMMY_HASH,
            request.password.get_secret_value(),
        )
    except VerifyMismatchError:
        return None
    return user


def access_token(user_id: UUID, role: str, settings: JwtSettings) -> str:
    now = datetime.now(UTC)
    return jwt.encode(
        {
            "sub": str(user_id),
            "role": role,
            "iat": now,
            "exp": now + timedelta(minutes=15),
        },
        bytes.fromhex(settings.signing_secret.get_secret_value()),
        algorithm="HS256",
    )


@router.post("/api/auth/login")
def login(
    request: LoginRequest,
    response: Response,
    session: Annotated[Session, Depends(get_session)],
    settings: Annotated[JwtSettings, Depends(jwt_settings)],
) -> LoginResponse:
    user = authenticate(request, session)
    if user is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    response.headers["X-Account-Role"] = user.role
    return LoginResponse(access_token=access_token(user.id, user.role, settings))
