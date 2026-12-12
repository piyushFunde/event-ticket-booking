import re
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from psycopg.errors import UniqueViolation
from pydantic import BaseModel, ConfigDict, EmailStr, Field, SecretStr, field_validator
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.credentials import email_key, hasher
from app.database import get_session
from app.users import User

router = APIRouter()


class RegistrationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: EmailStr
    password: Annotated[SecretStr, Field(min_length=8, max_length=128)]

    @field_validator("password")
    @classmethod
    def password_complexity(cls, v: SecretStr) -> SecretStr:
        p = v.get_secret_value()
        if not re.search(r"[A-Z]", p):
            raise ValueError("Password must contain an uppercase letter")
        if not re.search(r"[a-z]", p):
            raise ValueError("Password must contain a lowercase letter")
        if not re.search(r"[0-9]", p):
            raise ValueError("Password must contain a digit")
        if not re.search(r"[^A-Za-z0-9]", p):
            raise ValueError("Password must contain a special character")
        return v


class RegisteredUser(BaseModel):
    id: UUID
    email: str
    role: Literal["user"]


class EmailAlreadyRegistered(Exception):
    pass


def create_account(
    request: RegistrationRequest, session: Session, *, role: Literal["user", "admin"]
) -> UUID:
    user = User(
        email_key=email_key(request.email),
        password_hash=hasher.hash(request.password.get_secret_value()),
        role=role,
    )
    try:
        with session.begin():
            session.add(user)
            session.flush()
            user_id = user.id
    except IntegrityError as exc:
        if (
            isinstance(exc.orig, UniqueViolation)
            and exc.orig.diag.constraint_name == "uq_users_email_key"
        ):
            raise EmailAlreadyRegistered from None
        raise
    return user_id


def register(request: RegistrationRequest, session: Session) -> RegisteredUser:
    user_id = create_account(request, session, role="user")
    return RegisteredUser(id=user_id, email=email_key(request.email), role="user")


@router.post("/api/auth/register", status_code=201)
def register_visitor(
    request: RegistrationRequest, session: Annotated[Session, Depends(get_session)]
) -> RegisteredUser:
    try:
        return register(request, session)
    except EmailAlreadyRegistered:
        raise HTTPException(
            status_code=409, detail="Email already registered"
        ) from None
