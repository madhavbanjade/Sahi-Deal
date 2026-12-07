"""Read queries behind the public deal listing, deal detail, categories and stores."""

from decimal import Decimal
from typing import Any, Literal

from sqlalchemy import (
    ColumnElement,
    Select,
    UnaryExpression,
    distinct,
    func,
    literal,
    literal_column,
    or_,
    select,
)
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import InstrumentedAttribute, contains_eager

from sahi_deal.db.models import Category, Product, SearchLog, Store

# pg_trgm's default (0.6) misses one-letter typos such as "samsng" for "Samsung" (0.57).
_WORD_SIMILARITY_THRESHOLD = "0.4"

DealSort = Literal["discount_desc", "price_asc", "price_desc", "newest", "ending_soon"]

_ORDER_BY: dict[DealSort, tuple[UnaryExpression[Any], ...]] = {
    "discount_desc": (Product.discount_pct.desc(), Product.id.asc()),
    "price_asc": (Product.discounted_price.asc(), Product.id.asc()),
    "price_desc": (Product.discounted_price.desc(), Product.id.asc()),
    "newest": (Product.first_seen_at.desc(), Product.id.desc()),
    "ending_soon": (Product.ends_at.asc().nulls_last(), Product.id.asc()),
}
_DAY: ColumnElement[Any] = literal_column("interval '1 day'")


def _deal_conditions() -> tuple[ColumnElement[bool] | InstrumentedAttribute[bool], ...]:
    """The deal predicate (docs/architecture.md); the query must join `Store`.

    Not stale means seen within two scrape intervals of the store. An offer with a past
    `ends_at` has ended; one with no `ends_at` has no known end.
    """
    stale_after = 2 * Store.scrape_interval_min * literal_column("interval '1 minute'")
    return (
        Product.is_active,
        Store.is_active,
        Product.discounted_price < Product.original_price,
        Product.last_seen_at > func.now() - stale_after,
        or_(Product.ends_at.is_(None), Product.ends_at > func.now()),
    )


def _deals() -> Select[Product]:
    """Products that show as deals, with store and category loaded."""
    return (
        select(Product)
        .join(Product.store)
        .join(Product.category)
        .options(contains_eager(Product.store), contains_eager(Product.category))
        .where(*_deal_conditions())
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
        store: list[str] | None,
        min_price: Decimal | None,
        max_price: Decimal | None,
        min_discount: Decimal | None,
        ending_within_days: int | None,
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
            stmt = stmt.where(Store.slug.in_(store))
        if min_price is not None:
            stmt = stmt.where(Product.discounted_price >= min_price)
        if max_price is not None:
            stmt = stmt.where(Product.discounted_price <= max_price)
        if min_discount is not None:
            stmt = stmt.where(Product.discount_pct >= min_discount)
        if ending_within_days is not None:
            stmt = stmt.where(Product.ends_at <= func.now() + ending_within_days * _DAY)

        total = await self._session.scalar(
            stmt.with_only_columns(func.count(), maintain_column_froms=True)
        )
        page = await self._session.scalars(
            stmt.order_by(*_ORDER_BY[sort]).offset(offset).limit(limit)
        )
        return list(page), total or 0

    async def log_search(self, q: str) -> None:
        self._session.add(SearchLog(q=q))
        await self._session.flush()

    async def get_deal(self, product_id: int) -> Product | None:
        return await self._session.scalar(_deals().where(Product.id == product_id))

    async def list_categories(self) -> list[Category]:
        return list(await self._session.scalars(select(Category).order_by(Category.name)))

    async def category_stats(self) -> list[tuple[Category, int, int, Decimal | None]]:
        """Each category with its deal count, store count and average discount (2 dp)."""
        deals = (
            select(
                Product.category_id,
                func.count().label("deals"),
                func.count(distinct(Product.store_id)).label("stores"),
                func.round(func.avg(Product.discount_pct), 2).label("avg"),
            )
            .join(Product.store)
            .where(*_deal_conditions())
            .group_by(Product.category_id)
            .subquery()
        )
        rows = await self._session.execute(
            select(
                Category,
                func.coalesce(deals.c.deals, 0),
                func.coalesce(deals.c.stores, 0),
                deals.c.avg,
            )
            .outerjoin(deals, deals.c.category_id == Category.id)
            .order_by(Category.name)
        )
        return [(c, n, s, a) for c, n, s, a in rows]

    async def list_active_stores(self) -> list[tuple[Store, int]]:
        """Active stores with their deal counts, by name."""
        deals = (
            select(Product.store_id, func.count().label("deals"))
            .join(Product.store)
            .where(*_deal_conditions())
            .group_by(Product.store_id)
            .subquery()
        )
        rows = await self._session.execute(
            select(Store, func.coalesce(deals.c.deals, 0))
            .outerjoin(deals, deals.c.store_id == Store.id)
            .where(Store.is_active)
            .order_by(Store.name)
        )
        return [(s, n) for s, n in rows]

    async def popular_searches(self, limit: int) -> list[str]:
        """The most frequent searches of the last 7 days."""
        n = func.count()
        return list(
            await self._session.scalars(
                select(SearchLog.q)
                .where(SearchLog.at > func.now() - 7 * _DAY)
                .group_by(SearchLog.q)
                .order_by(n.desc(), SearchLog.q)
                .limit(limit)
            )
        )
