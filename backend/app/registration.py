from typing import Annotated, Literal
from uuid import UUID

from argon2 import PasswordHasher
from fastapi import APIRouter, Depends, HTTPException
from psycopg.errors import UniqueViolation
from pydantic import BaseModel, ConfigDict, EmailStr, Field, SecretStr
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_session
from app.users import User

router = APIRouter()
hasher = PasswordHasher()


class RegistrationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: EmailStr
    password: Annotated[SecretStr, Field(min_length=15, max_length=128)]


class RegisteredUser(BaseModel):
    id: UUID
    email: str
    role: Literal["user"]


class EmailAlreadyRegistered(Exception):
    pass


def register(request: RegistrationRequest, session: Session) -> RegisteredUser:
    user = User(
        email_key=request.email.lower(),
        password_hash=hasher.hash(request.password.get_secret_value()),
    )
    try:
        with session.begin():
            session.add(user)
            session.flush()
            result = RegisteredUser(id=user.id, email=user.email_key, role=user.role)
    except IntegrityError as exc:
        if (
            isinstance(exc.orig, UniqueViolation)
            and exc.orig.diag.constraint_name == "uq_users_email_key"
        ):
            raise EmailAlreadyRegistered from None
        raise
    return result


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
