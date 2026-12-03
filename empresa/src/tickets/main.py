from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from config import config
from repository.factory import create_repository
from repository.postgres.database import (
    create_database_engine,
    create_session_factory,
)
from tickets.router import router
from tickets.ui import router as ui_router


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    engine = None
    if config.repository_provider == "postgres":
        if not config.database_url:
            raise RuntimeError("DATABASE_URL is required")
        if not config.database_url.startswith("postgresql+asyncpg://"):
            raise RuntimeError("DATABASE_URL must use postgresql+asyncpg://")
        engine = create_database_engine(config.database_url)
        app.state.session_factory = create_session_factory(engine)
    if config.repository_provider == "memory":
        app.state.ticket_repository = create_repository(config)
    try:
        yield
    finally:
        if engine is not None:
            await engine.dispose()


app = FastAPI(
    title=config.app_name,
    version=config.app_version,
    lifespan=lifespan,
)
app.include_router(router)
app.include_router(router, prefix="/v1")
app.include_router(ui_router)


@app.middleware("http")
async def request_correlation_middleware(
    request: Request,
    call_next: Callable,
):
    request_id = request.headers.get("X-Request-ID", str(uuid4()))
    request.state.request_id = request_id
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    return response


@app.exception_handler(HTTPException)
async def http_exception_handler(
    request: Request,
    exc: HTTPException,
) -> JSONResponse:
    codes = {
        400: "BAD_REQUEST",
        401: "UNAUTHORIZED",
        403: "FORBIDDEN",
        404: "NOT_FOUND",
        409: "CONFLICT",
        429: "TOO_MANY_REQUESTS",
        503: "SERVICE_UNAVAILABLE",
    }
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "code": codes.get(exc.status_code, "HTTP_ERROR"),
            "message": str(exc.detail),
            "request_id": getattr(request.state, "request_id", None),
        },
        headers=exc.headers,
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    del exc
    return JSONResponse(
        status_code=422,
        content={
            "code": "VALIDATION_ERROR",
            "message": "Invalid request",
            "request_id": getattr(request.state, "request_id", None),
        },
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    del exc
    return JSONResponse(
        status_code=500,
        content={
            "code": "INTERNAL_SERVER_ERROR",
            "message": "Internal server error",
            "request_id": getattr(request.state, "request_id", None),
        },
    )
