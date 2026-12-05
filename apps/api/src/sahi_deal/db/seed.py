"""Seed reference data: the three categories and placeholder stores.

Idempotent: running it again updates existing rows instead of duplicating them.
Run with `npm run seed`.
"""

import asyncio
from typing import Any

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from sahi_deal.db.models import Category, Store
from sahi_deal.db.session import get_engine, make_sessionmaker

CATEGORIES: list[dict[str, Any]] = [
    {"slug": "clothing", "name": "Clothing"},
    {"slug": "food", "name": "Food & Restaurants"},
    {"slug": "electronics", "name": "Electronics"},
]

# Placeholder until real Kathmandu Valley stores are chosen (roadmap Phase 7).
# Inactive, so the worker never scrapes it; the Phase 6 demo adapter uses its scraper_key.
STORES: list[dict[str, Any]] = [
    {
        "slug": "demo-store",
        "name": "Demo Store",
        "website_url": "https://example.com",
        "area": "Kathmandu",
        "scraper_key": "demo",
        "scrape_interval_min": 360,
        "is_active": False,
    },
]


async def seed(session: AsyncSession) -> None:
    """Upsert categories and stores by slug. The caller owns the transaction."""
    cat = insert(Category).values(CATEGORIES)
    await session.execute(
        cat.on_conflict_do_update(index_elements=[Category.slug], set_={"name": cat.excluded.name})
    )
    store = insert(Store).values(STORES)
    updatable = [k for k in STORES[0] if k != "slug"]
    await session.execute(
        store.on_conflict_do_update(
            index_elements=[Store.slug], set_={k: store.excluded[k] for k in updatable}
        )
    )


async def main() -> None:
    engine = get_engine()
    async with make_sessionmaker(engine)() as session, session.begin():
        await seed(session)
    await engine.dispose()
    print(f"Seeded {len(CATEGORIES)} categories and {len(STORES)} store(s).")


if __name__ == "__main__":
    asyncio.run(main())
