"""Run one store's scraper and write the result, recording a `scrape_runs` row either way."""

import logging
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from sahi_deal.db.models import Category, ScrapeRun, Store
from sahi_deal.db.repositories.products import ProductRepository
from sahi_deal.db.repositories.stores import StoreRepository
from sahi_deal.ingest.classifier import Node, classify, padded
from sahi_deal.ingest.registry import get_scraper
from sahi_deal.scrapers.base import BaseScraper, ScrapedProduct

logger = logging.getLogger(__name__)

# Each store shows at most this many offers: its biggest discounts, kept from day to day.
TOP_N = 10


async def ingest(session: AsyncSession, store_id: int, products: list[ScrapedProduct]) -> int:
    """Keep the store's top `TOP_N` discounted products active and deactivate the rest.

    Yesterday's picks that are still discounted stay; free slots go to the biggest discounts.
    Returns how many products were upserted. An empty list changes nothing: a run that finds no
    items is more likely a broken page than an empty store, and the staleness guard hides those
    products anyway if it persists. Items found but none discounted means the sale ended.
    """
    by_id = {p.external_id: p for p in products}
    if not by_id:
        return 0
    products_repo = ProductRepository(session)
    picked = _pick(list(by_id.values()), await products_repo.active_external_ids(store_id))
    if picked:
        nodes = [
            Node(c.id, c.slug, c.parent_id, list(c.keywords))
            for c in await StoreRepository(session).categories()
        ]
        rows = [
            {
                "external_id": p.external_id,
                "category_id": category_id,
                "subcategory_id": subcategory_id,
                "needs_review": needs_review,
                "product_url": str(p.product_url),
                "name": p.name,
                "image_url": str(p.image_url) if p.image_url else None,
                "original_price": p.original_price,
                "discounted_price": p.discounted_price,
            }
            for p in picked
            for category_id, subcategory_id, needs_review in [classify(p.name, p.category, nodes)]
        ]
        await products_repo.upsert_scraped(store_id, rows)
    await products_repo.deactivate_missing(store_id, [p.external_id for p in picked])
    await products_repo.link_sale_events(store_id, padded)
    await products_repo.record_prices(store_id)
    return len(picked)


def _discount(p: ScrapedProduct) -> Decimal:
    return (p.original_price - p.discounted_price) / p.original_price


def _pick(products: list[ScrapedProduct], active: set[str]) -> list[ScrapedProduct]:
    """The discounted products to show: still-discounted active ones first, then the biggest new."""
    discounted = sorted(
        (p for p in products if p.discounted_price < p.original_price),
        key=lambda p: (-_discount(p), p.external_id),
    )
    kept = [p for p in discounted if p.external_id in active][:TOP_N]
    new = [p for p in discounted if p.external_id not in active]
    return kept + new[: TOP_N - len(kept)]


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
    store_id, slug, category_id = store.id, store.slug, store.category_id
    stores = StoreRepository(session)
    run = await stores.start_run(store_id)
    await session.commit()
    try:
        if scraper is None:
            category = await session.get(Category, category_id) if category_id else None
            scraper = get_scraper(store, category.slug if category else None)
        products = await scraper.scrape()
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
