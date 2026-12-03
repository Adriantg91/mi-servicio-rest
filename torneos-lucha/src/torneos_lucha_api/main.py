"""Composition root for the tournament REST API."""

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from torneos_lucha_api.torneos.exceptions import (
    DomainConflict,
    NotFoundError,
    UseCaseNotImplemented,
)
from torneos_lucha_api.torneos.router import router as tournaments_router

app = FastAPI(
    title="Torneos de lucha API",
    description="Scaffold para torneos de jiu jitsu y judo.",
    version="0.1.0",
)
static_directory = Path(__file__).parent / "static"
app.mount(
    "/static",
    StaticFiles(directory=static_directory),
    name="static",
)
app.include_router(tournaments_router)


@app.get("/", include_in_schema=False)
async def web_interface() -> FileResponse:
    """Serve the tournament management interface."""
    return FileResponse(static_directory / "index.html")


@app.get("/status/health", tags=["status"])
async def health() -> dict[str, str]:
    """Report that the API process is responsive."""
    return {"status": "ok"}


@app.exception_handler(UseCaseNotImplemented)
async def use_case_not_implemented_handler(
    request: Request,
    exc: UseCaseNotImplemented,
) -> JSONResponse:
    """Return an explicit response for scaffold-only operations."""
    del request
    return JSONResponse(
        status_code=501,
        content={"detail": f"Use case '{exc.use_case}' is not implemented."},
    )


@app.exception_handler(DomainConflict)
async def domain_conflict_handler(
    request: Request,
    exc: DomainConflict,
) -> JSONResponse:
    """Map business rule violations to a conflict response."""
    del request
    return JSONResponse(
        status_code=409,
        content={"detail": str(exc)},
    )


@app.exception_handler(NotFoundError)
async def not_found_handler(
    request: Request,
    exc: NotFoundError,
) -> JSONResponse:
    """Map missing domain entities to a not-found response."""
    del request
    return JSONResponse(
        status_code=404,
        content={"detail": str(exc)},
    )
