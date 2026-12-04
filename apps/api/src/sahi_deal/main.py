"""FastAPI application entry point."""

from fastapi import FastAPI

app = FastAPI(title="Sahi Deal API", version="0.1.0")


@app.get("/health")
def health() -> dict[str, str]:
    """Liveness check."""
    return {"status": "ok"}


def run() -> None:
    """Run the development server (`uv run sahi-deal`)."""
    import uvicorn

    uvicorn.run("sahi_deal.main:app", host="127.0.0.1", port=8000, reload=True)
