"""The compare pass: look a store's picks up in the other shops' search pages and group matches.

Runs after a store's own scrape. Each pick in `COMPARE_CATEGORIES` is searched for in every other
active store with a `search_url`; the first result that `same_item` accepts is saved there as a
found price (not a pick) and joins the pick's `match_group`, so the compare page lists both.
Re-running refreshes found prices; one that is not found again goes stale by itself.
"""

import logging
from collections.abc import Awaitable, Callable
from urllib.parse import quote

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from sahi_deal.db.models import Category, Product, Store
from sahi_deal.db.repositories.products import ProductRepository
from sahi_deal.ingest.matching import same_item, search_queries
from sahi_deal.scrapers.base import ScrapedProduct
from sahi_deal.scrapers.platforms import SearchScraper

logger = logging.getLogger(__name__)

# Where names carry model codes, so matches are reliable. Widen as matching improves.
COMPARE_CATEGORIES = ("electronics",)

Search = Callable[[str, str, str], Awaitable[list[ScrapedProduct]]]


async def search_store(search_url: str, query: str, category: str) -> list[ScrapedProduct]:
    """Every priced product the store's search page shows for `query`."""
    return await SearchScraper(search_url.format(q=quote(query)), category).scrape()


async def compare_picks(session: AsyncSession, store_id: int, search: Search = search_store) -> int:
    """Search the other shops for each of the store's picks; return how many matches were saved.

    Commits after each pick. A shop whose search fails is logged and skipped for that pick.
    """
    picks = (
        await session.execute(
            select(Product.id, Product.name, Product.category_id, Category.slug)
            .join(Product.category)
            .where(
                Product.store_id == store_id,
                Product.is_active,
                Product.is_pick,
                Category.slug.in_(COMPARE_CATEGORIES),
            )
        )
    ).all()
    shops = (
        await session.execute(
            select(Store.id, Store.slug, Store.search_url).where(
                Store.is_active, Store.search_url.is_not(None), Store.id != store_id
            )
        )
    ).all()
    products = ProductRepository(session)
    matched = 0
    for pick_id, name, category_id, category in picks:
        for shop_id, shop_slug, search_url in shops:
            assert search_url is not None
            for query in search_queries(name):
                try:
                    results = await search(search_url, query, category)
                except Exception:
                    logger.warning("search of %s for %r failed", shop_slug, query, exc_info=True)
                    break
                match = next((p for p in results if same_item(name, p.name)), None)
                if match is None:
                    continue
                found_id = await products.upsert_found(
                    shop_id,
                    {
                        "external_id": match.external_id,
                        "category_id": category_id,
                        "product_url": str(match.product_url),
                        "name": match.name,
                        "image_url": str(match.image_url) if match.image_url else None,
                        "original_price": match.original_price,
                        "discounted_price": match.discounted_price,
                    },
                )
                await products.join_group([pick_id, found_id])
                matched += 1
                logger.info("%r matches %r at %s", name, match.name, shop_slug)
                break
        await session.commit()
    return matched
