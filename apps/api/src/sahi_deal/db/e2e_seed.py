"""Deals for the Playwright e2e run: never run against the dev database.

Seeds the sample products, activates the demo store so they count as deals, and adds
enough extra deals for a second page. Upserts, so it is safe to re-run.
Run by `apps/web/playwright.config.ts` before the e2e API starts.
"""

import asyncio
from decimal import Decimal

from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession

from sahi_deal.config import get_settings
from sahi_deal.db.models import Category, Product, Store
from sahi_deal.db.sample_data import DEMO_STORE_SLUG, seed_sample
from sahi_deal.db.session import get_engine, make_sessionmaker

EXTRA_DEALS = 30


async def seed_e2e(session: AsyncSession) -> None:
    await seed_sample(session)
    await session.execute(update(Store).where(Store.slug == DEMO_STORE_SLUG).values(is_active=True))
    store_id = (
        await session.execute(select(Store.id).where(Store.slug == DEMO_STORE_SLUG))
    ).scalar_one()
    food_id = (
        await session.execute(select(Category.id).where(Category.slug == "food"))
    ).scalar_one()
    rows = [
        {
            "store_id": store_id,
            "category_id": food_id,
            "external_id": f"e2e-{i:03d}",
            "product_url": f"https://example.com/products/e2e-{i:03d}",
            "name": f"E2E Snack Pack {i:03d}",
            "original_price": Decimal(1000),
            "discounted_price": Decimal(900),
        }
        for i in range(EXTRA_DEALS)
    ]
    stmt = insert(Product).values(rows)
    await session.execute(
        stmt.on_conflict_do_update(
            index_elements=[Product.store_id, Product.external_id],
            set_={"is_active": True, "last_seen_at": func.now()},
        )
    )


async def main() -> None:
    database = make_url(get_settings().database_url).database or ""
    if not database.endswith("_test"):
        raise SystemExit(f"Refusing to seed e2e data into {database!r}: not a *_test database.")
    engine = get_engine()
    async with make_sessionmaker(engine)() as session, session.begin():
        await seed_e2e(session)
    await engine.dispose()
    print("Seeded e2e deals.")


if __name__ == "__main__":
    asyncio.run(main())
