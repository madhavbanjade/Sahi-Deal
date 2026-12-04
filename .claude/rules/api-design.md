---
paths:
  - "apps/api/src/**"
---

# API design (FastAPI)

The endpoint list is in docs/architecture.md. The web app's types are generated from the OpenAPI spec,
so the spec is the contract: keep it accurate.

## Routes
- Plural nouns for resources: `/deals`, `/deals/{id}/reviews`, `/stores`. Use verbs only for `/auth/*` actions.
- Every route declares `response_model` (or a return type) and `status_code`. Never return a raw dict or ORM object.
- Give each route a stable `operation_id` (for example `list_deals`); the generated web client is named after it.
- Group routers by resource with a `tags=[...]` entry.

## Requests and responses
- Request and response bodies are Pydantic v2 models in `api/`, separate from the SQLAlchemy models.
- Query parameters are validated in the signature (`Query(ge=1, le=100)`, enums for `sort` and `category`).
- Lists are paginated with `page` (starting at 1) and `page_size` (default 24, max 100) and return
  `{ "items": [...], "total": n, "page": n, "page_size": n }`.
- Fields are `snake_case`. Money goes out as a decimal string, not a float. Timestamps are ISO 8601 UTC.

## Status codes and errors
- 200 for reads, 201 for creates (return the created object), 204 for deletes.
- 401 when not signed in, 403 when signed in but not the owner, 404 when missing, 409 on a uniqueness conflict,
  422 for validation (FastAPI's default).
- Error body is `{"detail": "<human-readable message>"}`, produced by the exception handlers in `main.py`.
  Never leak stack traces or SQL in `detail`.

## Changes
- Additive changes are fine. Renaming or removing a field means updating the web app in the same change
  and regenerating the types (`npm run gen-types`).
