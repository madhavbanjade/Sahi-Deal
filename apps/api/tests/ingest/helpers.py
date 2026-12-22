"""Builders shared by the ingest tests."""

from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from sahi_deal.db.models import Category, Product, Store
from sahi_deal.db.seed import seed
from sahi_deal.scrapers.base import ScrapedProduct


def make_product(
    external_id: str, price: str = "80", category: str | None = "food", name: str | None = None
) -> ScrapedProduct:
    return ScrapedProduct.model_validate(
        {
            "external_id": external_id,
            "category": category,
            "name": name or f"Item {external_id}",
            "product_url": f"https://shop.example.com/{external_id}",
            "original_price": "100",
            "discounted_price": price,
        }
    )


async def make_store(db: AsyncSession, slug: str = "fake-shop", **kw: Any) -> Store:
    await seed(db)
    store = Store(
        name=slug, slug=slug, website_url="https://shop.example.com", scraper_key=slug, **kw
    )
    db.add(store)
    await db.flush()
    return store


async def products_of(db: AsyncSession, store_id: int) -> dict[str, Product]:
    rows = await db.scalars(
        select(Product)
        .where(Product.store_id == store_id)
        .execution_options(populate_existing=True)
    )
    return {p.external_id: p for p in rows}


async def category_by_slug(db: AsyncSession, slug: str) -> Category:
    return await db.scalar(select(Category).where(Category.slug == slug))  # type: ignore[return-value]
