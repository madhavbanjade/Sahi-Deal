"""Read queries behind the public deal listing, deal detail, categories and stores."""

from datetime import date
from decimal import Decimal
from typing import Any, Literal

from sqlalchemy import (
    ColumnElement,
    DateTime,
    Select,
    UnaryExpression,
    and_,
    cast,
    delete,
    distinct,
    func,
    literal,
    literal_column,
    or_,
    select,
)
from sqlalchemy.dialects.postgresql import distinct_on, insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import InstrumentedAttribute, aliased, contains_eager, selectinload

from sahi_deal.db.models import (
    Category,
    NewsletterSubscriber,
    OfferReport,
    PriceAlert,
    PriceHistory,
    Product,
    SaleEvent,
    SaleEventProduct,
    SaleEventStore,
    SavedOffer,
    SearchLog,
    Store,
)
from sahi_deal.db.repositories.products import KATHMANDU_TODAY
from sahi_deal.db.seed import CATEGORIES

# Two names this similar (pg_trgm `similarity`) are taken as the same product in another shop.
COMPARE_THRESHOLD = 0.45
# A compare search anchors on a product whose name contains the query this closely.
_ANCHOR_THRESHOLD = 0.6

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


def _live_conditions() -> tuple[ColumnElement[bool] | InstrumentedAttribute[bool], ...]:
    """An offer still on sale at its price, discounted or not; the query must join `Store`.

    Not stale means seen within two scrape intervals of the store. An offer with a past
    `ends_at` has ended; one with no `ends_at` has no known end.
    """
    stale_after = 2 * Store.scrape_interval_min * literal_column("interval '1 minute'")
    return (
        Product.is_active,
        Store.is_active,
        Product.last_seen_at > func.now() - stale_after,
        or_(Product.ends_at.is_(None), Product.ends_at > func.now()),
    )


def _deal_conditions() -> tuple[ColumnElement[bool] | InstrumentedAttribute[bool], ...]:
    """The deal predicate (docs/architecture.md): a live, discounted pick of its store."""
    return (
        *_live_conditions(),
        Product.is_pick,
        Product.discounted_price < Product.original_price,
    )


def _in_sale(slug: str | None = None, event_id: int | None = None) -> ColumnElement[bool]:
    """An offer of a running sale event: from one of its stores, or linked to it by name."""
    one = [*_RUNNING]
    if slug is not None:
        one.append(SaleEvent.slug == slug)
    if event_id is not None:
        one.append(SaleEvent.id == event_id)
    stores = (
        select(SaleEventStore.store_id)
        .join(SaleEvent, SaleEvent.id == SaleEventStore.sale_event_id)
        .where(*one)
    )
    linked = (
        select(SaleEventProduct.product_id)
        .join(SaleEvent, SaleEvent.id == SaleEventProduct.sale_event_id)
        .where(*one)
    )
    # IN (subquery), so an offer in two events (or an event's store and link) is one row.
    return or_(Product.store_id.in_(stores), Product.id.in_(linked))


# Midnight today (Asia/Kathmandu) as a timestamptz.
_KATHMANDU_MIDNIGHT = func.timezone("Asia/Kathmandu", cast(KATHMANDU_TODAY, DateTime))
# A sale event that has started and not ended.
_RUNNING = (
    or_(SaleEvent.starts_at.is_(None), SaleEvent.starts_at <= func.now()),
    SaleEvent.ends_at > func.now(),
)
# The site lists the top-level categories except the fallback `other`.
# Only the seeded roots: a leftover hand-added root (e.g. an old sale category) stays hidden.
FIXED_ROOTS = frozenset(c["slug"] for c in CATEGORIES)
_SHOWN_ROOTS = (Category.parent_id.is_(None), Category.slug.in_(FIXED_ROOTS - {"other"}))


def _in_category(slug: str) -> ColumnElement[bool]:
    """The category as a top-level one or as a subcategory (`other` included)."""
    match = aliased(Category)  # not `Category`: that would correlate with the query's own join
    ids = select(match.id).where(match.slug == slug)
    return or_(Product.category_id.in_(ids), Product.subcategory_id.in_(ids))


def _with_store_and_category() -> Select[Product]:
    return (
        select(Product)
        .join(Product.store)
        .join(Product.category)
        .options(contains_eager(Product.store), contains_eager(Product.category))
    )


def _deals() -> Select[Product]:
    """Products that show as deals, with store and category loaded."""
    return _with_store_and_category().where(*_deal_conditions())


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
        sale: str | None,
        subcategory: str | None,
        area: str | None,
        brand: str | None,
        new_today: bool,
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
        if subcategory:
            stmt = stmt.where(_in_category(subcategory))
        if area:
            stmt = stmt.where(func.lower(Store.area) == area.lower())
        if brand:
            stmt = stmt.where(func.lower(Product.brand) == brand.lower())
        if new_today:
            stmt = stmt.where(Product.first_seen_at >= _KATHMANDU_MIDNIGHT)
        if sale:
            stmt = stmt.where(_in_sale(slug=sale))
        if ending_within_days is not None:
            # With a sale chosen, "ends within" is about that sale; otherwise the offer's own end.
            ends = (
                select(SaleEvent.ends_at).where(SaleEvent.slug == sale).scalar_subquery()
                if sale
                else Product.ends_at
            )
            stmt = stmt.where(ends <= func.now() + ending_within_days * _DAY)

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

    async def saved_ids(self, user_id: int, product_ids: list[int]) -> set[int]:
        rows = await self._session.scalars(
            select(SavedOffer.product_id).where(
                SavedOffer.user_id == user_id, SavedOffer.product_id.in_(product_ids)
            )
        )
        return set(rows)

    async def list_saved(self, user_id: int) -> list[tuple[SavedOffer, bool]]:
        """The user's saved offers, newest first, each with whether it is still a deal."""
        rows = await self._session.execute(
            select(SavedOffer, and_(*_deal_conditions()))
            .join(SavedOffer.product)
            .join(Product.store)
            .join(Product.category)
            .options(
                contains_eager(SavedOffer.product).contains_eager(Product.store),
                contains_eager(SavedOffer.product).contains_eager(Product.category),
            )
            .where(SavedOffer.user_id == user_id)
            .order_by(SavedOffer.saved_at.desc(), SavedOffer.product_id.desc())
        )
        return [(saved, bool(live)) for saved, live in rows]

    async def save(self, user_id: int, deal: Product) -> None:
        """Keeps the first save's price when saved again."""
        await self._session.execute(
            insert(SavedOffer)
            .values(user_id=user_id, product_id=deal.id, price_at_save=deal.discounted_price)
            .on_conflict_do_nothing()
        )

    async def product_exists(self, product_id: int) -> bool:
        return await self._session.get(Product, product_id) is not None

    async def subscribe(self, email: str) -> None:
        await self._session.execute(
            insert(NewsletterSubscriber).values(email=email).on_conflict_do_nothing()
        )

    async def set_price_alert(self, email: str, product_id: int, below_price: Decimal) -> None:
        stmt = insert(PriceAlert).values(
            email=email, product_id=product_id, below_price=below_price
        )
        await self._session.execute(
            stmt.on_conflict_do_update(
                index_elements=[PriceAlert.email, PriceAlert.product_id],
                set_={"below_price": stmt.excluded.below_price},
            )
        )

    async def add_report(self, product_id: int, note: str | None) -> None:
        self._session.add(OfferReport(product_id=product_id, note=note))
        await self._session.flush()

    async def unsave(self, user_id: int, product_id: int) -> None:
        await self._session.execute(
            delete(SavedOffer).where(
                SavedOffer.user_id == user_id, SavedOffer.product_id == product_id
            )
        )

    async def list_categories(self) -> list[Category]:
        return list(
            await self._session.scalars(
                select(Category).where(*_SHOWN_ROOTS).order_by(Category.name)
            )
        )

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
            .where(*_SHOWN_ROOTS)
            .order_by(Category.name)
        )
        return [(c, n, s, a) for c, n, s, a in rows]

    async def category_offer_counts(self) -> list[tuple[int, int | None, int]]:
        """Current deal counts per (category id, subcategory id)."""
        rows = await self._session.execute(
            select(Product.category_id, Product.subcategory_id, func.count())
            .join(Product.store)
            .where(*_deal_conditions())
            .group_by(Product.category_id, Product.subcategory_id)
        )
        return [(c, s, n) for c, s, n in rows]

    async def category_tree(self) -> list[Category]:
        """Every category in nav order: roots, then children."""
        return list(
            await self._session.scalars(select(Category).order_by(Category.position, Category.id))
        )

    async def list_brands(self, category: str | None) -> list[str]:
        """Distinct brands of current deals, sorted."""
        stmt = (
            select(Product.brand)
            .join(Product.store)
            .where(*_deal_conditions(), Product.brand.is_not(None))
            .distinct()
            .order_by(Product.brand)
        )
        if category:
            stmt = stmt.where(_in_category(category))
        return [b for b in await self._session.scalars(stmt) if b]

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

    async def similar(self, deal: Product, limit: int) -> list[Product]:
        """Other deals in `deal`'s category, the most similar names first."""
        sim = func.similarity(Product.name, deal.name)
        return list(
            await self._session.scalars(
                _deals()
                .where(Product.category_id == deal.category_id, Product.id != deal.id)
                .order_by(sim.desc(), Product.discount_pct.desc(), Product.id)
                .limit(limit)
            )
        )

    async def best_match(self, q: str) -> Product | None:
        """The deal whose name best contains `q`, if any is close enough."""
        sim = func.word_similarity(q, Product.name)
        return await self._session.scalar(
            _deals().where(sim >= _ANCHOR_THRESHOLD).order_by(sim.desc(), Product.id).limit(1)
        )

    async def same_product(self, deal: Product) -> list[Product]:
        """`deal` and its offer in every other shop, cheapest first.

        A deal the compare pass matched (`match_group`) lists the group's live offers, full price
        included. Otherwise: the closest-named deal of its category in each shop.
        shortcut: the name-similarity fallback can pair different items.
        """
        if deal.match_group is not None:
            rows = await self._session.scalars(
                _with_store_and_category()
                .where(*_live_conditions(), Product.match_group == deal.match_group)
                .ext(distinct_on(Product.store_id))
                .order_by(Product.store_id, Product.discounted_price, Product.id)
            )
            return sorted(rows, key=lambda p: (p.discounted_price, p.id))
        sim = func.similarity(Product.name, deal.name)
        rows = await self._session.scalars(
            _deals()
            .where(Product.category_id == deal.category_id, sim >= COMPARE_THRESHOLD)
            .ext(distinct_on(Product.store_id))
            .order_by(Product.store_id, sim.desc(), Product.discounted_price, Product.id)
        )
        return sorted(rows, key=lambda p: (p.discounted_price, p.id))

    async def daily_lowest(self, product_ids: list[int], days: int) -> list[tuple[date, Decimal]]:
        """The lowest recorded price per Kathmandu day across `product_ids`, last `days` days."""
        rows = await self._session.execute(
            select(PriceHistory.day, func.min(PriceHistory.price))
            .where(
                PriceHistory.product_id.in_(product_ids),
                PriceHistory.day > KATHMANDU_TODAY - days,
            )
            .group_by(PriceHistory.day)
            .order_by(PriceHistory.day)
        )
        return [(d, p) for d, p in rows]

    async def running_sale_events(self, top: int) -> list[tuple[SaleEvent, int, list[Product]]]:
        """Sale events not yet ended, soonest end first: each with its deal count and top deals."""
        events = await self._session.scalars(
            select(SaleEvent)
            .options(selectinload(SaleEvent.stores))
            .where(*_RUNNING)
            .order_by(SaleEvent.ends_at, SaleEvent.id)
        )
        result: list[tuple[SaleEvent, int, list[Product]]] = []
        for event in events:
            stmt = _deals().where(_in_sale(event_id=event.id))
            count = await self._session.scalar(
                stmt.with_only_columns(func.count(), maintain_column_froms=True)
            )
            offers = await self._session.scalars(
                stmt.order_by(*_ORDER_BY["discount_desc"]).limit(top)
            )
            if count:  # a campaign with no offers yet is not a running sale
                result.append((event, count, list(offers)))
        return result
