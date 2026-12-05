"""Liveness check."""

from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    """The API process is up."""

    status: Literal["ok"]


@router.get(
    "/health",
    response_model=HealthResponse,
    status_code=200,
    operation_id="get_health",
)
async def get_health() -> HealthResponse:
    """Liveness check. Doesn't touch the database."""
    return HealthResponse(status="ok")
