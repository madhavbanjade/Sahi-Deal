"""Dev-only sample products on the demo store, so listings have something to show.

Not reference data: real products arrive from scrapers (roadmap Phase 6+). Runs the
main seed first, then upserts by (store_id, external_id), so it is safe to re-run.
Run with `npm run seed:sample`.
"""

import asyncio
from decimal import Decimal
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from sahi_deal.db.models import Category, Product, Store
from sahi_deal.db.seed import seed
from sahi_deal.db.session import get_engine, make_sessionmaker

DEMO_STORE_SLUG = "demo-store"

# (external_id, category slug, name, original NPR, discounted NPR)
SAMPLE_PRODUCTS: list[tuple[str, str, str, str, str]] = [
    ("clo-001", "clothing", "Men's Cotton Kurta Suruwal Set", "4500", "3150"),
    ("clo-002", "clothing", "Women's Pashmina Shawl", "8500", "5950"),
    ("clo-003", "clothing", "Unisex Hooded Down Jacket", "12000", "7800"),
    ("clo-004", "clothing", "Dhaka Topi, Handwoven", "1200", "1200"),
    ("clo-005", "clothing", "Kids' Fleece Tracksuit", "2800", "1960"),
    ("food-001", "food", "Chicken Momo, Full Plate (10 pcs)", "350", "280"),
    ("food-002", "food", "Newari Samay Baji Set", "650", "520"),
    ("food-003", "food", "Dal Bhat Thali, Veg", "450", "450"),
    ("food-004", "food", "Large Pepperoni Pizza", "1450", "1015"),
    ("food-005", "food", "Juju Dhau, 500 g", "220", "190"),
    ("ele-001", "electronics", "32-inch HD LED Smart TV", "32000", "26900"),
    ("ele-002", "electronics", "Wireless Earbuds with Charging Case", "4999", "2999"),
    ("ele-003", "electronics", "15.6-inch Laptop, Core i5, 16 GB RAM", "98000", "84500"),
    ("ele-004", "electronics", "20,000 mAh Power Bank", "3500", "2450"),
    ("ele-005", "electronics", "Electric Kettle, 1.8 L", "2200", "1650"),
]


def _rows(store_id: int, category_ids: dict[str, int]) -> list[dict[str, Any]]:
    return [
        {
            "store_id": store_id,
            "category_id": category_ids[cat],
            "external_id": ext_id,
            "product_url": f"https://example.com/products/{ext_id}",
            "name": name,
            "original_price": Decimal(original),
            "discounted_price": Decimal(discounted),
        }
        for ext_id, cat, name, original, discounted in SAMPLE_PRODUCTS
    ]


async def seed_sample(session: AsyncSession) -> None:
    """Seed reference data, then upsert the sample products. The caller owns the transaction."""
    await seed(session)
    store_id = (
        await session.execute(select(Store.id).where(Store.slug == DEMO_STORE_SLUG))
    ).scalar_one()
    category_ids = {
        slug: id_ for slug, id_ in (await session.execute(select(Category.slug, Category.id)))
    }
    stmt = insert(Product).values(_rows(store_id, category_ids))
    updatable = ["category_id", "product_url", "name", "original_price", "discounted_price"]
    await session.execute(
        stmt.on_conflict_do_update(
            index_elements=[Product.store_id, Product.external_id],
            # Reactivate and bump last_seen_at, so a re-run undoes a demo-store scrape
            # that deactivated them and keeps the samples from going stale.
            set_={
                **{k: stmt.excluded[k] for k in updatable},
                "is_active": True,
                "last_seen_at": func.now(),
            },
        )
    )


async def main() -> None:
    engine = get_engine()
    async with make_sessionmaker(engine)() as session, session.begin():
        await seed_sample(session)
    await engine.dispose()
    print(f"Upserted {len(SAMPLE_PRODUCTS)} sample products on {DEMO_STORE_SLUG}.")


if __name__ == "__main__":
    asyncio.run(main())
