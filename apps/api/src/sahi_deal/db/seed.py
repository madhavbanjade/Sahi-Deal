"""Seed reference data: the categories and the stores with a scraper adapter.

Idempotent: running it again updates existing rows instead of duplicating them.
Run with `npm run seed`.
"""

import asyncio
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from sahi_deal.db.models import Category, SaleEvent, SaleEventStore, Store
from sahi_deal.db.repositories.stores import StoreRepository
from sahi_deal.db.session import get_engine, make_sessionmaker

KATHMANDU = timezone(timedelta(hours=5, minutes=45))

CATEGORIES: list[dict[str, Any]] = [
    {"slug": "clothing", "name": "Clothing"},
    {"slug": "food", "name": "Food"},
    {"slug": "electronics", "name": "Electronics"},
    {"slug": "beauty", "name": "Beauty & Cosmetics"},
]

# A store with a `platform` is read by that platform's generic reader, and its products get
# `category`. A "browser" store's website_url is the page it reads, so a store that sells several
# categories points at the section for its own. Any other store's scraper_key must be registered
# in `sahi_deal.ingest.registry`.
# Goldstar (feed gone, 404), Kapadaa (robots.txt now forbids /shop/) and Mudita (no sale items)
# were switched off on 2026-12-15. The demo store is inactive too, so the worker never scrapes it;
# `npm run scrape -- demo-store` still can. A store with a `search_url` ({q} = the query) is where
# the compare pass looks up other shops' picks (`sahi_deal.ingest.compare`).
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
    {
        "slug": "prettyclick",
        "name": "PrettyClick",
        "website_url": "https://prettyclickcosmetics.com",
        "area": None,
        "scraper_key": "prettyclick",
        "scrape_interval_min": 360,
        "is_active": True,
    },
    {
        "slug": "goldstar",
        "name": "Goldstar",
        "website_url": "https://goldstarshoes.com",
        "area": None,
        "scraper_key": "goldstar",
        "scrape_interval_min": 360,
        "is_active": False,
    },
    {
        "slug": "kapadaa",
        "name": "Kapadaa",
        "website_url": "https://kapadaa.com",
        "area": None,
        "scraper_key": "kapadaa",
        "scrape_interval_min": 360,
        "is_active": False,
    },
    {
        "slug": "mudita",
        "name": "Mudita",
        "website_url": "https://mudita.com.np",
        "area": None,
        "scraper_key": "mudita",
        "scrape_interval_min": 360,
        "is_active": False,
    },
    {
        "slug": "caliber-shoes",
        "name": "Caliber Shoes",
        "website_url": "https://calibershoes.com",
        "area": None,
        "scraper_key": "caliber-shoes",
        "scrape_interval_min": 1440,
        "is_active": True,
        "platform": "woocommerce",
        "category": "clothing",
    },
    {
        "slug": "hukut",
        "name": "Hukut",
        "website_url": "https://hukut.com",
        "area": None,
        "scraper_key": "hukut",
        "search_url": "https://hukut.com/search?q={q}",
        "scrape_interval_min": 1440,
        "is_active": True,
        "platform": "browser",
        "category": "electronics",
    },
    {
        "slug": "cg-digital",
        "name": "CG Digital",
        "website_url": "https://cgdigital.com.np",
        "area": None,
        "scraper_key": "cg-digital",
        "search_url": "https://cgdigital.com.np/search/{q}",
        "scrape_interval_min": 1440,
        "is_active": True,
        "platform": "browser",
        "category": "electronics",
    },
    {
        "slug": "vhandar",
        "name": "Vhandar",
        "website_url": "https://vhandar.com",
        "area": None,
        "scraper_key": "vhandar",
        "scrape_interval_min": 1440,
        "is_active": True,
        "platform": "browser",
        "category": "food",
    },
    {
        "slug": "smartdoko",
        "name": "Smartdoko",
        "website_url": "https://smartdoko.com/category/canned-dry-packaged-food",
        "area": None,
        "scraper_key": "smartdoko",
        "search_url": "https://smartdoko.com/search?category=all&q={q}",
        "scrape_interval_min": 1440,
        "is_active": True,
        "platform": "browser",
        "category": "food",
    },
    {
        "slug": "brandhouse",
        "name": "Brandhouse",
        "website_url": "https://brandhouse.com.np",
        "area": None,
        "scraper_key": "brandhouse",
        "scrape_interval_min": 1440,
        "is_active": True,
        "platform": "browser",
        "category": "clothing",
    },
    {
        "slug": "daraz-beauty",
        "name": "Daraz",
        "website_url": "https://pages.daraz.com.np/wow/gcp/route/daraz/np/upr/router?hybrid=1&wh_pid=/lazada/channel/np/beauty/beauty-station",
        "area": None,
        "scraper_key": "daraz-beauty",
        "scrape_interval_min": 1440,
        "is_active": True,
        "platform": "browser",
        "category": "beauty",
    },
    # A sale campaign page: no category, so each product's comes from its name. Deactivate it
    # (and point it at the next campaign) when the sale ends.
    {
        "slug": "daraz-12-12",
        "name": "Daraz 12.12 Sale",
        "website_url": "https://pages.daraz.com.np/wow/gcp/route/daraz/np/upr/router?hybrid=1&wh_pid=/lazada/megascenario/np/12-12-sale-2026/hot-deals",
        "area": None,
        "scraper_key": "daraz-12-12",
        "scrape_interval_min": 1440,
        "is_active": True,
        "platform": "browser",
    },
]

# Big shop-wide sales, shown in "Sales running now" until `ends_at`. Dates are from the shop's
# announcement; each lists the stores whose offers belong to it.
SALE_EVENTS: list[dict[str, Any]] = [
    {
        "slug": "daraz-12-12-2026",
        "name": "Daraz 12.12 Grand Year-End Sale",
        "ends_at": datetime(2026, 12, 20, 23, 59, tzinfo=KATHMANDU),
        "stores": ["daraz-12-12", "daraz-beauty"],
    },
]


async def seed(session: AsyncSession) -> None:
    """Upsert categories and stores by slug. The caller owns the transaction."""
    cat = insert(Category).values(CATEGORIES)
    await session.execute(
        cat.on_conflict_do_update(index_elements=[Category.slug], set_={"name": cat.excluded.name})
    )
    category_ids = await StoreRepository(session).category_ids()
    rows = [
        {
            **{k: v for k, v in s.items() if k != "category"},
            "platform": s.get("platform"),
            "search_url": s.get("search_url"),
            "category_id": category_ids[s["category"]] if s.get("category") else None,
        }
        for s in STORES
    ]
    store = insert(Store).values(rows)
    updatable = [k for k in rows[0] if k != "slug"]
    await session.execute(
        store.on_conflict_do_update(
            index_elements=[Store.slug], set_={k: store.excluded[k] for k in updatable}
        )
    )
    store_ids = {slug: id_ for slug, id_ in await session.execute(select(Store.slug, Store.id))}
    for e in SALE_EVENTS:
        event = insert(SaleEvent).values(slug=e["slug"], name=e["name"], ends_at=e["ends_at"])
        event_id = await session.scalar(
            event.on_conflict_do_update(
                index_elements=[SaleEvent.slug],
                set_={"name": event.excluded.name, "ends_at": event.excluded.ends_at},
            ).returning(SaleEvent.id)
        )
        await session.execute(
            delete(SaleEventStore).where(SaleEventStore.sale_event_id == event_id)
        )
        await session.execute(
            insert(SaleEventStore).values(
                [{"sale_event_id": event_id, "store_id": store_ids[slug]} for slug in e["stores"]]
            )
        )


async def main() -> None:
    engine = get_engine()
    async with make_sessionmaker(engine)() as session, session.begin():
        await seed(session)
    await engine.dispose()
    print(
        f"Seeded {len(CATEGORIES)} categories, {len(STORES)} store(s) "
        f"and {len(SALE_EVENTS)} sale event(s)."
    )


if __name__ == "__main__":
    asyncio.run(main())
