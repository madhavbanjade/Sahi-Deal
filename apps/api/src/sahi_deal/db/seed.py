"""Seed reference data: the categories and the stores with a scraper adapter.

Idempotent: running it again updates existing rows instead of duplicating them.
Run with `npm run seed`.
"""

import asyncio
import logging
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import delete, exists, or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from sahi_deal.db.models import Category, Product, SaleEvent, SaleEventStore, Store
from sahi_deal.db.repositories.stores import StoreRepository
from sahi_deal.db.session import get_engine, make_sessionmaker

logger = logging.getLogger(__name__)
KATHMANDU = timezone(timedelta(hours=5, minutes=45))


def _leaf(slug: str, name: str, *keywords: str) -> dict[str, Any]:
    return {"slug": slug, "name": name, "keywords": list(keywords)}


# Two levels. Roots keep the slugs and names the site shows; `other` is the hidden fallback root.
# Keywords (lower case words) are the classifier's vocabulary: a root's are the words that place a
# product from a mixed sale page, a child's are the words that pick it within its root. Child slugs
# must not clash with any other slug (hence electronics-accessories).
CATEGORIES: list[dict[str, Any]] = [
    {
        "slug": "clothing",
        "name": "Clothing",
        "keywords": [
            "shoe",
            "sneaker",
            "sandal",
            "slipper",
            "boot",
            "loafer",
            "heel",
            "t-shirt",
            "shirt",
            "jeans",
            "trouser",
            "pant",
            "jacket",
            "hoodie",
            "sweater",
            "sweatshirt",
            "kurta",
            "saree",
            "sari",
            "dress",
            "skirt",
            "shorts",
            "leggings",
            "blazer",
            "coat",
            "cardigan",
            "socks",
            "cap",
            "bag",
            "backpack",
        ],
        "children": [
            _leaf("men", "Men", "men", "mens", "men's", "kurta", "suruwal", "dhaka"),
            _leaf("women", "Women", "women", "womens", "women's", "saree", "kurti", "pashmina"),
            _leaf("kids", "Kids", "kids", "kid", "boys", "girls", "baby", "toddler"),
            _leaf("shoes", "Shoes", "shoes", "sneakers", "sandals", "boots", "slippers"),
            _leaf("bags-accessories", "Bags & Accessories", "bag", "bags", "wallet", "belt", "cap"),
        ],
    },
    {
        "slug": "electronics",
        "name": "Electronics",
        "keywords": [
            "phone",
            "smartphone",
            "mobile",
            "laptop",
            "notebook",
            "tablet",
            "ipad",
            "tv",
            "television",
            "monitor",
            "speaker",
            "earbud",
            "earphone",
            "headphone",
            "neckband",
            "smartwatch",
            "charger",
            "powerbank",
            "camera",
            "printer",
            "router",
            "keyboard",
            "mouse",
            "refrigerator",
            "fridge",
            "microwave",
            "oven",
            "airfryer",
            "blender",
            "mixer",
            "kettle",
            "induction",
            "vacuum",
            "heater",
            "fan",
            "ssd",
            "usb",
            "bluetooth",
            "gaming",
            "console",
        ],
        "children": [
            _leaf("mobiles", "Mobiles", "mobile", "phone", "smartphone", "iphone"),
            _leaf("laptops", "Laptops", "laptop", "notebook", "macbook", "chromebook"),
            _leaf("audio", "Audio", "earbuds", "headphones", "speaker", "earphones", "soundbar"),
            _leaf("appliances", "Appliances", "fridge", "kettle", "washing", "microwave", "tv"),
            _leaf(
                "electronics-accessories",
                "Accessories",
                "charger",
                "cable",
                "adapter",
                "powerbank",
                "mouse",
                "keyboard",
            ),
        ],
    },
    {
        "slug": "beauty",
        "name": "Beauty & Cosmetics",
        "keywords": [
            "lipstick",
            "lip",
            "mascara",
            "eyeliner",
            "kajal",
            "foundation",
            "concealer",
            "serum",
            "moisturizer",
            "moisturiser",
            "sunscreen",
            "spf",
            "cleanser",
            "toner",
            "lotion",
            "shampoo",
            "conditioner",
            "perfume",
            "deodorant",
            "nail",
            "makeup",
            "cosmetic",
            "skincare",
            "cream",
            "trimmer",
            "shaver",
        ],
        "children": [
            _leaf("makeup", "Makeup", "makeup", "lipstick", "foundation", "mascara"),
            _leaf("skincare", "Skincare", "skincare", "moisturizer", "serum", "sunscreen"),
            _leaf("haircare", "Haircare", "shampoo", "conditioner", "hair"),
            _leaf("perfume", "Perfume", "perfume", "fragrance", "cologne", "deodorant"),
        ],
    },
    {
        "slug": "food",
        "name": "Food",
        "keywords": [
            "rice",
            "atta",
            "flour",
            "dal",
            "oil",
            "ghee",
            "sugar",
            "salt",
            "tea",
            "coffee",
            "milk",
            "biscuit",
            "cookie",
            "chocolate",
            "noodle",
            "snack",
            "juice",
            "honey",
            "spice",
            "masala",
            "nut",
            "almond",
            "cashew",
            "ketchup",
            "sauce",
            "cereal",
            "oats",
            "pasta",
            "chips",
            "drink",
            "syrup",
        ],
        "children": [
            _leaf("restaurants", "Restaurants", "restaurant", "momo", "thali", "pizza", "burger"),
            _leaf("cafes", "Cafes", "cafe", "coffee", "tea", "latte"),
            _leaf("bakery", "Bakery", "bakery", "cake", "bread", "pastry"),
            _leaf("delivery", "Delivery", "delivery", "takeaway"),
        ],
    },
    {"slug": "other", "name": "Other", "keywords": [], "children": []},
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


def _at(y: int, m: int, d: int, h: int = 0, mi: int = 0) -> datetime:
    return datetime(y, m, d, h, mi, tzinfo=KATHMANDU)


# Big sales, shown in "Sales running now" while running and holding offers. `starts_at` None means
# already started. A shop-wide sale lists the stores whose offers belong to it; a campaign has no
# stores and gets individual offers linked by name. Dashain and Tihar 2027 dates are not known yet,
# so they ship as already ended: put the real dates here and re-run `npm run seed`.
SALE_EVENTS: list[dict[str, Any]] = [
    {
        "slug": "daraz-12-12-2026",
        "name": "Daraz 12.12 Grand Year-End Sale",
        "starts_at": None,
        "ends_at": _at(2026, 12, 20, 23, 59),
        "stores": ["daraz-12-12", "daraz-beauty"],
    },
    {
        "slug": "black-friday",
        "name": "Black Friday",
        "starts_at": _at(2026, 11, 26),
        "ends_at": _at(2026, 11, 30, 23, 59),
        "stores": [],
    },
    {
        "slug": "dashain",
        "name": "Dashain",
        "starts_at": _at(2026, 1, 1),
        "ends_at": _at(2026, 1, 2),
        "stores": [],
    },
    {
        "slug": "tihar",
        "name": "Tihar",
        "starts_at": _at(2026, 1, 1),
        "ends_at": _at(2026, 1, 2),
        "stores": [],
    },
    {
        "slug": "new-year",
        "name": "New Year",
        "starts_at": _at(2026, 12, 25),
        "ends_at": _at(2027, 1, 1, 23, 59),
        "stores": [],
    },
    {
        "slug": "11-11",
        "name": "11.11",
        "starts_at": _at(2026, 11, 9),
        "ends_at": _at(2026, 11, 13, 23, 59),
        "stores": [],
    },
    # No natural end: refresh the date each year.
    {
        "slug": "clearance",
        "name": "Clearance",
        "starts_at": None,
        "ends_at": _at(2027, 12, 31, 23, 59),
        "stores": [],
    },
]


async def _is_root_with_offers(session: AsyncSession, slug: str) -> bool:
    """A hand-added root of this slug that products or stores point at."""
    return bool(
        await session.scalar(
            select(Category.id).where(
                Category.slug == slug,
                Category.parent_id.is_(None),
                or_(
                    exists().where(Product.category_id == Category.id),
                    exists().where(Store.category_id == Category.id),
                ),
            )
        )
    )


async def _upsert_categories(
    session: AsyncSession,
    nodes: list[dict[str, Any]],
    parent: tuple[int, str] | None = None,
) -> None:
    for position, node in enumerate(nodes):
        slug = node["slug"]
        if parent and await _is_root_with_offers(session, slug):
            # Never re-parent a root that holds offers: the child gets a prefixed slug instead.
            slug = f"{parent[1]}-{slug}"
            logger.warning("root %r holds offers; seeding its child as %r", node["slug"], slug)
        values = {
            "slug": slug,
            "name": node["name"],
            "position": position,
            "keywords": node.get("keywords", []),
            "parent_id": parent[0] if parent else None,
        }
        stmt = insert(Category).values(values)
        row_id = await session.scalar(
            stmt.on_conflict_do_update(
                index_elements=[Category.slug],
                set_={k: stmt.excluded[k] for k in values if k != "slug"},
            ).returning(Category.id)
        )
        assert row_id is not None
        await _upsert_categories(session, node.get("children", []), (row_id, slug))


async def seed(session: AsyncSession) -> None:
    """Upsert categories and stores by slug. The caller owns the transaction."""
    await _upsert_categories(session, CATEGORIES)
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
        event = insert(SaleEvent).values(
            slug=e["slug"], name=e["name"], starts_at=e["starts_at"], ends_at=e["ends_at"]
        )
        event_id = await session.scalar(
            event.on_conflict_do_update(
                index_elements=[SaleEvent.slug],
                set_={
                    "name": event.excluded.name,
                    "starts_at": event.excluded.starts_at,
                    "ends_at": event.excluded.ends_at,
                },
            ).returning(SaleEvent.id)
        )
        await session.execute(
            delete(SaleEventStore).where(SaleEventStore.sale_event_id == event_id)
        )
        if e["stores"]:
            await session.execute(
                insert(SaleEventStore).values(
                    [
                        {"sale_event_id": event_id, "store_id": store_ids[slug]}
                        for slug in e["stores"]
                    ]
                )
            )


async def main() -> None:
    engine = get_engine()
    async with make_sessionmaker(engine)() as session, session.begin():
        await seed(session)
    await engine.dispose()
    print(
        f"Seeded {len(CATEGORIES)} top-level categories, {len(STORES)} store(s) "
        f"and {len(SALE_EVENTS)} sale event(s)."
    )


if __name__ == "__main__":
    asyncio.run(main())
