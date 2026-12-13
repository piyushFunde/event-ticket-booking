from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.bookings import router as bookings_router
from app.events import router as events_router
from app.login import router as login_router
from app.registration import router as registration_router
from app.tickets import router as tickets_router

app = FastAPI()
app.include_router(registration_router)
app.include_router(login_router)
app.include_router(events_router)
app.include_router(bookings_router)
app.include_router(tickets_router)


@app.exception_handler(RequestValidationError)
async def validation_error(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    # Validation details can contain the submitted password or entire request body.
    return JSONResponse(status_code=422, content={"detail": "Invalid request"})
