"""Deals for the Playwright e2e run: never run against the dev database.

Seeds the sample products, activates the demo store so they count as deals, and adds
enough extra deals for a second page, plus one product sold by two shops with 30 days of
prices for the Compare screen. Upserts, so it is safe to re-run.
Run by `apps/web/playwright.config.ts` before the e2e API starts.
"""

import asyncio
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession

from sahi_deal.config import get_settings
from sahi_deal.db.models import Category, PriceHistory, Product, Store
from sahi_deal.db.sample_data import DEMO_STORE_SLUG, seed_sample
from sahi_deal.db.session import get_engine, make_sessionmaker

EXTRA_DEALS = 30
COMPARE_NAME = "E2E Wireless Earbuds Pro"
SECOND_STORE = "e2e-second-shop"


async def seed_e2e(session: AsyncSession) -> None:
    await seed_sample(session)
    await session.execute(update(Store).where(Store.slug == DEMO_STORE_SLUG).values(is_active=True))
    store_id = (
        await session.execute(select(Store.id).where(Store.slug == DEMO_STORE_SLUG))
    ).scalar_one()
    food_id = (
        await session.execute(select(Category.id).where(Category.slug == "food"))
    ).scalar_one()
    bakery_id = (
        await session.execute(select(Category.id).where(Category.slug == "bakery"))
    ).scalar_one()
    now = datetime.now(UTC)
    rows = [
        {
            "store_id": store_id,
            "category_id": food_id,
            "subcategory_id": bakery_id,
            "brand": "E2E Foods",
            "ends_at": now + timedelta(days=5),
            "first_seen_at": now,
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
            # Refreshed so a rerun on an old database still counts as new today.
            set_={
                "is_active": True,
                "last_seen_at": func.now(),
                "subcategory_id": stmt.excluded.subcategory_id,
                "brand": stmt.excluded.brand,
                "ends_at": stmt.excluded.ends_at,
                "first_seen_at": stmt.excluded.first_seen_at,
            },
        )
    )
    await _seed_compare(session, store_id)


async def _seed_compare(session: AsyncSession, demo_store_id: int) -> None:
    """The same earbuds at two shops, the second cheaper, with a falling 30-day price."""
    second = await session.execute(
        insert(Store)
        .values(
            name="Second Shop",
            slug=SECOND_STORE,
            website_url="https://example.com",
            scraper_key=SECOND_STORE,
            is_active=True,
        )
        .on_conflict_do_update(index_elements=[Store.slug], set_={"is_active": True})
        .returning(Store.id)
    )
    electronics_id = (
        await session.execute(select(Category.id).where(Category.slug == "electronics"))
    ).scalar_one()
    stmt = insert(Product).values(
        [
            {
                "store_id": shop,
                "category_id": electronics_id,
                "external_id": "e2e-earbuds",
                "product_url": f"https://example.com/products/e2e-earbuds-{shop}",
                "name": COMPARE_NAME,
                "original_price": Decimal(4000),
                "discounted_price": Decimal(price),
            }
            for shop, price in ((demo_store_id, 3299), (second.scalar_one(), 2899))
        ]
    )
    ids = (
        await session.execute(
            stmt.on_conflict_do_update(
                index_elements=[Product.store_id, Product.external_id],
                set_={
                    "is_active": True,
                    "last_seen_at": func.now(),
                    "discounted_price": stmt.excluded.discounted_price,
                },
            ).returning(Product.id)
        )
    ).scalars()
    today = date.today()
    history = [
        {"product_id": pid, "day": today - timedelta(days=n), "price": Decimal(2899 + 10 * n)}
        for pid in ids
        for n in range(30)
    ]
    hstmt = insert(PriceHistory).values(history)
    await session.execute(
        hstmt.on_conflict_do_update(
            index_elements=[PriceHistory.product_id, PriceHistory.day],
            set_={"price": hstmt.excluded.price},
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
