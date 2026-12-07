"""FastAPI application entry point."""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from sahi_deal.api import auth, deals, health
from sahi_deal.config import Settings, get_settings
from sahi_deal.services.errors import (
    ConflictError,
    DomainError,
    ForbiddenError,
    NotAuthenticatedError,
    NotFoundError,
    ServiceUnavailableError,
)

# HTTP status per domain error base class; subclasses inherit theirs.
_DOMAIN_ERROR_STATUS: tuple[tuple[type[DomainError], int], ...] = (
    (NotAuthenticatedError, 401),
    (ForbiddenError, 403),
    (NotFoundError, 404),
    (ConflictError, 409),
    (ServiceUnavailableError, 503),
)


async def _domain_error_handler(request: Request, exc: Exception) -> JSONResponse:
    """Turn a service's domain error into `{"detail": ...}` with the matching status code."""
    if not isinstance(exc, DomainError):  # registered for DomainError only
        raise exc
    status_code = next(
        (code for cls, code in _DOMAIN_ERROR_STATUS if isinstance(exc, cls)),
        400,
    )
    return JSONResponse(status_code=status_code, content={"detail": exc.detail})


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build the API app. Pure: no I/O, so every call yields the same OpenAPI spec."""
    settings = settings or get_settings()
    app = FastAPI(title="Sahi Deal API", version="0.1.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type"],
    )
    app.add_exception_handler(DomainError, _domain_error_handler)
    app.include_router(health.router)
    app.include_router(auth.router)
    if settings.enable_test_login:
        app.include_router(auth.test_router)
    app.include_router(deals.router)
    return app


app = create_app()


def run() -> None:
    """Run the development server (`python -m sahi_deal`)."""
    import uvicorn

    uvicorn.run("sahi_deal.main:app", host="127.0.0.1", port=8000, reload=True)
