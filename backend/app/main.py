import os
from typing import Annotated

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import AnyHttpUrl
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.bookings import router as bookings_router
from app.config import DatabaseTarget, active_target, jwt_settings, load_settings
from app.database import get_session
from app.events import router as events_router
from app.login import router as login_router
from app.registration import router as registration_router
from app.tickets import router as tickets_router


async def validation_error(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    # Validation details can contain the submitted password or entire request body.
    return JSONResponse(status_code=422, content={"detail": "Invalid request"})


def health(session: Annotated[Session, Depends(get_session)]) -> JSONResponse:
    try:
        session.execute(text("SELECT 1 FROM users, events, bookings, tickets LIMIT 0"))
    except SQLAlchemyError:
        return JSONResponse(status_code=503, content={"status": "unavailable"})
    return JSONResponse(content={"status": "ok"})


def create_app() -> FastAPI:
    production = active_target() == DatabaseTarget.PRODUCTION
    origin = os.getenv("FRONTEND_ORIGIN")
    if production:
        load_settings(DatabaseTarget.PRODUCTION)
        jwt_settings()
        if not origin:
            raise ValueError("Set FRONTEND_ORIGIN")
    api = FastAPI()
    if origin:
        url = AnyHttpUrl(origin)
        if (
            url.scheme != "https"
            or url.username
            or url.password
            or url.path != "/"
            or url.query
            or url.fragment
            or "*" in origin
        ):
            raise ValueError("Expected one HTTPS frontend origin")
        api.add_middleware(
            CORSMiddleware,
            allow_origins=[str(url).rstrip("/")],
            allow_methods=["GET", "POST", "PUT", "DELETE"],
            allow_headers=["Authorization", "Content-Type"],
            expose_headers=["X-Account-Role"],
        )
    for router in (
        registration_router,
        login_router,
        events_router,
        bookings_router,
        tickets_router,
    ):
        api.include_router(router)
    api.add_exception_handler(RequestValidationError, validation_error)
    api.add_api_route("/health", health, methods=["GET"])
    return api


app = create_app()
