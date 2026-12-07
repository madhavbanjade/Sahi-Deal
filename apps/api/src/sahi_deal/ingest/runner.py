"""Run one store's scraper and write the result, recording a `scrape_runs` row either way."""

import logging
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from sahi_deal.db.models import ScrapeRun, Store
from sahi_deal.db.repositories.products import ProductRepository
from sahi_deal.db.repositories.stores import StoreRepository
from sahi_deal.ingest.registry import get_scraper
from sahi_deal.scrapers.base import BaseScraper, ScrapedProduct

logger = logging.getLogger(__name__)


async def ingest(session: AsyncSession, store_id: int, products: list[ScrapedProduct]) -> int:
    """Upsert `products` and deactivate the store's products not among them.

    Returns how many distinct products were upserted. An empty list changes nothing: a run
    that finds no items is more likely a broken page than an empty store, and the staleness
    guard hides those products anyway if it persists.
    """
    by_id = {p.external_id: p for p in products}
    if not by_id:
        return 0
    category_ids = await StoreRepository(session).category_ids()
    rows = [
        {
            "external_id": p.external_id,
            "category_id": category_ids[p.category],
            "product_url": str(p.product_url),
            "name": p.name,
            "image_url": str(p.image_url) if p.image_url else None,
            "original_price": p.original_price,
            "discounted_price": p.discounted_price,
        }
        for p in by_id.values()
    ]
    products_repo = ProductRepository(session)
    await products_repo.upsert_scraped(store_id, rows)
    await products_repo.deactivate_missing(store_id, list(by_id))
    await products_repo.record_prices(store_id)
    return len(rows)


def _warn_if_low(slug: str, found: int, previous: int | None) -> None:
    if found == 0:
        logger.warning("scrape of %s found 0 items", slug)
    elif previous is not None and found < previous / 2:
        logger.warning(
            "scrape of %s found %d items, under half of the last %d", slug, found, previous
        )


async def run_store(
    session: AsyncSession, store: Store, scraper: BaseScraper | None = None
) -> ScrapeRun:
    """Scrape `store` (with its registered adapter unless `scraper` is given) and ingest it.

    Commits twice: the `running` row first, then the products with the finished row. On any
    error the products are rolled back and the row is saved as `error`; nothing is raised.
    That rollback expires every object loaded in `session`, `store` included: use one
    session per store, or reload what you need afterwards.
    """
    store_id, slug = store.id, store.slug
    stores = StoreRepository(session)
    run = await stores.start_run(store_id)
    await session.commit()
    try:
        products = await (scraper or get_scraper(store.scraper_key)).scrape()
        run.items_upserted = await ingest(session, store_id, products)
        run.items_found = len(products)
        run.status = "success"
        _warn_if_low(slug, len(products), await stores.previous_items_found(store_id, run.id))
    except Exception as exc:
        logger.exception("scrape of %s failed", slug)
        await session.rollback()
        await session.refresh(run)
        run.status = "error"
        run.error = f"{type(exc).__name__}: {exc}"
    run.finished_at = datetime.now(UTC)
    await session.commit()
    return run
