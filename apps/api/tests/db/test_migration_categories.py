"""The category-tree migration keeps every row, turns a hand-added sale-event category into a sale
event and reverses cleanly. It commits real data, so it owns the schema state and ends at head,
empty."""

import asyncio
from pathlib import Path
from typing import Any

from alembic import command
from alembic.config import Config
from sqlalchemy import NullPool, text
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

BEFORE = "a49725bef795"
API_DIR = Path(__file__).resolve().parents[2]


def _alembic_config(url: str) -> Config:
    cfg = Config(str(API_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(API_DIR / "alembic"))
    cfg.set_main_option("sqlalchemy.url", url)
    return cfg


async def _run(url: str, sql: str, **params: object) -> list[tuple[Any, ...]]:
    engine: AsyncEngine = create_async_engine(url, poolclass=NullPool)
    try:
        async with engine.begin() as conn:
            result = await conn.execute(text(sql), params)
            return [tuple(r) for r in result] if result.returns_rows else []
    finally:
        await engine.dispose()


async def _migrate(url: str, direction: str, rev: str) -> None:
    fn = command.upgrade if direction == "up" else command.downgrade
    await asyncio.to_thread(fn, _alembic_config(url), rev)


async def _placed(url: str) -> dict[str, str]:
    rows = await _run(
        url,
        "SELECT p.external_id, c.slug FROM products p JOIN categories c ON c.id = p.category_id",
    )
    return dict(rows)


async def test_category_tree_migration_round_trip(migrated_db: str) -> None:
    url = migrated_db
    await _migrate(url, "down", BEFORE)
    await _run(
        url,
        "INSERT INTO stores (name, slug, website_url, scraper_key)"
        " VALUES ('S', 's', 'https://e.com', 's')",
    )
    await _run(
        url,
        "INSERT INTO sale_events (slug, name, ends_at) VALUES ('daraz', 'Daraz', now())",
    )
    for slug, name in [
        ("clothing", "Clothing"),
        ("electronics", "Electronics"),
        ("black-friday", "Black Friday"),
        ("gadgets", "Gadgets"),
    ]:
        await _run(
            url, "INSERT INTO categories (slug, name) VALUES (:slug, :name)", slug=slug, name=name
        )
        await _run(
            url,
            "INSERT INTO products (store_id, category_id, external_id, product_url, name,"
            " original_price, discounted_price) SELECT s.id, c.id, cast(:slug AS text),"
            " 'https://e.com/x', cast(:slug AS text), 100, 50 FROM stores s, categories c"
            " WHERE s.slug = 's' AND c.slug = :slug",
            slug=slug,
        )
    before = await _run(url, "SELECT id, external_id FROM products ORDER BY id")

    try:
        await _migrate(url, "up", "head")

        assert await _run(url, "SELECT id, external_id FROM products ORDER BY id") == before
        assert await _placed(url) == {
            "clothing": "clothing",
            "electronics": "electronics",
            "black-friday": "other",
            "gadgets": "gadgets",  # not a sale event: left alone
        }
        # The old category row stays; its product is linked to the new sale event.
        assert await _run(url, "SELECT count(*) FROM categories WHERE slug = 'black-friday'") == [
            (1,)
        ]
        assert await _run(
            url,
            "SELECT p.external_id FROM sale_event_products sp"
            " JOIN sale_events e ON e.id = sp.sale_event_id"
            " JOIN products p ON p.id = sp.product_id WHERE e.slug = 'black-friday'",
        ) == [("black-friday",)]
        assert await _run(
            url, "SELECT external_id FROM products WHERE needs_review ORDER BY external_id"
        ) == [("black-friday",)]
        assert await _run(
            url,
            "SELECT count(*) FROM products WHERE subcategory_id IS NOT NULL OR brand IS NOT NULL",
        ) == [(0,)]
        # The pre-existing sale event keeps starts_at NULL (already started).
        assert await _run(url, "SELECT starts_at FROM sale_events WHERE slug = 'daraz'") == [
            (None,)
        ]

        await _migrate(url, "down", BEFORE)

        assert await _placed(url) == {
            "clothing": "clothing",
            "electronics": "electronics",
            "black-friday": "black-friday",
            "gadgets": "gadgets",
        }
        assert await _run(url, "SELECT slug FROM sale_events") == [("daraz",)]

        await _migrate(url, "up", "head")
    finally:
        await _migrate(url, "down", "base")
        await _migrate(url, "up", "head")
