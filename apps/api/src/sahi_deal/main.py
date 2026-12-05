"""FastAPI application entry point."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from sahi_deal.api import health
from sahi_deal.config import Settings, get_settings


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build the API app. Pure: no I/O, so every call yields the same OpenAPI spec."""
    settings = settings or get_settings()
    app = FastAPI(title="Sahi Deal API", version="0.1.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type"],
    )
    app.include_router(health.router)
    return app


app = create_app()


def run() -> None:
    """Run the development server (`python -m sahi_deal`)."""
    import uvicorn

    uvicorn.run("sahi_deal.main:app", host="127.0.0.1", port=8000, reload=True)
