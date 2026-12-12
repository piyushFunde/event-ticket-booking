from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.registration import router

app = FastAPI()
app.include_router(router)


@app.exception_handler(RequestValidationError)
async def validation_error(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    # Validation details can contain the submitted password or entire request body.
    return JSONResponse(status_code=422, content={"detail": "Invalid request"})
