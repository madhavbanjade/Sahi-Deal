"""ORM models for the v1 data model (see docs/architecture.md)."""

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Computed,
    Date,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    Numeric,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY, CITEXT, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from sahi_deal.db.base import Base

PRICE = Numeric(12, 2)
SCRAPE_STATUSES = ("running", "success", "error")
STORE_PLATFORMS = ("shopify", "woocommerce", "browser")


def _created_at() -> Mapped[datetime]:
    return mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    email: Mapped[str] = mapped_column(CITEXT, unique=True)
    # Google's stable account id. Null for an account that has not signed in with Google yet.
    google_sub: Mapped[str | None] = mapped_column(String(255), unique=True)
    display_name: Mapped[str] = mapped_column(String(80))
    avatar_url: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = _created_at()

    reviews: Mapped[list["Review"]] = relationship(back_populates="user", passive_deletes=True)


class Category(Base):
    """Two levels: a root (`parent_id` null) and its children."""

    __tablename__ = "categories"
    # The target of the composite FK that makes a product's subcategory a child of its category.
    __table_args__ = (UniqueConstraint("id", "parent_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    slug: Mapped[str] = mapped_column(String(40), unique=True)
    name: Mapped[str] = mapped_column(String(80))
    parent_id: Mapped[int | None] = mapped_column(
        ForeignKey("categories.id", ondelete="RESTRICT"), index=True
    )
    position: Mapped[int] = mapped_column(SmallInteger, server_default="0")
    # Classifier vocabulary (lower case words).
    keywords: Mapped[list[str]] = mapped_column(ARRAY(Text), server_default=text("'{}'"))


class Store(Base):
    __tablename__ = "stores"
    __table_args__ = (
        CheckConstraint("scrape_interval_min > 0", name="scrape_interval_positive"),
        CheckConstraint(
            f"platform IN ({', '.join(repr(p) for p in STORE_PLATFORMS)})", name="platform_known"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    slug: Mapped[str] = mapped_column(String(80), unique=True)
    website_url: Mapped[str] = mapped_column(Text)
    logo_url: Mapped[str | None] = mapped_column(Text)
    area: Mapped[str | None] = mapped_column(String(80))
    scraper_key: Mapped[str] = mapped_column(String(80), unique=True)
    # Set: a generic platform reader runs instead of the `scraper_key` adapter.
    platform: Mapped[str | None] = mapped_column(String(20))
    # The category every product of a platform store gets.
    category_id: Mapped[int | None] = mapped_column(
        ForeignKey("categories.id", ondelete="RESTRICT")
    )
    # The store's search page, with `{q}` for the query: the compare pass looks products up there.
    search_url: Mapped[str | None] = mapped_column(Text)
    scrape_interval_min: Mapped[int] = mapped_column(Integer, server_default="360")
    is_active: Mapped[bool] = mapped_column(Boolean, server_default="true")

    products: Mapped[list["Product"]] = relationship(back_populates="store", passive_deletes=True)
    category: Mapped[Category | None] = relationship(foreign_keys=[category_id], lazy="selectin")


class Product(Base):
    __tablename__ = "products"
    __table_args__ = (
        UniqueConstraint("store_id", "external_id"),
        CheckConstraint("original_price > 0", name="original_price_positive"),
        CheckConstraint("discounted_price >= 0", name="discounted_price_non_negative"),
        CheckConstraint("review_count >= 0", name="review_count_non_negative"),
        ForeignKeyConstraint(
            ["subcategory_id", "category_id"],
            ["categories.id", "categories.parent_id"],
            ondelete="RESTRICT",
        ),
        Index("ix_products_deal_listing", "is_active", "category_id", "discount_pct"),
        Index("ix_products_active_first_seen", "is_active", "first_seen_at"),
        Index(
            "ix_products_name_trgm",
            "name",
            postgresql_using="gin",
            postgresql_ops={"name": "gin_trgm_ops"},
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    store_id: Mapped[int] = mapped_column(ForeignKey("stores.id", ondelete="CASCADE"))
    # The top-level category. `subcategory_id` is one of its children (composite FK above).
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id", ondelete="RESTRICT"))
    subcategory_id: Mapped[int | None] = mapped_column(index=True)
    external_id: Mapped[str] = mapped_column(String(255))
    product_url: Mapped[str] = mapped_column(Text)
    name: Mapped[str] = mapped_column(Text)
    image_url: Mapped[str | None] = mapped_column(Text)
    original_price: Mapped[Decimal] = mapped_column(PRICE)
    discounted_price: Mapped[Decimal] = mapped_column(PRICE)
    # Percent off, e.g. 25.00. Computed by Postgres; never written from Python.
    discount_pct: Mapped[Decimal] = mapped_column(
        Numeric(5, 2),
        Computed(
            "coalesce(round((original_price - discounted_price) * 100"
            " / nullif(original_price, 0), 2), 0)",
            persisted=True,
        ),
    )
    currency: Mapped[str] = mapped_column(String(3), server_default="NPR")
    is_active: Mapped[bool] = mapped_column(Boolean, server_default="true")
    # False: a price the compare pass found by searching this store, not one of its top picks.
    # Only picks show as deals; both show on the compare page.
    is_pick: Mapped[bool] = mapped_column(Boolean, server_default="true")
    # Products judged to be the same item in different shops share a group (an id from the group).
    match_group: Mapped[int | None] = mapped_column(BigInteger, index=True)
    first_seen_at: Mapped[datetime] = _created_at()
    last_seen_at: Mapped[datetime] = _created_at()
    # Kept on the row and updated in the same transaction as review writes.
    rating_avg: Mapped[Decimal | None] = mapped_column(Numeric(3, 2))
    review_count: Mapped[int] = mapped_column(Integer, server_default="0")
    # Null when the shop publishes no end date: the UI shows "No end date".
    ends_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    description: Mapped[str | None] = mapped_column(Text)
    # Offer facts copied from the shop's page, e.g. {"Size": "M, L"}.
    details: Mapped[dict[str, str] | None] = mapped_column(JSONB)
    # The classifier was unsure about the category.
    needs_review: Mapped[bool] = mapped_column(Boolean, server_default="false")
    brand: Mapped[str | None] = mapped_column(String(80))

    store: Mapped[Store] = relationship(back_populates="products")
    category: Mapped[Category] = relationship(foreign_keys=[category_id])
    subcategory: Mapped[Category | None] = relationship(
        primaryjoin="Product.subcategory_id == Category.id",
        foreign_keys=[subcategory_id],
        viewonly=True,
        lazy="selectin",
    )
    reviews: Mapped[list["Review"]] = relationship(back_populates="product", passive_deletes=True)

    @property
    def display_category(self) -> Category:
        """The root the site links by: an `other` offer shows its store's own category.

        Falls back to Clothing (the first nav category) for a store with none.
        """
        if self.category.slug != "other":
            return self.category
        return self.store.category or Category(slug="clothing", name="Clothing")


class Review(Base):
    __tablename__ = "reviews"
    __table_args__ = (
        UniqueConstraint("user_id", "product_id"),
        CheckConstraint("rating BETWEEN 1 AND 5", name="rating_range"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), index=True
    )
    rating: Mapped[int] = mapped_column(SmallInteger)
    comment: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = _created_at()

    user: Mapped[User] = relationship(back_populates="reviews")
    product: Mapped[Product] = relationship(back_populates="reviews")


class ScrapeRun(Base):
    __tablename__ = "scrape_runs"
    __table_args__ = (
        CheckConstraint(
            "status IN (" + ", ".join(f"'{s}'" for s in SCRAPE_STATUSES) + ")",
            name="status_valid",
        ),
        Index("ix_scrape_runs_store_id_started_at", "store_id", "started_at"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    store_id: Mapped[int] = mapped_column(ForeignKey("stores.id", ondelete="CASCADE"))
    started_at: Mapped[datetime] = _created_at()
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(16), server_default="running")
    items_found: Mapped[int] = mapped_column(Integer, server_default="0")
    items_upserted: Mapped[int] = mapped_column(Integer, server_default="0")
    error: Mapped[str | None] = mapped_column(Text)


class PriceHistory(Base):
    """The lowest price seen for a product on each day, written by every scrape."""

    __tablename__ = "price_history"
    __table_args__ = (CheckConstraint("price >= 0", name="price_non_negative"),)

    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), primary_key=True
    )
    day: Mapped[date] = mapped_column(Date, primary_key=True)
    price: Mapped[Decimal] = mapped_column(PRICE)


class SavedOffer(Base):
    __tablename__ = "saved_offers"
    __table_args__ = (CheckConstraint("price_at_save >= 0", name="price_at_save_non_negative"),)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    # The price when saved, so the Saved page can show how it moved since.
    price_at_save: Mapped[Decimal] = mapped_column(PRICE)
    saved_at: Mapped[datetime] = _created_at()

    product: Mapped[Product] = relationship()


class SaleEvent(Base):
    """A named sale (e.g. "Year-end sale") that shops run until `ends_at`. Entered by hand."""

    __tablename__ = "sale_events"
    __table_args__ = (
        CheckConstraint("starts_at IS NULL OR ends_at > starts_at", name="ends_after_starts"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    slug: Mapped[str] = mapped_column(String(80), unique=True)
    name: Mapped[str] = mapped_column(String(120))
    # Null: already started.
    starts_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    # Lazy: load with selectinload(SaleEvent.stores) under async.
    stores: Mapped[list[Store]] = relationship(secondary="sale_event_stores")


class SaleEventStore(Base):
    __tablename__ = "sale_event_stores"

    sale_event_id: Mapped[int] = mapped_column(
        ForeignKey("sale_events.id", ondelete="CASCADE"), primary_key=True
    )
    store_id: Mapped[int] = mapped_column(
        ForeignKey("stores.id", ondelete="CASCADE"), primary_key=True
    )


class SaleEventProduct(Base):
    """One offer in a sale event, besides the offers of the event's stores."""

    __tablename__ = "sale_event_products"

    sale_event_id: Mapped[int] = mapped_column(
        ForeignKey("sale_events.id", ondelete="CASCADE"), primary_key=True
    )
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), primary_key=True, index=True
    )


class NewsletterSubscriber(Base):
    __tablename__ = "newsletter_subscribers"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    email: Mapped[str] = mapped_column(CITEXT, unique=True)
    created_at: Mapped[datetime] = _created_at()


class PriceAlert(Base):
    __tablename__ = "price_alerts"
    __table_args__ = (
        UniqueConstraint("email", "product_id"),
        CheckConstraint("below_price > 0", name="below_price_positive"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    email: Mapped[str] = mapped_column(CITEXT)
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), index=True
    )
    below_price: Mapped[Decimal] = mapped_column(PRICE)
    created_at: Mapped[datetime] = _created_at()


class OfferReport(Base):
    __tablename__ = "offer_reports"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), index=True
    )
    note: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = _created_at()


class SearchLog(Base):
    """One row per search, for the "People search" chips."""

    __tablename__ = "search_log"
    __table_args__ = (CheckConstraint("char_length(trim(q)) > 0", name="q_not_blank"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    q: Mapped[str] = mapped_column(String(100))
    at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
