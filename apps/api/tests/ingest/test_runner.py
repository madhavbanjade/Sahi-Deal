from datetime import UTC, date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Any

import pytest
from sqlalchemy import select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from sahi_deal.db.models import PriceHistory, Product, ScrapeRun, Store
from sahi_deal.db.seed import seed
from sahi_deal.ingest.runner import TOP_N, run_store
from sahi_deal.scrapers.base import BaseScraper, ScrapedProduct

LONG_AGO = datetime(2000, 1, 1, tzinfo=UTC)
KATHMANDU = timezone(timedelta(hours=5, minutes=45))  # no daylight saving


def _kathmandu_today() -> date:
    return datetime.now(UTC).astimezone(KATHMANDU).date()


def _p(external_id: str, price: str = "80", category: str = "food") -> ScrapedProduct:
    return ScrapedProduct.model_validate(
        {
            "external_id": external_id,
            "category": category,
            "name": f"Item {external_id}",
            "product_url": f"https://shop.example.com/{external_id}",
            "original_price": "100",
            "discounted_price": price,
        }
    )


class FakeScraper(BaseScraper):
    def __init__(self, products: list[ScrapedProduct] | Exception) -> None:
        self._products = products

    def listing_urls(self) -> list[str]:
        return ["https://shop.example.com/deals"]

    async def fetch(self, url: str) -> str:
        if isinstance(self._products, Exception):
            raise self._products
        return ""

    def parse(self, html: str) -> list[ScrapedProduct]:
        assert not isinstance(self._products, Exception)
        return self._products


async def _store(db: AsyncSession, slug: str = "fake-shop", **kw: Any) -> Store:
    await seed(db)
    store = Store(
        name=slug, slug=slug, website_url="https://shop.example.com", scraper_key=slug, **kw
    )
    db.add(store)
    await db.flush()
    return store


async def _products(db: AsyncSession, store_id: int) -> dict[str, Product]:
    rows = await db.scalars(
        select(Product)
        .where(Product.store_id == store_id)
        .execution_options(populate_existing=True)
    )
    return {p.external_id: p for p in rows}


async def test_run_upserts_products_and_records_success(db: AsyncSession) -> None:
    store = await _store(db)

    run = await run_store(db, store, FakeScraper([_p("a", "75"), _p("b", category="electronics")]))

    assert (run.status, run.items_found, run.items_upserted, run.error) == ("success", 2, 2, None)
    assert run.finished_at is not None
    products = await _products(db, store.id)
    assert set(products) == {"a", "b"}
    assert products["a"].discount_pct == Decimal("25.00")
    assert products["a"].is_active


async def test_rerun_updates_price_and_marks_seen(db: AsyncSession) -> None:
    store = await _store(db)
    await run_store(db, store, FakeScraper([_p("a", "75")]))
    await db.execute(update(Product).values(last_seen_at=LONG_AGO))

    await run_store(db, store, FakeScraper([_p("a", "50")]))

    product = (await _products(db, store.id))["a"]
    assert product.discounted_price == Decimal("50.00")
    assert product.last_seen_at > LONG_AGO
    assert product.first_seen_at > LONG_AGO


async def test_price_history_keeps_the_days_lowest_active_price(db: AsyncSession) -> None:
    store = await _store(db)
    await run_store(db, store, FakeScraper([_p("a", "75"), _p("b", "60")]))
    await run_store(db, store, FakeScraper([_p("a", "90")]))  # b ends: deactivated

    rows = (
        await db.execute(
            select(PriceHistory.product_id, PriceHistory.price).where(
                PriceHistory.day == _kathmandu_today()
            )
        )
    ).all()

    products = await _products(db, store.id)
    assert dict(rows) == {products["a"].id: Decimal("75.00"), products["b"].id: Decimal("60.00")}
    await run_store(db, store, FakeScraper([_p("a", "50")]))
    assert await db.scalar(
        select(PriceHistory.price).where(PriceHistory.product_id == products["a"].id)
    ) == Decimal("50.00")


async def test_price_history_is_dated_in_kathmandu(db: AsyncSession) -> None:
    now = datetime.now(UTC)
    today = _kathmandu_today()
    # A session zone whose date differs from Kathmandu's now (UTC-12 and UTC+14 can't both match).
    zone, _ = next(
        (z, h)
        for z, h in (("Etc/GMT+12", -12), ("Etc/GMT-14", 14))
        if now.astimezone(timezone(timedelta(hours=h))).date() != today
    )
    await db.execute(text(f"SET LOCAL TIME ZONE '{zone}'"))
    store = await _store(db)

    await run_store(db, store, FakeScraper([_p("a", "75")]))

    assert await db.scalar(select(PriceHistory.day)) == today


async def test_missing_products_are_deactivated_and_come_back(db: AsyncSession) -> None:
    store = await _store(db)
    other = await _store(db, slug="other-shop")
    await run_store(db, other, FakeScraper([_p("a")]))
    await run_store(db, store, FakeScraper([_p("a"), _p("b")]))
    await db.execute(update(Product).values(last_seen_at=LONG_AGO))

    await run_store(db, store, FakeScraper([_p("a")]))

    products = await _products(db, store.id)
    assert products["a"].is_active
    assert not products["b"].is_active
    # The missing product keeps its old last_seen_at, so it also counts as stale.
    assert products["b"].last_seen_at == LONG_AGO
    assert (await _products(db, other.id))["a"].is_active

    await run_store(db, store, FakeScraper([_p("a"), _p("b")]))

    assert (await _products(db, store.id))["b"].is_active


async def test_duplicate_external_ids_are_upserted_once(db: AsyncSession) -> None:
    store = await _store(db)

    run = await run_store(db, store, FakeScraper([_p("a", "90"), _p("a", "70")]))

    assert (run.items_found, run.items_upserted) == (2, 1)
    assert (await _products(db, store.id))["a"].discounted_price == Decimal("70.00")


async def test_empty_run_keeps_products_and_warns(
    db: AsyncSession, caplog: pytest.LogCaptureFixture
) -> None:
    store = await _store(db)
    await run_store(db, store, FakeScraper([_p("a")]))

    run = await run_store(db, store, FakeScraper([]))

    assert (run.status, run.items_found) == ("success", 0)
    assert (await _products(db, store.id))["a"].is_active
    assert "found 0 items" in caplog.text


async def test_run_under_half_of_previous_warns(
    db: AsyncSession, caplog: pytest.LogCaptureFixture
) -> None:
    store = await _store(db)
    await run_store(db, store, FakeScraper([_p(str(i)) for i in range(5)]))
    await run_store(db, store, FakeScraper([_p("0"), _p("1"), _p("2")]))
    assert "under half" not in caplog.text

    await run_store(db, store, FakeScraper([_p("0")]))

    assert "found 1 items, under half of the last 3" in caplog.text


async def test_failing_scraper_records_error_and_keeps_products(
    db: AsyncSession, caplog: pytest.LogCaptureFixture
) -> None:
    store = await _store(db)
    await run_store(db, store, FakeScraper([_p("a", "75")]))

    store_id = store.id  # the rollback expires `store`
    run = await run_store(db, store, FakeScraper(RuntimeError("site down")))

    assert (run.status, run.error) == ("error", "RuntimeError: site down")
    assert run.finished_at is not None
    assert (await _products(db, store_id))["a"].is_active
    assert "scrape of fake-shop failed" in caplog.text


async def test_database_error_is_rolled_back(db: AsyncSession) -> None:
    store = await _store(db)
    await run_store(db, store, FakeScraper([_p("a", "75")]))
    bad = _p("b")
    bad.discounted_price = Decimal("-1")  # no validation on assignment: the DB CHECK rejects it

    store_id = store.id  # the rollback expires `store`
    run = await run_store(db, store, FakeScraper([_p("a", "10"), bad]))

    assert run.status == "error"
    assert run.error is not None and "IntegrityError" in run.error
    products = await _products(db, store_id)
    assert set(products) == {"a"}
    assert products["a"].discounted_price == Decimal("75.00")
    statuses = await db.scalars(select(ScrapeRun.status).where(ScrapeRun.store_id == store_id))
    assert sorted(statuses) == ["error", "success"]


async def test_unknown_scraper_key_records_error(db: AsyncSession) -> None:
    store = await _store(db, slug="no-adapter")

    run = await run_store(db, store)

    assert run.status == "error"
    assert run.error is not None and "no-adapter" in run.error


async def test_empty_run_does_not_hide_a_later_low_count(
    db: AsyncSession, caplog: pytest.LogCaptureFixture
) -> None:
    store = await _store(db)
    await run_store(db, store, FakeScraper([_p(str(i)) for i in range(4)]))
    await run_store(db, store, FakeScraper([]))

    await run_store(db, store, FakeScraper([_p("0")]))

    assert "found 1 items, under half of the last 4" in caplog.text


def _active(products: dict[str, Product]) -> set[str]:
    return {k for k, p in products.items() if p.is_active}


async def test_keeps_only_the_top_discounts(db: AsyncSession) -> None:
    store = await _store(db)
    # i% off for i = 1..15, plus one item at full price.
    items = [_p(f"d{i}", str(100 - i)) for i in range(1, 16)] + [_p("full", "100")]

    run = await run_store(db, store, FakeScraper(items))

    assert (run.items_found, run.items_upserted) == (16, TOP_N)
    assert set(await _products(db, store.id)) == {f"d{i}" for i in range(6, 16)}


async def test_picks_stick_and_only_a_dropped_one_is_replaced(db: AsyncSession) -> None:
    store = await _store(db)
    await run_store(db, store, FakeScraper([_p(f"d{i}", str(100 - i)) for i in range(1, 11)]))

    # d1 (1% off) is gone and a bigger discount appears: the other picks stay even though
    # "big" and "bigger" beat them all.
    second = [_p(f"d{i}", str(100 - i)) for i in range(2, 11)]
    await run_store(db, store, FakeScraper([*second, _p("big", "50"), _p("bigger", "40")]))

    picked = _active(await _products(db, store.id))
    assert picked == {f"d{i}" for i in range(2, 11)} | {"bigger"}


async def test_a_pick_whose_discount_ended_is_replaced(db: AsyncSession) -> None:
    store = await _store(db)
    await run_store(db, store, FakeScraper([_p("a", "90"), _p("b", "80")]))

    await run_store(db, store, FakeScraper([_p("a", "100"), _p("b", "80"), _p("c", "95")]))

    assert _active(await _products(db, store.id)) == {"b", "c"}


async def test_no_discounts_left_hides_the_store(db: AsyncSession) -> None:
    store = await _store(db)
    await run_store(db, store, FakeScraper([_p("a", "90")]))

    run = await run_store(db, store, FakeScraper([_p("a", "100")]))

    assert (run.status, run.items_upserted) == ("success", 0)
    assert _active(await _products(db, store.id)) == set()
