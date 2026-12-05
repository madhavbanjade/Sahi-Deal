"""GET /health: the liveness check and its place in the OpenAPI spec."""

from typing import Any

import httpx2

from sahi_deal.main import app


def _client() -> httpx2.AsyncClient:
    return httpx2.AsyncClient(transport=httpx2.ASGITransport(app=app), base_url="http://test")


async def test_health_returns_ok() -> None:
    async with _client() as client:
        response = await client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


async def test_health_is_in_openapi_with_operation_id_get_health() -> None:
    async with _client() as client:
        response = await client.get("/openapi.json")

    assert response.status_code == 200
    operation = response.json()["paths"]["/health"]["get"]
    assert operation["operationId"] == "get_health"
    assert operation["tags"] == ["health"]


async def test_health_openapi_response_schema_is_health_response() -> None:
    async with _client() as client:
        spec: dict[str, Any] = (await client.get("/openapi.json")).json()

    response_200 = spec["paths"]["/health"]["get"]["responses"]["200"]
    schema_ref = response_200["content"]["application/json"]["schema"]["$ref"]
    assert schema_ref == "#/components/schemas/HealthResponse"

    health_schema = spec["components"]["schemas"]["HealthResponse"]
    assert health_schema["required"] == ["status"]
    status = health_schema["properties"]["status"]
    assert status.get("const") == "ok" or status.get("enum") == ["ok"]
