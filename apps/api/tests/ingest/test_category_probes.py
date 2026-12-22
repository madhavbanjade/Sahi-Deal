"""QA probes for the category restructure's worker side: compare pass, sale-event name links,
the classifier's hint modes (open decisions a and b, documented) and the seed's tree upsert."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from sahi_deal.db.models import Category, Product, SaleEvent, SaleEventProduct, Store
from sahi_deal.db.repositories.products import ProductRepository
from sahi_deal.db.seed import seed
from sahi_deal.ingest.runner import ingest
from tests.ingest.helpers import category_by_slug as _cat
from tests.ingest.helpers import make_product as _p
from tests.ingest.helpers import make_store as _store
from tests.ingest.helpers import products_of as _products


async def _compared_row(db: AsyncSession, shop: Store, category_id: int) -> dict[str, object]:
    return {
        "external_id": "sku-1",
        "category_id": category_id,
        "product_url": "https://b.example.com/1",
        "name": "Nike Air Shoes",
        "image_url": None,
        "original_price": Decimal("100"),
        "discounted_price": Decimal("80"),
    }


async def test_qa_compare_pass_does_not_overwrite_another_shops_confident_classification(
    db: AsyncSession,
) -> None:
    await seed(db)
    clothing, electronics = await _cat(db, "clothing"), await _cat(db, "electronics")
    shoes = await _cat(db, "shoes")
    shop = Store(name="B", slug="shop-b", website_url="https://b.example.com", scraper_key="b")
    db.add(shop)
    await db.flush()
    products = ProductRepository(db)
    row = await _compared_row(db, shop, clothing.id)
    pid = await products.upsert_found(shop.id, row)
    await db.execute(
        update(Product).where(Product.id == pid).values(subcategory_id=shoes.id, needs_review=False)
    )

    # The compare pass passes the anchor pick's root (electronics), not this shop's class.
    await products.upsert_found(shop.id, {**row, "category_id": electronics.id})

    stored = (
        await db.execute(
            select(Product.category_id, Product.subcategory_id).where(Product.id == pid)
        )
    ).one()
    assert tuple(stored) == (clothing.id, shoes.id)


async def test_qa_compare_category_change_clears_subcategory_without_a_fk_error(
    db: AsyncSession,
) -> None:
    await seed(db)
    clothing, electronics = await _cat(db, "clothing"), await _cat(db, "electronics")
    shoes = await _cat(db, "shoes")
    shop = Store(name="B", slug="shop-b2", website_url="https://b.example.com", scraper_key="b")
    db.add(shop)
    await db.flush()
    products = ProductRepository(db)
    row = await _compared_row(db, shop, clothing.id)
    pid = await products.upsert_found(shop.id, row)
    # Only a row flagged for review is reclassified by the compare pass.
    await db.execute(
        update(Product).where(Product.id == pid).values(subcategory_id=shoes.id, needs_review=True)
    )

    await products.upsert_found(shop.id, {**row, "category_id": electronics.id})

    stored = (
        await db.execute(
            select(Product.category_id, Product.subcategory_id).where(Product.id == pid)
        )
    ).one()
    assert tuple(stored) == (electronics.id, None)


async def test_qa_blank_sale_event_name_links_no_offers(db: AsyncSession) -> None:
    store = await _store(db, "shop-blank")
    event = SaleEvent(slug="blank", name="", ends_at=datetime.now(UTC) + timedelta(days=2))
    db.add(event)
    await db.flush()

    await ingest(db, store.id, [_p("1", name="Some item")])

    links = await db.scalar(
        select(func.count())
        .select_from(SaleEventProduct)
        .where(SaleEventProduct.sale_event_id == event.id)
    )
    assert links == 0


async def test_sale_event_name_matches_whole_words_only(db: AsyncSession) -> None:
    # Security L-3: "New Year" must not link "Renew Year Blender", "11.11" not "211.11 cm".
    store = await _store(db, "shop-ny")
    event = SaleEvent(slug="ny", name="New Year", ends_at=datetime.now(UTC) + timedelta(days=2))
    db.add(event)
    await db.flush()

    await ingest(
        db, store.id, [_p("1", name="Renew Year Blender"), _p("2", name="Big New Year Blender")]
    )

    linked = await db.scalars(select(Product.external_id).join(SaleEventProduct))
    assert list(linked) == ["2"]


async def test_qa_seed_does_not_reparent_an_existing_root_that_holds_offers(
    db: AsyncSession,
) -> None:
    # A hand-added root named like a new child (e.g. "Shoes") must not silently become a child.
    store = Store(name="S", slug="shop-shoes", website_url="https://s.example.com", scraper_key="s")
    shoes_root = Category(slug="shoes", name="Shoes")
    db.add_all([store, shoes_root])
    await db.flush()
    db.add(
        Product(
            store_id=store.id,
            category_id=shoes_root.id,
            external_id="x",
            product_url="https://s.example.com/x",
            name="Shoe",
            original_price=Decimal("100"),
            discounted_price=Decimal("80"),
        )
    )
    await db.flush()

    await seed(db)

    await db.refresh(shoes_root)
    assert shoes_root.parent_id is None


async def test_open_decision_a_unique_root_without_a_child_keeps_root_flagged(
    db: AsyncSession,
) -> None:
    # Open decision (a): current behaviour, recorded for the report. Not a bug.
    store = await _store(db, "shop-a")

    await ingest(db, store.id, [_p("1", category=None, name="Plain Shirt")])

    product = (await _products(db, store.id))["1"]
    assert product.subcategory_id is None
    assert product.needs_review is True


async def test_open_decision_b_hinted_store_without_a_child_is_flagged(
    db: AsyncSession,
) -> None:
    # Open decision (b), decided: flagged, so a keyword change reclassifies it on re-scrape.
    store = await _store(db, "shop-b3")

    await ingest(db, store.id, [_p("1", category="clothing", name="Plain Shirt")])

    product = (await _products(db, store.id))["1"]
    assert product.subcategory_id is None
    assert product.needs_review is True


async def test_rescrape_classifies_an_existing_offer_without_a_subcategory(
    db: AsyncSession,
) -> None:
    # Security I-1: a pre-existing offer (not flagged, no subcategory) gets one on its next scrape.
    store = await _store(db, "shop-i1")
    await ingest(db, store.id, [_p("1", category="clothing", name="Nike Air Shoes")])
    await db.execute(
        update(Product).where(Product.store_id == store.id).values(subcategory_id=None)
    )
    shoes = await _cat(db, "shoes")

    await ingest(db, store.id, [_p("1", category="clothing", name="Nike Air Shoes")])

    assert (await _products(db, store.id))["1"].subcategory_id == shoes.id


def test_an_over_long_product_name_is_skipped_not_fatal() -> None:
    from sahi_deal.scrapers.base import validated

    raw: dict[str, object] = {
        "external_id": "1",
        "name": "x" * 501,
        "product_url": "https://a.test/1",
        "original_price": "100",
        "discounted_price": "80",
    }
    assert validated(raw, "t") is None
    assert validated({**raw, "name": "x" * 500}, "t") is not None
