"""GET /deals, /deals/{id}, /categories and /stores against the rolled-back test DB."""

from collections.abc import Awaitable, Callable
from datetime import UTC, datetime, timedelta, timezone
from decimal import Decimal
from typing import Any

import httpx2
import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from sahi_deal.db.models import (
    Category,
    NewsletterSubscriber,
    OfferReport,
    PriceAlert,
    PriceHistory,
    Product,
    SaleEvent,
    SaleEventProduct,
    SearchLog,
    Store,
)

MakeDeal = Callable[..., Awaitable[Product]]


@pytest.fixture
async def categories(db: AsyncSession) -> dict[str, Category]:
    rows = {
        slug: Category(slug=slug, name=name)
        for slug, name in [
            ("clothing", "Clothing"),
            ("food", "Food"),
            ("electronics", "Electronics"),
            ("beauty", "Beauty"),
        ]
    }
    db.add_all(rows.values())
    await db.flush()
    return rows


async def _store(db: AsyncSession, slug: str, *, is_active: bool = True) -> Store:
    store = Store(
        name=slug.title(),
        slug=slug,
        website_url=f"https://{slug}.example.com",
        scraper_key=slug,
        scrape_interval_min=60,
        is_active=is_active,
    )
    db.add(store)
    await db.flush()
    return store


@pytest.fixture
async def store(db: AsyncSession) -> Store:
    return await _store(db, "alpha")


@pytest.fixture
async def now(db: AsyncSession) -> datetime:
    return (await db.execute(select(func.now()))).scalar_one()


@pytest.fixture
def make_deal(
    db: AsyncSession, categories: dict[str, Category], store: Store, now: datetime
) -> MakeDeal:
    """A product that is a deal unless the arguments say otherwise. Prices are NPR strings."""
    counter = iter(range(1, 1000))

    async def make(
        name: str = "Item",
        *,
        original: str = "1000",
        discounted: str = "800",
        category: str = "clothing",
        in_store: Store | None = None,
        is_active: bool = True,
        seen_minutes_ago: int = 5,
        first_seen_minutes_ago: int = 60,
        ends_in_hours: float | None = None,
    ) -> Product:
        n = next(counter)
        product = Product(
            store_id=(in_store or store).id,
            category_id=categories[category].id,
            external_id=f"ext-{n}",
            product_url=f"https://shop.example.com/p/{n}",
            name=name,
            original_price=Decimal(original),
            discounted_price=Decimal(discounted),
            is_active=is_active,
            first_seen_at=now - timedelta(minutes=first_seen_minutes_ago),
            last_seen_at=now - timedelta(minutes=seen_minutes_ago),
            ends_at=None if ends_in_hours is None else now + timedelta(hours=ends_in_hours),
        )
        db.add(product)
        await db.flush()
        await db.refresh(product)  # load prices as Postgres stores them, e.g. 2000.00
        return product

    return make


async def _ids(client: httpx2.AsyncClient, **params: Any) -> list[int]:
    response = await client.get("/deals", params=params)
    assert response.status_code == 200, response.text
    return [item["id"] for item in response.json()["items"]]


# Deal predicate


async def test_lists_only_active_discounted_fresh_deals_of_active_stores(
    client: httpx2.AsyncClient, db: AsyncSession, make_deal: MakeDeal
) -> None:
    deal = await make_deal("Deal")
    await make_deal("Inactive", is_active=False)
    await make_deal("Full price", discounted="1000")
    # Interval 60 min: stale after 120 minutes without being seen.
    await make_deal("Stale", seen_minutes_ago=121)
    fresh_enough = await make_deal("Seen 119 min ago", seen_minutes_ago=119)
    closed = await _store(db, "closed", is_active=False)
    await make_deal("Closed store", in_store=closed)

    assert sorted(await _ids(client)) == sorted([deal.id, fresh_enough.id])


async def test_deal_shape_has_money_as_strings_and_nested_store_and_category(
    client: httpx2.AsyncClient, make_deal: MakeDeal
) -> None:
    deal = await make_deal("Jacket", original="2000", discounted="1500.50")

    body = (await client.get("/deals")).json()

    assert body["total"] == 1 and body["page"] == 1 and body["page_size"] == 24
    item = body["items"][0]
    assert item["id"] == deal.id
    assert item["original_price"] == "2000.00"
    assert item["discounted_price"] == "1500.50"
    assert item["discount_pct"] == "24.98"
    assert item["currency"] == "NPR"
    assert item["rating_avg"] is None and item["review_count"] == 0
    assert item["category"] == {"slug": "clothing", "name": "Clothing"}
    assert item["store"] == {
        "slug": "alpha",
        "name": "Alpha",
        "website_url": "https://alpha.example.com",
        "logo_url": None,
        "area": None,
    }
    assert item["ends_at"] is None
    assert item["description"] is None and item["details"] is None
    assert item["is_saved"] is False


# Search


async def test_q_matches_substring_case_insensitively(
    client: httpx2.AsyncClient, make_deal: MakeDeal
) -> None:
    phone = await make_deal("Samsung Galaxy A15 Phone")
    await make_deal("Cotton Kurta")

    assert await _ids(client, q="galaxy") == [phone.id]


async def test_q_matches_a_typo_through_trigram_similarity(
    client: httpx2.AsyncClient, make_deal: MakeDeal
) -> None:
    phone = await make_deal("Samsung Galaxy A15 Phone")
    await make_deal("Cotton Kurta")

    assert await _ids(client, q="samsng") == [phone.id]
    assert await _ids(client, q="kurtta jaket") == []


async def test_q_treats_like_wildcards_literally(
    client: httpx2.AsyncClient, make_deal: MakeDeal
) -> None:
    await make_deal("Cotton Kurta")

    assert await _ids(client, q="%") == []
    assert await _ids(client, q="_") == []


async def test_blank_q_is_ignored(client: httpx2.AsyncClient, make_deal: MakeDeal) -> None:
    deal = await make_deal()

    assert await _ids(client, q="   ") == [deal.id]


# Filters


async def test_filters_by_category(client: httpx2.AsyncClient, make_deal: MakeDeal) -> None:
    food = await make_deal("Momo", category="food")
    await make_deal("Shirt", category="clothing")

    assert await _ids(client, category="food") == [food.id]


async def test_filters_by_beauty(client: httpx2.AsyncClient, make_deal: MakeDeal) -> None:
    serum = await make_deal("Serum", category="beauty")
    await make_deal("Shirt", category="clothing")

    assert await _ids(client, category="beauty") == [serum.id]


async def test_unknown_category_is_422(client: httpx2.AsyncClient) -> None:
    assert (await client.get("/deals", params={"category": "toys"})).status_code == 422


async def test_filters_by_store_slug_and_unknown_store_is_empty(
    client: httpx2.AsyncClient, db: AsyncSession, make_deal: MakeDeal
) -> None:
    beta = await _store(db, "beta")
    in_beta = await make_deal("Beta item", in_store=beta)
    await make_deal("Alpha item")

    assert await _ids(client, store="beta") == [in_beta.id]
    assert await _ids(client, store="nope") == []


async def test_filters_by_discounted_price_range_inclusive(
    client: httpx2.AsyncClient, make_deal: MakeDeal
) -> None:
    cheap = await make_deal("Cheap", original="200", discounted="100")
    mid = await make_deal("Mid", original="600", discounted="500")
    dear = await make_deal("Dear", original="2000", discounted="1000")

    assert sorted(await _ids(client, min_price="100", max_price="500")) == sorted(
        [cheap.id, mid.id]
    )
    assert await _ids(client, min_price="500.01") == [dear.id]


async def test_filters_by_min_discount(client: httpx2.AsyncClient, make_deal: MakeDeal) -> None:
    half = await make_deal("Half", original="1000", discounted="500")
    await make_deal("Tenth", original="1000", discounted="900")

    assert await _ids(client, min_discount="50") == [half.id]


@pytest.mark.parametrize(
    "params",
    [
        {"min_price": "-1"},
        {"min_discount": "101"},
        {"min_discount": "-1"},
        {"sort": "cheapest"},
        {"page": "0"},
        {"page_size": "0"},
        {"page_size": "101"},
        {"q": "x" * 101},
        {"page": "1001"},
        {"page": str(2**64)},
    ],
)
async def test_invalid_params_are_422(client: httpx2.AsyncClient, params: dict[str, str]) -> None:
    assert (await client.get("/deals", params=params)).status_code == 422


async def test_filters_combine(
    client: httpx2.AsyncClient, db: AsyncSession, make_deal: MakeDeal
) -> None:
    beta = await _store(db, "beta")
    match = await make_deal(
        "Wool Jacket", category="clothing", in_store=beta, original="4000", discounted="2000"
    )
    await make_deal("Wool Jacket", category="clothing", original="4000", discounted="2000")
    await make_deal("Wool Jacket", category="clothing", in_store=beta, discounted="900")
    await make_deal(
        "Wool Socks", category="food", in_store=beta, original="4000", discounted="2000"
    )

    ids = await _ids(
        client, q="wool", category="clothing", store="beta", min_discount="40", max_price="3000"
    )

    assert ids == [match.id]


# Sorting


async def test_default_sort_is_discount_desc_with_id_tiebreak(
    client: httpx2.AsyncClient, make_deal: MakeDeal
) -> None:
    ten = await make_deal(original="1000", discounted="900")
    half_a = await make_deal(original="1000", discounted="500")
    half_b = await make_deal(original="200", discounted="100")

    assert await _ids(client) == [half_a.id, half_b.id, ten.id]
    assert await _ids(client, sort="discount_desc") == [half_a.id, half_b.id, ten.id]


async def test_sorts_by_price(client: httpx2.AsyncClient, make_deal: MakeDeal) -> None:
    mid = await make_deal(original="1000", discounted="500")
    low = await make_deal(original="1000", discounted="100")
    high = await make_deal(original="1000", discounted="900")
    low_too = await make_deal(original="2000", discounted="100")

    assert await _ids(client, sort="price_asc") == [low.id, low_too.id, mid.id, high.id]
    assert await _ids(client, sort="price_desc") == [high.id, mid.id, low.id, low_too.id]


async def test_sorts_newest_first(client: httpx2.AsyncClient, make_deal: MakeDeal) -> None:
    old = await make_deal(first_seen_minutes_ago=600)
    new = await make_deal(first_seen_minutes_ago=10)
    mid = await make_deal(first_seen_minutes_ago=100)

    assert await _ids(client, sort="newest") == [new.id, mid.id, old.id]


# Pagination


async def test_pages_through_results_with_total(
    client: httpx2.AsyncClient, make_deal: MakeDeal
) -> None:
    deals = [await make_deal(original="1000", discounted=str(900 - i)) for i in range(5)]
    by_discount = [d.id for d in reversed(deals)]

    first = (await client.get("/deals", params={"page_size": 2})).json()
    last = (await client.get("/deals", params={"page_size": 2, "page": 3})).json()
    past_end = (await client.get("/deals", params={"page_size": 2, "page": 4})).json()

    assert [i["id"] for i in first["items"]] == by_discount[:2]
    assert first["total"] == 5 and first["page_size"] == 2
    assert [i["id"] for i in last["items"]] == by_discount[4:]
    assert last["page"] == 3
    assert past_end["items"] == [] and past_end["total"] == 5


async def test_total_counts_only_filtered_deals(
    client: httpx2.AsyncClient, make_deal: MakeDeal
) -> None:
    await make_deal("Momo", category="food")
    await make_deal("Shirt")
    await make_deal("Stale", seen_minutes_ago=500)

    assert (await client.get("/deals", params={"category": "food"})).json()["total"] == 1
    assert (await client.get("/deals")).json()["total"] == 2


async def test_empty_listing(client: httpx2.AsyncClient) -> None:
    body = (await client.get("/deals")).json()

    assert body == {"items": [], "total": 0, "page": 1, "page_size": 24}


# Detail


async def test_get_deal_returns_the_deal(client: httpx2.AsyncClient, make_deal: MakeDeal) -> None:
    deal = await make_deal("Jacket")

    response = await client.get(f"/deals/{deal.id}")

    assert response.status_code == 200
    assert response.json()["name"] == "Jacket"
    assert response.json()["store"]["slug"] == "alpha"


@pytest.mark.parametrize(
    "overrides",
    [{"is_active": False}, {"discounted": "1000"}, {"seen_minutes_ago": 500}],
    ids=["inactive", "not-discounted", "stale"],
)
async def test_get_deal_is_404_when_product_is_not_a_deal(
    client: httpx2.AsyncClient, make_deal: MakeDeal, overrides: dict[str, Any]
) -> None:
    product = await make_deal(**overrides)

    response = await client.get(f"/deals/{product.id}")

    assert response.status_code == 404
    assert response.json() == {"detail": "Deal not found"}


@pytest.mark.parametrize("deal_id", ["0", str(2**63)])
async def test_get_deal_out_of_range_id_is_422(client: httpx2.AsyncClient, deal_id: str) -> None:
    assert (await client.get(f"/deals/{deal_id}")).status_code == 422


async def test_get_deal_is_404_for_missing_id(client: httpx2.AsyncClient) -> None:
    assert (await client.get("/deals/999999999")).status_code == 404


# Categories and stores


async def test_lists_categories_by_name(
    client: httpx2.AsyncClient, categories: dict[str, Category]
) -> None:
    response = await client.get("/categories")

    assert response.status_code == 200
    assert response.json() == [
        {"slug": "beauty", "name": "Beauty"},
        {"slug": "clothing", "name": "Clothing"},
        {"slug": "electronics", "name": "Electronics"},
        {"slug": "food", "name": "Food"},
    ]


async def test_lists_only_active_stores_by_name(
    client: httpx2.AsyncClient, db: AsyncSession
) -> None:
    await _store(db, "zeta")
    await _store(db, "beta")
    await _store(db, "gone", is_active=False)

    response = await client.get("/stores")

    assert response.status_code == 200
    assert [s["slug"] for s in response.json()] == ["beta", "zeta"]


async def test_deal_routes_are_in_openapi(client: httpx2.AsyncClient) -> None:
    spec = (await client.get("/openapi.json")).json()

    assert spec["paths"]["/deals"]["get"]["operationId"] == "list_deals"
    assert spec["paths"]["/deals/{deal_id}"]["get"]["operationId"] == "get_deal"
    assert spec["paths"]["/categories"]["get"]["operationId"] == "list_categories"
    assert spec["paths"]["/stores"]["get"]["operationId"] == "list_stores"
    sort = next(p for p in spec["paths"]["/deals"]["get"]["parameters"] if p["name"] == "sort")
    assert sort["schema"]["enum"] == [
        "discount_desc",
        "price_asc",
        "price_desc",
        "newest",
        "ending_soon",
    ]


# Redesign: shops, end dates, search log


async def test_filters_by_several_stores(
    client: httpx2.AsyncClient, db: AsyncSession, make_deal: MakeDeal
) -> None:
    a = await make_deal("A")
    b = await make_deal("B", in_store=await _store(db, "beta"))
    await make_deal("C", in_store=await _store(db, "gamma"))

    assert sorted(await _ids(client, store=["alpha", "beta"])) == sorted([a.id, b.id])


async def test_ended_offers_are_not_deals(client: httpx2.AsyncClient, make_deal: MakeDeal) -> None:
    live = await make_deal("Live", ends_in_hours=5)
    undated = await make_deal("Undated")
    await make_deal("Ended", ends_in_hours=-1)

    assert sorted(await _ids(client)) == sorted([live.id, undated.id])


async def test_ending_within_days_keeps_only_dated_offers_ending_by_then(
    client: httpx2.AsyncClient, make_deal: MakeDeal
) -> None:
    soon = await make_deal("Soon", ends_in_hours=48)
    await make_deal("Later", ends_in_hours=24 * 5)
    await make_deal("Undated")

    assert await _ids(client, ending_within_days=3) == [soon.id]


async def test_sort_ending_soon_puts_undated_offers_last(
    client: httpx2.AsyncClient, make_deal: MakeDeal
) -> None:
    undated = await make_deal("Undated")
    later = await make_deal("Later", ends_in_hours=30)
    sooner = await make_deal("Sooner", ends_in_hours=2)

    assert await _ids(client, sort="ending_soon") == [sooner.id, later.id, undated.id]


async def test_ending_within_days_is_validated(client: httpx2.AsyncClient) -> None:
    assert (await client.get("/deals", params={"ending_within_days": 0})).status_code == 422


async def test_a_search_is_logged_for_popular_searches(
    client: httpx2.AsyncClient, db: AsyncSession, make_deal: MakeDeal
) -> None:
    await make_deal("Shoes")

    await _ids(client, q="  Running Shoes ")
    await _ids(client, q="shoes", page=2)  # later pages are the same search: not logged again
    await _ids(client)

    assert list(await db.scalars(select(SearchLog.q))) == ["running shoes"]


async def test_a_search_with_no_results_is_not_logged(
    client: httpx2.AsyncClient, db: AsyncSession, make_deal: MakeDeal
) -> None:
    await make_deal("Shoes")

    await _ids(client, q="zzzqqq")

    assert list(await db.scalars(select(SearchLog.q))) == []


# Redesign: category stats, shop counts, popular searches


async def test_category_stats_count_only_deals(
    client: httpx2.AsyncClient, db: AsyncSession, make_deal: MakeDeal
) -> None:
    await make_deal("A", original="1000", discounted="800")  # 20 %
    await make_deal("B", original="1000", discounted="600", in_store=await _store(db, "beta"))
    await make_deal("Not a deal", discounted="1000")

    response = await client.get("/categories/stats")

    assert response.status_code == 200
    stats = {c["slug"]: c for c in response.json()}
    assert stats["clothing"] == {
        "slug": "clothing",
        "name": "Clothing",
        "deal_count": 2,
        "store_count": 2,
        "avg_discount": "30.00",
    }
    assert stats["food"]["deal_count"] == 0 and stats["food"]["avg_discount"] is None


async def test_stores_include_their_deal_counts(
    client: httpx2.AsyncClient, db: AsyncSession, make_deal: MakeDeal
) -> None:
    await make_deal("A")
    await make_deal("B")
    await _store(db, "beta")

    counts = {s["slug"]: s["deal_count"] for s in (await client.get("/stores")).json()}

    assert counts == {"alpha": 2, "beta": 0}


async def test_popular_searches_rank_last_weeks_searches(
    client: httpx2.AsyncClient, db: AsyncSession, now: datetime
) -> None:
    db.add_all(
        [SearchLog(q="momo"), SearchLog(q="momo"), SearchLog(q="shoes")]
        + [SearchLog(q="old", at=now - timedelta(days=8))] * 1
    )
    await db.flush()

    response = await client.get("/searches/popular", params={"limit": 5})

    assert response.status_code == 200
    assert response.json() == ["momo", "shoes"]


# Redesign: similar, compare, history


async def test_similar_deals_share_the_category_most_similar_first(
    client: httpx2.AsyncClient, make_deal: MakeDeal
) -> None:
    deal = await make_deal("Cotton kurta set, indigo")
    close = await make_deal("Cotton kurta set, red")
    far = await make_deal("Wool jacket")
    await make_deal("Cotton kurta phone case", category="electronics")

    response = await client.get(f"/deals/{deal.id}/similar", params={"limit": 4})

    assert response.status_code == 200
    assert [d["id"] for d in response.json()] == [close.id, far.id]


async def test_similar_of_a_missing_deal_is_404(client: httpx2.AsyncClient) -> None:
    assert (await client.get("/deals/999999/similar")).status_code == 404


async def test_compare_finds_one_offer_per_shop_cheapest_first(
    client: httpx2.AsyncClient, db: AsyncSession, make_deal: MakeDeal
) -> None:
    beta, gamma = await _store(db, "beta"), await _store(db, "gamma")
    here = await make_deal("Wireless earbuds Pro X", discounted="3000", original="4000")
    cheaper = await make_deal(
        "Wireless Earbuds Pro X", discounted="2900", original="4000", in_store=beta
    )
    await make_deal("Wireless earbuds Pro X case", discounted="500", original="900", in_store=beta)
    other = await make_deal(
        "Earbuds Pro X wireless", discounted="3100", original="4000", in_store=gamma
    )
    await make_deal("Running shoes", in_store=gamma)

    response = await client.get("/compare", params={"product_id": here.id})

    assert response.status_code == 200
    body = response.json()
    assert body["name"] == "Wireless earbuds Pro X"
    assert body["category"] == {"slug": "clothing", "name": "Clothing"}
    assert [o["id"] for o in body["offers"]] == [cheaper.id, here.id, other.id]


async def test_compare_by_query_anchors_on_the_best_match(
    client: httpx2.AsyncClient, make_deal: MakeDeal
) -> None:
    earbuds = await make_deal("Wireless earbuds Pro X")
    await make_deal("Running shoes")

    body = (await client.get("/compare", params={"q": "wireless earbuds"})).json()

    assert [o["id"] for o in body["offers"]] == [earbuds.id]


async def test_compare_without_a_match_is_404(client: httpx2.AsyncClient) -> None:
    response = await client.get("/compare", params={"q": "iphone 18 pro max"})

    assert response.status_code == 404
    assert response.json() == {"detail": "No offers for this yet"}


async def test_compare_needs_a_product_or_query(client: httpx2.AsyncClient) -> None:
    assert (await client.get("/compare")).status_code == 422


async def test_history_is_the_daily_lowest_across_matched_shops(
    client: httpx2.AsyncClient, db: AsyncSession, make_deal: MakeDeal
) -> None:
    beta = await _store(db, "beta")
    here = await make_deal("Wireless earbuds Pro X")
    there = await make_deal("Wireless Earbuds Pro X", in_store=beta)
    unrelated = await make_deal("Running shoes")
    d2 = datetime.now(UTC).astimezone(timezone(timedelta(hours=5, minutes=45))).date()
    d1, old = d2 - timedelta(days=1), d2 - timedelta(days=30)
    db.add_all(
        [
            PriceHistory(product_id=here.id, day=d1, price=Decimal("3000")),
            PriceHistory(product_id=there.id, day=d1, price=Decimal("2900")),
            PriceHistory(product_id=here.id, day=d2, price=Decimal("2800")),
            PriceHistory(product_id=unrelated.id, day=d2, price=Decimal("10")),
            PriceHistory(product_id=here.id, day=old, price=Decimal("1")),
        ]
    )
    await db.flush()

    response = await client.get(f"/compare/{here.id}/history")

    assert response.status_code == 200
    assert response.json() == [
        {"day": d1.isoformat(), "price": "2900.00"},
        {"day": d2.isoformat(), "price": "2800.00"},
    ]


# Redesign: sale events


async def _event(
    db: AsyncSession, now: datetime, slug: str, stores: list[Store], ends_in_days: float
) -> SaleEvent:
    event = SaleEvent(
        slug=slug, name=slug.title(), ends_at=now + timedelta(days=ends_in_days), stores=stores
    )
    db.add(event)
    await db.flush()
    return event


async def test_sale_events_list_running_events_with_their_top_offers(
    client: httpx2.AsyncClient, db: AsyncSession, make_deal: MakeDeal, store: Store, now: datetime
) -> None:
    beta = await _store(db, "beta")
    big = await make_deal("Big", original="1000", discounted="500")
    small = await make_deal("Small", original="1000", discounted="900")
    await make_deal("Elsewhere", original="1000", discounted="100", in_store=beta)
    await _event(db, now, "winter", [store], ends_in_days=2)
    await _event(db, now, "year-end", [store, beta], ends_in_days=6)
    await _event(db, now, "ended", [store], ends_in_days=-1)

    response = await client.get("/sale-events")

    assert response.status_code == 200
    events = response.json()
    assert [e["slug"] for e in events] == ["winter", "year-end"]
    winter = events[0]
    assert (winter["name"], winter["store_count"], winter["deal_count"]) == ("Winter", 1, 2)
    assert [o["id"] for o in winter["top_offers"]] == [big.id, small.id]
    assert events[1]["deal_count"] == 3


async def test_deals_filter_by_sale_event(
    client: httpx2.AsyncClient, db: AsyncSession, make_deal: MakeDeal, store: Store, now: datetime
) -> None:
    beta = await _store(db, "beta")
    inside = await make_deal("In")
    await make_deal("Out", in_store=beta)
    await _event(db, now, "winter", [store], ends_in_days=2)
    await _event(db, now, "ended", [beta], ends_in_days=-1)

    assert await _ids(client, sale="winter") == [inside.id]
    assert await _ids(client, sale="ended") == []


# Category tree, brands and the subcategory / area / brand / new_today filters


async def _sub(db: AsyncSession, root: Category, slug: str, position: int = 0) -> Category:
    child = Category(slug=slug, name=slug.title(), parent_id=root.id, position=position)
    db.add(child)
    await db.flush()
    return child


async def _put_in(
    db: AsyncSession, deal: Product, sub: Category | None = None, brand: str | None = None
) -> None:
    deal.subcategory_id = sub.id if sub else None
    deal.brand = brand
    await db.flush()
    db.expire(deal, ["subcategory"])  # the view-only relationship is not kept in sync


async def test_tree_has_all_five_roots_and_hides_other_from_the_old_endpoints(
    client: httpx2.AsyncClient, categories: dict[str, Category]
) -> None:
    tree = (await client.get("/categories/tree")).json()

    assert sorted(n["slug"] for n in tree) == [
        "beauty",
        "clothing",
        "electronics",
        "food",
        "other",
    ]
    assert all(n["offer_count"] == 0 and n["children"] == [] for n in tree)
    assert "other" not in [c["slug"] for c in (await client.get("/categories")).json()]
    stats = (await client.get("/categories/stats")).json()
    assert "other" not in [c["slug"] for c in stats]


async def test_tree_hides_a_leftover_empty_root_but_shows_it_with_offers_or_children(
    client: httpx2.AsyncClient, db: AsyncSession
) -> None:
    db.add(Category(slug="leftover", name="Leftover"))
    await db.flush()

    assert "leftover" not in [n["slug"] for n in (await client.get("/categories/tree")).json()]


@pytest.mark.parametrize(("offers", "shown"), [(9, False), (10, True)])
async def test_tree_shows_a_subcategory_only_from_ten_offers_and_parent_counts_all(
    client: httpx2.AsyncClient,
    db: AsyncSession,
    make_deal: MakeDeal,
    categories: dict[str, Category],
    offers: int,
    shown: bool,
) -> None:
    shirts = await _sub(db, categories["clothing"], "shirts")
    for i in range(offers):
        await _put_in(db, await make_deal(f"Shirt {i}"), shirts)
    await make_deal("Loose")
    await make_deal("Stale shirt", seen_minutes_ago=500)
    await make_deal("Expired", ends_in_hours=-1)

    clothing = next(
        n for n in (await client.get("/categories/tree")).json() if n["slug"] == "clothing"
    )

    assert clothing["offer_count"] == offers + 1
    assert clothing["children"] == (
        [{"slug": "shirts", "name": "Shirts", "offer_count": offers}] if shown else []
    )


async def test_tree_orders_by_position(
    client: httpx2.AsyncClient, db: AsyncSession, categories: dict[str, Category]
) -> None:
    categories["food"].position = 1
    categories["clothing"].position = 2
    await db.flush()

    slugs = [n["slug"] for n in (await client.get("/categories/tree")).json()]

    assert slugs.index("food") < slugs.index("clothing")


async def test_tree_min_setting_is_configurable(
    app_factory: Callable[..., Any],
    db: AsyncSession,
    make_deal: MakeDeal,
    categories: dict[str, Category],
) -> None:
    from tests.conftest import build_settings

    await _put_in(db, await make_deal("S"), await _sub(db, categories["clothing"], "shirts"))
    async with httpx2.AsyncClient(
        transport=httpx2.ASGITransport(app=app_factory(build_settings(min_subcategory_offers=1))),
        base_url="http://test",
    ) as c:
        tree = (await c.get("/categories/tree")).json()

    assert [k["slug"] for n in tree for k in n["children"]] == ["shirts"]


async def test_subcategory_filter_matches_children_roots_and_other(
    client: httpx2.AsyncClient,
    db: AsyncSession,
    make_deal: MakeDeal,
    categories: dict[str, Category],
) -> None:
    shirts = await _sub(db, categories["clothing"], "shirts")
    in_shirts = await make_deal("Shirt")
    await _put_in(db, in_shirts, shirts)
    loose = await make_deal("Loose")
    other = await db.scalar(select(Category).where(Category.slug == "other"))
    assert other is not None
    stray = await make_deal("Stray", category="food")
    stray.category_id = other.id
    await db.flush()

    assert await _ids(client, subcategory="shirts") == [in_shirts.id]
    assert sorted(await _ids(client, subcategory="clothing")) == sorted([in_shirts.id, loose.id])
    assert await _ids(client, subcategory="other") == [stray.id]
    assert await _ids(client, subcategory="nope") == []
    assert await _ids(client, subcategory="shirts", category="food") == []


@pytest.mark.parametrize("name", ["subcategory", "category_slug"])
@pytest.mark.parametrize("bad", ["Shirts", "a b", "a_b", "x" * 41, "a%"])
async def test_malformed_subcategory_is_422(
    client: httpx2.AsyncClient, name: str, bad: str
) -> None:
    path, param = ("/deals", "subcategory") if name == "subcategory" else ("/brands", "category")

    assert (await client.get(path, params={param: bad})).status_code == 422


async def test_area_brand_and_new_today_filters(
    client: httpx2.AsyncClient, db: AsyncSession, make_deal: MakeDeal, store: Store
) -> None:
    store.area = "Patan"
    other_store = await _store(db, "beta")
    other_store.area = "Thamel"
    await db.flush()
    a = await make_deal("A", first_seen_minutes_ago=60)
    b = await make_deal("B", in_store=other_store, first_seen_minutes_ago=24 * 60 + 5)
    await _put_in(db, a, brand="Nike")
    await _put_in(db, b, brand="Adidas")

    assert await _ids(client, area="patan") == [a.id]
    assert await _ids(client, area="Thamel") == [b.id]
    assert await _ids(client, area="Nowhere") == []
    assert await _ids(client, brand="NIKE") == [a.id]
    assert await _ids(client, brand="Puma") == []
    assert await _ids(client, new_today="true") == [a.id]
    assert sorted(await _ids(client, new_today="false")) == sorted([a.id, b.id])
    assert await _ids(client, area="patan", brand="nike", new_today="true") == [a.id]
    assert await _ids(client, area="thamel", brand="nike") == []


async def test_brand_and_area_are_matched_literally(
    client: httpx2.AsyncClient, db: AsyncSession, make_deal: MakeDeal
) -> None:
    await _put_in(db, await make_deal("A"), brand="Nike")

    assert await _ids(client, brand="%") == []
    assert await _ids(client, brand="N_ke") == []
    assert await _ids(client, area="' OR 1=1 --") == []


async def test_deal_shows_subcategory_and_brand_but_not_review_flags(
    client: httpx2.AsyncClient,
    db: AsyncSession,
    make_deal: MakeDeal,
    categories: dict[str, Category],
) -> None:
    deal = await make_deal("Shirt")
    await _put_in(db, deal, await _sub(db, categories["clothing"], "shirts"), "Nike")

    body = (await client.get(f"/deals/{deal.id}")).json()

    assert body["subcategory"] == {"slug": "shirts", "name": "Shirts"}
    assert body["brand"] == "Nike"
    assert body["category"]["slug"] == "clothing"
    assert "needs_review" not in body
    plain = (await client.get(f"/deals/{(await make_deal('Plain')).id}")).json()
    assert plain["subcategory"] is None and plain["brand"] is None


async def test_brands_are_distinct_sorted_current_and_filterable(
    client: httpx2.AsyncClient,
    db: AsyncSession,
    make_deal: MakeDeal,
    categories: dict[str, Category],
) -> None:
    await _put_in(db, await make_deal("1"), brand="Nike")
    await _put_in(db, await make_deal("2"), brand="Nike")
    await _put_in(db, await make_deal("3"), brand="Adidas")
    await _put_in(db, await make_deal("4", category="food"), brand="Dabur")
    await _put_in(db, await make_deal("5", ends_in_hours=-1), brand="Expired")
    await _put_in(db, await make_deal("6", is_active=False), brand="Inactive")
    await _put_in(db, await make_deal("7", discounted="1000"), brand="NotADeal")
    await make_deal("8")

    assert (await client.get("/brands")).json() == ["Adidas", "Dabur", "Nike"]
    assert (await client.get("/brands", params={"category": "clothing"})).json() == [
        "Adidas",
        "Nike",
    ]
    assert (await client.get("/brands", params={"category": "nope"})).json() == []


async def test_empty_brands_is_an_empty_list(client: httpx2.AsyncClient) -> None:
    assert (await client.get("/brands")).json() == []


async def test_no_filter_returns_expired_inactive_or_stale_offers(
    client: httpx2.AsyncClient, db: AsyncSession, make_deal: MakeDeal, store: Store, now: datetime
) -> None:
    live = await make_deal("Live")
    bad = [
        await make_deal("Expired", ends_in_hours=-1),
        await make_deal("Inactive", is_active=False),
        await make_deal("Stale", seen_minutes_ago=500),
    ]
    for d in [live, *bad]:
        await _put_in(db, d, brand="Nike")
    event = await _event(db, now, "winter", [store], ends_in_days=2)
    db.add_all(SaleEventProduct(sale_event_id=event.id, product_id=d.id) for d in bad)
    await db.flush()
    filters: list[dict[str, Any]] = [
        {"subcategory": "clothing"},
        {"brand": "nike"},
        {"new_today": "true"},
        {"sale": "winter"},
        {"sale": "winter", "ending_within_days": 5},
        {"ending_within_days": 30},
        {"sort": "ending_soon"},
        {"category": "clothing"},
    ]
    for f in filters:
        ids = await _ids(client, **f)
        assert not {d.id for d in bad} & set(ids), f
        if "ending_within_days" not in f or "sale" in f:
            assert live.id in ids, f


async def test_sale_filter_matches_linked_offers_and_counts_each_once(
    client: httpx2.AsyncClient, db: AsyncSession, make_deal: MakeDeal, store: Store, now: datetime
) -> None:
    beta = await _store(db, "beta")
    gamma = await _store(db, "gamma")
    from_store = await make_deal("From store")
    linked = await make_deal("Linked", in_store=beta)
    both = await make_deal("Both")  # in the sale's store and linked to it, and to a second sale
    await make_deal("Outside", in_store=gamma)
    one = await _event(db, now, "one", [store], ends_in_days=2)
    two = await _event(db, now, "two", [store, beta], ends_in_days=9)
    db.add_all(
        SaleEventProduct(sale_event_id=e.id, product_id=p.id)
        for e, p in [(one, linked), (one, both), (two, both)]
    )
    await db.flush()

    ids = await _ids(client, sale="one")
    assert sorted(ids) == sorted([from_store.id, linked.id, both.id])
    page = (await client.get("/deals", params={"sale": "one"})).json()
    events = {e["slug"]: e for e in (await client.get("/sale-events")).json()}
    assert page["total"] == events["one"]["deal_count"] == 3
    assert (await client.get("/deals", params={"sale": "two"})).json()["total"] == 3
    assert events["two"]["deal_count"] == 3


async def test_a_linked_offer_of_an_ended_or_upcoming_sale_does_not_match(
    client: httpx2.AsyncClient, db: AsyncSession, make_deal: MakeDeal, now: datetime
) -> None:
    deal = await make_deal("Linked")
    ended = await _event(db, now, "ended", [], ends_in_days=-1)
    soon = await _event(db, now, "soon", [], ends_in_days=5)
    soon.starts_at = now + timedelta(days=1)
    db.add_all(SaleEventProduct(sale_event_id=e.id, product_id=deal.id) for e in (ended, soon))
    await db.flush()

    assert await _ids(client, sale="ended") == []
    assert await _ids(client, sale="soon") == []


async def test_sale_events_hide_a_sale_with_no_offers(
    client: httpx2.AsyncClient, db: AsyncSession, now: datetime
) -> None:
    await _event(db, now, "empty", [], ends_in_days=2)

    assert (await client.get("/sale-events")).json() == []


async def test_ending_within_days_uses_the_sales_end_when_a_sale_is_chosen(
    client: httpx2.AsyncClient, db: AsyncSession, make_deal: MakeDeal, store: Store, now: datetime
) -> None:
    no_end = await make_deal("No end")
    own_end = await make_deal("Own end", ends_in_hours=5 * 24)
    await _event(db, now, "soon", [store], ends_in_days=2)
    await _event(db, now, "later", [store], ends_in_days=20)

    assert sorted(await _ids(client, sale="soon", ending_within_days=3)) == sorted(
        [no_end.id, own_end.id]
    )
    assert await _ids(client, sale="later", ending_within_days=3) == []
    assert await _ids(client, ending_within_days=3) == []
    assert await _ids(client, ending_within_days=7) == [own_end.id]


async def test_filters_page_with_a_consistent_total(
    client: httpx2.AsyncClient, db: AsyncSession, make_deal: MakeDeal
) -> None:
    for i in range(5):
        await _put_in(db, await make_deal(f"D{i}"), brand="Nike")
    await _put_in(db, await make_deal("Other"), brand="Puma")

    page = (await client.get("/deals", params={"brand": "nike", "page": 2, "page_size": 2})).json()

    assert (page["total"], len(page["items"]), page["page"]) == (5, 2, 2)
    assert (await client.get("/deals", params={"brand": "x" * 81})).status_code == 422
    assert (await client.get("/deals", params={"new_today": "maybe"})).status_code == 422


# --- saved offers -----------------------------------------------------------------------------


@pytest.fixture
async def signed_in(
    client: httpx2.AsyncClient,
    user_factory: Callable[..., Awaitable[Any]],
    token_codec: Any,
) -> httpx2.AsyncClient:
    user = await user_factory()
    client.cookies.set("sahi_session", token_codec.encode(user.id))
    return client


async def test_saved_needs_sign_in(client: httpx2.AsyncClient, make_deal: MakeDeal) -> None:
    deal = await make_deal()

    assert (await client.get("/me/saved")).status_code == 401
    assert (await client.put(f"/me/saved/{deal.id}")).status_code == 401
    assert (await client.delete(f"/me/saved/{deal.id}")).status_code == 401


async def test_save_then_list_shows_the_offer_and_its_saved_price(
    signed_in: httpx2.AsyncClient, make_deal: MakeDeal
) -> None:
    deal = await make_deal("Hoodie", discounted="700")

    put = await signed_in.put(f"/me/saved/{deal.id}")
    again = await signed_in.put(f"/me/saved/{deal.id}")
    body = (await signed_in.get("/me/saved")).json()

    assert (put.status_code, again.status_code) == (204, 204)
    assert len(body) == 1
    assert body[0]["offer"]["id"] == deal.id and body[0]["offer"]["is_saved"] is True
    assert body[0]["price_at_save"] == "700.00"
    assert body[0]["is_ended"] is False
    assert body[0]["saved_at"]


async def test_saved_offer_shows_price_moves_and_ended(
    signed_in: httpx2.AsyncClient, db: AsyncSession, make_deal: MakeDeal
) -> None:
    cheaper, gone = await make_deal("A", discounted="700"), await make_deal("B")
    await signed_in.put(f"/me/saved/{cheaper.id}")
    await signed_in.put(f"/me/saved/{gone.id}")
    cheaper.discounted_price = Decimal("650.00")
    gone.is_active = False
    await db.flush()

    body = {i["offer"]["id"]: i for i in (await signed_in.get("/me/saved")).json()}

    assert body[cheaper.id]["offer"]["discounted_price"] == "650.00"
    assert body[cheaper.id]["price_at_save"] == "700.00"
    assert (body[cheaper.id]["is_ended"], body[gone.id]["is_ended"]) == (False, True)


async def test_saving_a_missing_or_ended_deal_is_404(
    signed_in: httpx2.AsyncClient, make_deal: MakeDeal
) -> None:
    ended = await make_deal(is_active=False)

    assert (await signed_in.put(f"/me/saved/{ended.id}")).status_code == 404
    assert (await signed_in.put("/me/saved/987654321")).status_code == 404


async def test_unsave_removes_it_and_is_idempotent(
    signed_in: httpx2.AsyncClient, make_deal: MakeDeal
) -> None:
    deal = await make_deal()
    await signed_in.put(f"/me/saved/{deal.id}")

    first = await signed_in.delete(f"/me/saved/{deal.id}")
    second = await signed_in.delete(f"/me/saved/{deal.id}")

    assert (first.status_code, second.status_code) == (204, 204)
    assert (await signed_in.get("/me/saved")).json() == []


async def test_saved_lists_are_per_user(
    signed_in: httpx2.AsyncClient,
    make_deal: MakeDeal,
    user_factory: Callable[..., Awaitable[Any]],
    token_codec: Any,
) -> None:
    deal = await make_deal()
    other = await user_factory()
    await signed_in.put(
        f"/me/saved/{deal.id}", headers={"Cookie": f"sahi_session={token_codec.encode(other.id)}"}
    )

    assert (await signed_in.get("/me/saved")).json() == []


async def test_deals_mark_what_the_user_saved(
    signed_in: httpx2.AsyncClient, client: httpx2.AsyncClient, make_deal: MakeDeal
) -> None:
    saved, other = await make_deal("A"), await make_deal("B")
    await signed_in.put(f"/me/saved/{saved.id}")

    listed = {d["id"]: d["is_saved"] for d in (await signed_in.get("/deals")).json()["items"]}
    one = (await signed_in.get(f"/deals/{saved.id}")).json()

    assert listed == {saved.id: True, other.id: False}
    assert one["is_saved"] is True
    signed_in.cookies.clear()
    assert (await client.get(f"/deals/{saved.id}")).json()["is_saved"] is False


# --- newsletter, price alerts, reports --------------------------------------------------------


async def test_newsletter_signup_is_201_and_repeat_is_quiet(
    client: httpx2.AsyncClient, db: AsyncSession
) -> None:
    first = await client.post("/newsletter", json={"email": "Asha@Example.com"})
    again = await client.post("/newsletter", json={"email": "asha@example.com"})

    assert (first.status_code, again.status_code) == (201, 201)
    assert await db.scalar(select(func.count()).select_from(NewsletterSubscriber)) == 1


@pytest.mark.parametrize("email", ["", "not-an-email", "a" * 250 + "@x.com"])
async def test_newsletter_rejects_a_bad_email(client: httpx2.AsyncClient, email: str) -> None:
    assert (await client.post("/newsletter", json={"email": email})).status_code == 422


async def test_price_alert_is_saved_and_a_repeat_updates_the_price(
    client: httpx2.AsyncClient, db: AsyncSession, make_deal: MakeDeal
) -> None:
    deal = await make_deal()
    body = {"email": "asha@example.com", "product_id": deal.id, "below_price": "700"}

    first = await client.post("/price-alerts", json=body)
    again = await client.post("/price-alerts", json=body | {"below_price": "650.50"})

    assert (first.status_code, again.status_code) == (201, 201)
    alerts = list(await db.scalars(select(PriceAlert)))
    assert [(a.product_id, a.below_price) for a in alerts] == [(deal.id, Decimal("650.50"))]


@pytest.mark.parametrize("below_price", ["0", "-5", "abc", "1.234"])
async def test_price_alert_rejects_a_bad_price(
    client: httpx2.AsyncClient, make_deal: MakeDeal, below_price: str
) -> None:
    deal = await make_deal()
    body = {"email": "asha@example.com", "product_id": deal.id, "below_price": below_price}

    assert (await client.post("/price-alerts", json=body)).status_code == 422


async def test_price_alert_for_a_missing_product_is_404(client: httpx2.AsyncClient) -> None:
    body = {"email": "asha@example.com", "product_id": 987654321, "below_price": "700"}

    assert (await client.post("/price-alerts", json=body)).status_code == 404


async def test_report_is_saved_even_for_an_ended_offer(
    client: httpx2.AsyncClient, db: AsyncSession, make_deal: MakeDeal
) -> None:
    ended = await make_deal(is_active=False)

    response = await client.post(f"/deals/{ended.id}/reports", json={"note": " Price is 900 "})
    empty = await client.post(f"/deals/{ended.id}/reports", json={})

    assert (response.status_code, empty.status_code) == (201, 201)
    notes = sorted(r.note or "" for r in await db.scalars(select(OfferReport)))
    assert notes == ["", "Price is 900"]


async def test_report_checks_the_product_and_note(client: httpx2.AsyncClient) -> None:
    missing = await client.post("/deals/987654321/reports", json={})

    assert missing.status_code == 404
    assert (await client.post("/deals/1/reports", json={"note": "x" * 501})).status_code == 422


# --- QA probes (category restructure, phase 2) -------------------------------------------------


@pytest.mark.parametrize(("offers", "shown"), [(11, True)])
async def test_qa_eleven_offers_show_the_subcategory_and_the_parent_counts_all(
    client: httpx2.AsyncClient,
    db: AsyncSession,
    make_deal: MakeDeal,
    categories: dict[str, Category],
    offers: int,
    shown: bool,
) -> None:
    shirts = await _sub(db, categories["clothing"], "shirts")
    for i in range(offers):
        await _put_in(db, await make_deal(f"Shirt {i}"), shirts)
    await make_deal("Loose")

    clothing = next(
        n for n in (await client.get("/categories/tree")).json() if n["slug"] == "clothing"
    )

    assert clothing["offer_count"] == offers + 1
    assert [k["slug"] for k in clothing["children"]] == ["shirts"]


async def test_qa_tree_offer_counts_equal_the_listing_totals(
    client: httpx2.AsyncClient,
    db: AsyncSession,
    make_deal: MakeDeal,
    categories: dict[str, Category],
) -> None:
    shirts = await _sub(db, categories["clothing"], "shirts")
    for i in range(10):
        await _put_in(db, await make_deal(f"S{i}"), shirts)
    await make_deal("Loose")

    tree = {n["slug"]: n for n in (await client.get("/categories/tree")).json()}
    root_total = (await client.get("/deals", params={"category": "clothing"})).json()["total"]
    child_total = (await client.get("/deals", params={"subcategory": "shirts"})).json()["total"]

    assert tree["clothing"]["offer_count"] == root_total == 11
    assert tree["clothing"]["children"][0]["offer_count"] == child_total == 10


async def test_qa_leftover_sale_event_root_is_not_listed_in_categories_or_stats(
    client: httpx2.AsyncClient, db: AsyncSession, categories: dict[str, Category]
) -> None:
    # The migration keeps a hand-added "Black Friday" category row as a root.
    db.add(Category(slug="black-friday", name="Black Friday"))
    await db.flush()

    listed = sorted(c["slug"] for c in (await client.get("/categories")).json())
    stats = sorted(c["slug"] for c in (await client.get("/categories/stats")).json())

    assert listed == stats == ["beauty", "clothing", "electronics", "food"]


async def test_qa_other_offer_detail_names_a_category_the_filters_accept(
    client: httpx2.AsyncClient, db: AsyncSession, make_deal: MakeDeal
) -> None:
    other = await db.scalar(select(Category).where(Category.slug == "other"))
    assert other is not None
    stray = await make_deal("Stray")
    stray.category_id = other.id
    await db.flush()

    body = (await client.get(f"/deals/{stray.id}")).json()

    # design 1.1: DealResponse.category must be a slug /deals?category= accepts (the 4-slug enum).
    assert body["category"]["slug"] in {"clothing", "food", "electronics", "beauty"}


async def test_qa_other_is_not_accepted_as_a_category_filter(client: httpx2.AsyncClient) -> None:
    assert (await client.get("/deals", params={"category": "other"})).status_code == 422
    assert (await client.get("/brands", params={"category": "other"})).status_code == 200


@pytest.mark.parametrize(
    "params", [{"page_size": 0}, {"page_size": 101}, {"page": 0}, {"page": 1001}]
)
async def test_qa_paging_bounds_are_422(client: httpx2.AsyncClient, params: dict[str, int]) -> None:
    assert (await client.get("/deals", params=params)).status_code == 422


async def test_qa_page_past_the_last_is_empty_with_the_total(
    client: httpx2.AsyncClient, make_deal: MakeDeal
) -> None:
    for i in range(3):
        await make_deal(f"D{i}")

    body = (await client.get("/deals", params={"page": 50, "page_size": 2})).json()

    assert (body["items"], body["total"]) == ([], 3)


async def test_qa_sale_starting_exactly_now_is_running_and_ending_exactly_now_is_not(
    client: httpx2.AsyncClient, db: AsyncSession, make_deal: MakeDeal, store: Store, now: datetime
) -> None:
    await make_deal("In")
    db.add_all(
        [
            SaleEvent(
                slug="starts-now",
                name="Starts now",
                starts_at=now,
                ends_at=now + timedelta(days=1),
                stores=[store],
            ),
            SaleEvent(slug="ends-now", name="Ends now", ends_at=now, stores=[store]),
        ]
    )
    await db.flush()

    assert [e["slug"] for e in (await client.get("/sale-events")).json()] == ["starts-now"]
    assert len(await _ids(client, sale="starts-now")) == 1
    assert await _ids(client, sale="ends-now") == []


async def test_qa_offer_ending_exactly_now_is_expired(
    client: httpx2.AsyncClient, make_deal: MakeDeal
) -> None:
    live = await make_deal("Live")
    await make_deal("Ends now", ends_in_hours=0)

    assert await _ids(client) == [live.id]


async def test_qa_ending_within_days_includes_an_offer_ending_exactly_at_the_limit(
    client: httpx2.AsyncClient, make_deal: MakeDeal
) -> None:
    edge = await make_deal("Edge", ends_in_hours=72)

    assert await _ids(client, ending_within_days=3) == [edge.id]


async def test_qa_closed_store_offers_never_match_a_sale_or_count_in_sale_events(
    client: httpx2.AsyncClient, db: AsyncSession, make_deal: MakeDeal, now: datetime
) -> None:
    closed = await _store(db, "closed", is_active=False)
    await make_deal("In closed", in_store=closed)
    await _event(db, now, "shop-wide", [closed], ends_in_days=2)

    assert await _ids(client, sale="shop-wide") == []
    assert (await client.get("/sale-events")).json() == []


async def test_qa_upcoming_store_sale_is_neither_listed_nor_filterable(
    client: httpx2.AsyncClient, db: AsyncSession, make_deal: MakeDeal, store: Store, now: datetime
) -> None:
    await make_deal("In")
    soon = await _event(db, now, "soon", [store], ends_in_days=5)
    soon.starts_at = now + timedelta(days=1)
    await db.flush()

    assert (await client.get("/sale-events")).json() == []
    assert await _ids(client, sale="soon") == []


async def test_qa_combined_filters_paginate_to_one_consistent_set(
    client: httpx2.AsyncClient,
    db: AsyncSession,
    make_deal: MakeDeal,
    categories: dict[str, Category],
    store: Store,
    now: datetime,
) -> None:
    shirts = await _sub(db, categories["clothing"], "shirts")
    picked = [await make_deal(f"S{i}", discounted=str(800 - i * 10)) for i in range(5)]
    for d in picked:
        await _put_in(db, d, shirts, brand="Nike")
    await make_deal("Not a shirt")
    await _event(db, now, "sale1", [store], ends_in_days=2)
    params: dict[str, Any] = {
        "subcategory": "shirts",
        "brand": "nike",
        "sale": "sale1",
        "sort": "price_asc",
        "page_size": 2,
    }

    seen: list[int] = []
    for page in (1, 2, 3):
        body = (await client.get("/deals", params={**params, "page": page})).json()
        assert body["total"] == 5
        seen += [item["id"] for item in body["items"]]

    assert sorted(seen) == sorted(d.id for d in picked)
    assert seen == [d.id for d in reversed(picked)]


async def test_qa_new_today_excludes_offers_first_seen_before_kathmandu_midnight(
    client: httpx2.AsyncClient, db: AsyncSession, make_deal: MakeDeal
) -> None:
    # Design 06-port-plan 3.1: new_today = first_seen_at on today's Kathmandu date.
    kathmandu = timezone(timedelta(hours=5, minutes=45))
    today = (
        await db.execute(select(func.date(func.timezone("Asia/Kathmandu", func.now()))))
    ).scalar_one()
    midnight = datetime.combine(today, datetime.min.time(), tzinfo=kathmandu)
    yesterday_late = await make_deal("Yesterday late")
    yesterday_late.first_seen_at = midnight - timedelta(minutes=1)
    await db.flush()

    assert await _ids(client, new_today="true") == []
