"""Read queries behind the public deal listing, deal detail, categories and stores."""

from decimal import Decimal
from typing import Any, Literal

from sqlalchemy import (
    ColumnElement,
    Select,
    UnaryExpression,
    func,
    literal,
    literal_column,
    or_,
    select,
)
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import contains_eager

from sahi_deal.db.models import Category, Product, Store

# pg_trgm's default (0.6) misses one-letter typos such as "samsng" for "Samsung" (0.57).
_WORD_SIMILARITY_THRESHOLD = "0.4"

DealSort = Literal["discount_desc", "price_asc", "price_desc", "newest"]

_ORDER_BY: dict[DealSort, tuple[UnaryExpression[Any], ...]] = {
    "discount_desc": (Product.discount_pct.desc(), Product.id.asc()),
    "price_asc": (Product.discounted_price.asc(), Product.id.asc()),
    "price_desc": (Product.discounted_price.desc(), Product.id.asc()),
    "newest": (Product.first_seen_at.desc(), Product.id.desc()),
}


def _deals() -> Select[Product]:
    """Products that show as deals (docs/architecture.md), with store and category loaded.

    Not stale means seen within two scrape intervals of the store.
    """
    stale_after = 2 * Store.scrape_interval_min * literal_column("interval '1 minute'")
    return (
        select(Product)
        .join(Product.store)
        .join(Product.category)
        .options(contains_eager(Product.store), contains_eager(Product.category))
        .where(
            Product.is_active,
            Store.is_active,
            Product.discounted_price < Product.original_price,
            Product.last_seen_at > func.now() - stale_after,
        )
    )


def _name_matches(q: str) -> ColumnElement[bool]:
    """Case-insensitive substring, or a close trigram word match for typos (`q <% name`)."""
    escaped = q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return or_(
        Product.name.ilike(f"%{escaped}%", escape="\\"),
        literal(q).bool_op("<%")(Product.name),
    )


class DealRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_deals(
        self,
        *,
        q: str | None,
        category: str | None,
        store: str | None,
        min_price: Decimal | None,
        max_price: Decimal | None,
        min_discount: Decimal | None,
        sort: DealSort,
        offset: int,
        limit: int,
    ) -> tuple[list[Product], int]:
        """One page of deals and the total matching. Prices filter on the discounted price."""
        stmt = _deals()
        if q:
            # Transaction-local, so `<%` keeps using the GIN index with the lower threshold.
            await self._session.execute(
                select(
                    func.set_config(
                        "pg_trgm.word_similarity_threshold", _WORD_SIMILARITY_THRESHOLD, True
                    )
                )
            )
            stmt = stmt.where(_name_matches(q))
        if category:
            stmt = stmt.where(Category.slug == category)
        if store:
            stmt = stmt.where(Store.slug == store)
        if min_price is not None:
            stmt = stmt.where(Product.discounted_price >= min_price)
        if max_price is not None:
            stmt = stmt.where(Product.discounted_price <= max_price)
        if min_discount is not None:
            stmt = stmt.where(Product.discount_pct >= min_discount)

        total = await self._session.scalar(
            stmt.with_only_columns(func.count(), maintain_column_froms=True)
        )
        page = await self._session.scalars(
            stmt.order_by(*_ORDER_BY[sort]).offset(offset).limit(limit)
        )
        return list(page), total or 0

    async def get_deal(self, product_id: int) -> Product | None:
        return await self._session.scalar(_deals().where(Product.id == product_id))

    async def list_categories(self) -> list[Category]:
        return list(await self._session.scalars(select(Category).order_by(Category.name)))

    async def list_active_stores(self) -> list[Store]:
        return list(
            await self._session.scalars(select(Store).where(Store.is_active).order_by(Store.name))
        )
