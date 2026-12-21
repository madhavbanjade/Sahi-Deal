"""Schema-level guarantees: constraints, generated columns, extensions and the seed."""

from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from sahi_deal.db.models import (
    Category,
    PriceHistory,
    Product,
    Review,
    SaleEvent,
    SaleEventStore,
    SavedOffer,
    ScrapeRun,
    SearchLog,
    Store,
    User,
)
from sahi_deal.db.seed import CATEGORIES, SALE_EVENTS, seed


async def _store(db: AsyncSession, slug: str = "s1") -> Store:
    store = Store(name="Store", slug=slug, website_url="https://example.com", scraper_key=slug)
    db.add(store)
    await db.flush()
    return store


async def _category(db: AsyncSession, slug: str = "clothing") -> Category:
    cat = Category(slug=slug, name=slug.title())
    db.add(cat)
    await db.flush()
    return cat


async def _product(
    db: AsyncSession,
    *,
    external_id: str = "p1",
    original: str = "2000.00",
    discounted: str = "1500.00",
    store: Store | None = None,
    category: Category | None = None,
) -> Product:
    store = store or await _store(db)
    category = category or await _category(db)
    product = Product(
        store_id=store.id,
        category_id=category.id,
        external_id=external_id,
        product_url="https://example.com/p1",
        name="Cotton kurta",
        original_price=Decimal(original),
        discounted_price=Decimal(discounted),
    )
    db.add(product)
    await db.flush()
    await db.refresh(product)
    return product


async def _user(db: AsyncSession, email: str = "a@example.com") -> User:
    user = User(email=email, display_name="A")
    db.add(user)
    await db.flush()
    return user


async def test_discount_pct_is_generated_by_postgres(db: AsyncSession) -> None:
    product = await _product(db, original="2000.00", discounted="1500.00")

    assert product.discount_pct == Decimal("25.00")


async def test_discount_pct_follows_price_updates(db: AsyncSession) -> None:
    product = await _product(db, original="1000.00", discounted="1000.00")
    assert product.discount_pct == Decimal("0.00")

    product.discounted_price = Decimal("333.33")
    await db.flush()
    await db.refresh(product)

    assert product.discount_pct == Decimal("66.67")


async def test_product_defaults(db: AsyncSession) -> None:
    product = await _product(db)

    assert product.currency == "NPR"
    assert product.is_active is True
    assert product.review_count == 0
    assert product.rating_avg is None
    assert product.first_seen_at is not None


async def test_same_external_id_in_one_store_is_rejected(db: AsyncSession) -> None:
    product = await _product(db, external_id="dup")

    with pytest.raises(IntegrityError, match="uq_products_store_id_external_id"):
        async with db.begin_nested():
            await _product(
                db,
                external_id="dup",
                store=await db.get_one(Store, product.store_id),
                category=await db.get_one(Category, product.category_id),
            )


async def test_same_external_id_in_another_store_is_allowed(db: AsyncSession) -> None:
    first = await _product(db, external_id="same")
    category = await db.get_one(Category, first.category_id)

    second = await _product(db, external_id="same", store=await _store(db, "s2"), category=category)

    assert second.id != first.id


@pytest.mark.parametrize("original", ["0.00", "-1.00"])
async def test_original_price_must_be_positive(db: AsyncSession, original: str) -> None:
    with pytest.raises(IntegrityError, match="ck_products_original_price_positive"):
        await _product(db, original=original, discounted="0.00")


async def test_discounted_price_cannot_be_negative(db: AsyncSession) -> None:
    with pytest.raises(IntegrityError, match="ck_products_discounted_price_non_negative"):
        await _product(db, discounted="-5.00")


async def test_price_history_price_cannot_be_negative(db: AsyncSession) -> None:
    product = await _product(db)
    db.add(PriceHistory(product_id=product.id, day=date(2026, 1, 1), price=Decimal("-1")))
    with pytest.raises(IntegrityError, match="ck_price_history_price_non_negative"):
        await db.flush()


async def test_saved_offer_price_cannot_be_negative(db: AsyncSession) -> None:
    product = await _product(db)
    user = User(email="a@example.com", display_name="A")
    db.add(user)
    await db.flush()
    db.add(SavedOffer(user_id=user.id, product_id=product.id, price_at_save=Decimal("-1")))
    with pytest.raises(IntegrityError, match="ck_saved_offers_price_at_save_non_negative"):
        await db.flush()


async def test_blank_search_is_rejected(db: AsyncSession) -> None:
    db.add(SearchLog(q="   "))
    with pytest.raises(IntegrityError, match="ck_search_log_q_not_blank"):
        await db.flush()


async def test_user_email_is_unique_ignoring_case(db: AsyncSession) -> None:
    await _user(db, "Shopper@Example.com")

    with pytest.raises(IntegrityError, match="uq_users_email"):
        await _user(db, "shopper@example.com")


@pytest.mark.parametrize("rating", [0, 6])
async def test_review_rating_must_be_1_to_5(db: AsyncSession, rating: int) -> None:
    product = await _product(db)
    user = await _user(db)
    db.add(Review(user_id=user.id, product_id=product.id, rating=rating))

    with pytest.raises(IntegrityError, match="ck_reviews_rating_range"):
        await db.flush()


async def test_one_review_per_user_per_product(db: AsyncSession) -> None:
    product = await _product(db)
    user = await _user(db)
    db.add(Review(user_id=user.id, product_id=product.id, rating=5))
    await db.flush()
    db.add(Review(user_id=user.id, product_id=product.id, rating=3))

    with pytest.raises(IntegrityError, match="uq_reviews_user_id_product_id"):
        await db.flush()


async def test_deleting_a_store_deletes_its_products(db: AsyncSession) -> None:
    product = await _product(db)
    store = await db.get_one(Store, product.store_id)

    await db.delete(store)
    await db.flush()
    db.expunge_all()

    assert await db.get(Product, product.id) is None


async def test_category_in_use_cannot_be_deleted(db: AsyncSession) -> None:
    product = await _product(db)

    with pytest.raises(IntegrityError, match="fk_products_category_id_categories"):
        await db.execute(text("DELETE FROM categories WHERE id = :id"), {"id": product.category_id})


async def test_scrape_run_status_is_restricted(db: AsyncSession) -> None:
    store = await _store(db)
    db.add(ScrapeRun(store_id=store.id, status="finished"))

    with pytest.raises(IntegrityError, match="ck_scrape_runs_status_valid"):
        await db.flush()


async def test_trigram_search_finds_misspelled_names(db: AsyncSession) -> None:
    await _product(db)  # "Cotton kurta"

    found = await db.scalar(select(Product.name).where(Product.name.op("%")("coton kurtha")))

    assert found == "Cotton kurta"


async def test_seed_is_idempotent(db: AsyncSession) -> None:
    await seed(db)
    first = await db.scalar(select(func.count()).select_from(Category))
    await seed(db)

    assert await db.scalar(select(func.count()).select_from(Category)) == first
    assert first == sum(1 + len(c["children"]) for c in CATEGORIES)
    store = await db.scalar(select(Store).where(Store.slug == "demo-store"))
    assert store is not None
    assert store.is_active is False
    assert await db.scalar(select(func.count()).select_from(SaleEvent)) == len(SALE_EVENTS)
    assert await db.scalar(select(func.count()).select_from(SaleEventStore)) == sum(
        len(e["stores"]) for e in SALE_EVENTS
    )


async def _child(db: AsyncSession, parent: Category, slug: str) -> Category:
    child = Category(slug=slug, name=slug, parent_id=parent.id)
    db.add(child)
    await db.flush()
    return child


async def test_subcategory_must_belong_to_the_products_category(db: AsyncSession) -> None:
    clothing = await _category(db, "clothing")
    electronics = await _category(db, "electronics")
    shoes = await _child(db, clothing, "shoes")

    ok = await _product(db, category=clothing)
    ok.subcategory_id = shoes.id
    await db.flush()  # a child of the product's own category is accepted

    other = await _product(db, external_id="x2", store=await _store(db, "s2"), category=electronics)
    other.subcategory_id = shoes.id
    with pytest.raises(IntegrityError, match="fk_products_subcategory_id_categories"):
        await db.flush()


async def test_sale_event_must_end_after_it_starts(db: AsyncSession) -> None:
    with pytest.raises(IntegrityError, match="ck_sale_events_ends_after_starts"):
        await db.execute(
            text(
                "INSERT INTO sale_events (slug, name, starts_at, ends_at)"
                " VALUES ('x', 'X', now(), now())"
            )
        )


async def test_seed_builds_the_tree_and_keeps_the_roots_the_site_shows(db: AsyncSession) -> None:
    await seed(db)

    roots = (
        await db.execute(
            select(Category.slug, Category.name)
            .where(Category.parent_id.is_(None))
            .order_by(Category.position)
        )
    ).all()
    assert [tuple(r) for r in roots] == [
        ("clothing", "Clothing"),
        ("electronics", "Electronics"),
        ("beauty", "Beauty & Cosmetics"),
        ("food", "Food"),
        ("other", "Other"),
    ]
    assert await db.scalar(select(func.count()).select_from(Store)) == 13
    daraz = await db.scalar(select(SaleEvent).where(SaleEvent.slug == "daraz-12-12-2026"))
    assert daraz is not None
    assert daraz.starts_at is None
    campaigns = set(
        await db.scalars(select(SaleEvent.slug).where(SaleEvent.starts_at.is_not(None)))
    )
    assert campaigns >= {"black-friday", "dashain", "tihar", "new-year", "11-11"}
