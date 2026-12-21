"""Deal listing and detail, plus the category and store lookups that filter them."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from sahi_deal.db.models import Category, Product, SaleEvent, SavedOffer, Store
from sahi_deal.db.repositories.deals import DealRepository, DealSort
from sahi_deal.services.errors import NotFoundError

__all__ = ["DealService", "DealSort"]


class DealNotFoundError(NotFoundError):
    """No product with this id is a deal right now (404)."""

    default_detail = "Deal not found"


class ProductNotFoundError(NotFoundError):
    default_detail = "Product not found"


class CompareNotFoundError(NotFoundError):
    """No deal matches the product to compare (404)."""

    default_detail = "No offers for this yet"


HISTORY_DAYS = 30


# These always show in the tree, even with no offers. Any other childless, offerless root is hidden.
_FIXED_ROOTS = frozenset({"clothing", "electronics", "beauty", "food", "other"})


@dataclass
class CategoryNode:
    slug: str
    name: str
    offer_count: int
    children: list["CategoryNode"]


class DealService:
    def __init__(self, session: AsyncSession, min_subcategory_offers: int = 10) -> None:
        self._deals = DealRepository(session)
        self._min_sub = min_subcategory_offers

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
        page: int,
        page_size: int,
    ) -> tuple[list[Product], int]:
        """Page `page` (from 1) of matching deals, and the total across all pages.

        A search's first page is logged (lower-cased, spaces collapsed) for "People search",
        unless it found nothing: typos and junk shouldn't become suggestions.
        """
        deals, total = await self._deals.list_deals(
            q=q,
            category=category,
            store=store,
            min_price=min_price,
            max_price=max_price,
            min_discount=min_discount,
            ending_within_days=ending_within_days,
            sale=sale,
            subcategory=subcategory,
            area=area,
            brand=brand,
            new_today=new_today,
            sort=sort,
            offset=(page - 1) * page_size,
            limit=page_size,
        )
        if q and page == 1 and total:
            await self._deals.log_search(" ".join(q.lower().split()))
        return deals, total

    async def get_deal(self, product_id: int) -> Product:
        """Raises `DealNotFoundError` when the product is missing or not a deal right now."""
        deal = await self._deals.get_deal(product_id)
        if deal is None:
            raise DealNotFoundError()
        return deal

    async def saved_ids(self, user_id: int, products: list[Product]) -> set[int]:
        return await self._deals.saved_ids(user_id, [p.id for p in products]) if products else set()

    async def list_saved(self, user_id: int) -> list[tuple[SavedOffer, bool]]:
        return await self._deals.list_saved(user_id)

    async def save(self, user_id: int, product_id: int) -> None:
        """Raises `DealNotFoundError` unless the product is a deal right now."""
        await self._deals.save(user_id, await self.get_deal(product_id))

    async def unsave(self, user_id: int, product_id: int) -> None:
        await self._deals.unsave(user_id, product_id)

    async def subscribe(self, email: str) -> None:
        """Signing up again is not an error, so the answer never tells who is subscribed."""
        await self._deals.subscribe(email)

    async def set_price_alert(self, email: str, product_id: int, below_price: Decimal) -> None:
        """Raises `ProductNotFoundError`. A second alert for the same product replaces the price."""
        await self._require_product(product_id)
        await self._deals.set_price_alert(email, product_id, below_price)

    async def report(self, product_id: int, note: str | None) -> None:
        """Raises `ProductNotFoundError`. Ended offers can be reported too."""
        await self._require_product(product_id)
        await self._deals.add_report(product_id, note)

    async def _require_product(self, product_id: int) -> None:
        if not await self._deals.product_exists(product_id):
            raise ProductNotFoundError()

    async def list_categories(self) -> list[Category]:
        return await self._deals.list_categories()

    async def category_stats(self) -> list[tuple[Category, int, int, Decimal | None]]:
        return await self._deals.category_stats()

    async def category_tree(self) -> list[CategoryNode]:
        """Top-level categories in nav order with their subcategories.

        A subcategory with fewer than `min_subcategory_offers` current offers is hidden; its
        offers still count in the parent.
        """
        rows = await self._deals.category_tree()
        own: dict[int, int] = {}
        root_total: dict[int, int] = {}
        for category_id, sub_id, n in await self._deals.category_offer_counts():
            root_total[category_id] = root_total.get(category_id, 0) + n
            if sub_id is not None:
                own[sub_id] = own.get(sub_id, 0) + n
        kids: dict[int, list[Category]] = {}
        for c in rows:
            if c.parent_id is not None:
                kids.setdefault(c.parent_id, []).append(c)
        return [
            CategoryNode(
                c.slug,
                c.name,
                root_total.get(c.id, 0),
                [
                    CategoryNode(k.slug, k.name, own.get(k.id, 0), [])
                    for k in kids.get(c.id, [])
                    if own.get(k.id, 0) >= self._min_sub
                ],
            )
            for c in rows
            if c.parent_id is None
            and (c.slug in _FIXED_ROOTS or c.id in kids or root_total.get(c.id, 0))
        ]

    async def list_brands(self, category: str | None) -> list[str]:
        return await self._deals.list_brands(category)

    async def list_stores(self) -> list[tuple[Store, int]]:
        return await self._deals.list_active_stores()

    async def popular_searches(self, limit: int) -> list[str]:
        return await self._deals.popular_searches(limit)

    async def similar(self, product_id: int, limit: int) -> list[Product]:
        return await self._deals.similar(await self.get_deal(product_id), limit)

    async def compare(
        self, *, product_id: int | None, q: str | None
    ) -> tuple[Product, list[Product]]:
        """The anchor deal (by id, else the best match for `q`) and its offers in every shop.

        Raises `CompareNotFoundError` when there is no anchor.
        """
        anchor = (
            await self._deals.get_deal(product_id)
            if product_id is not None
            else await self._deals.best_match(q or "")
        )
        if anchor is None:
            raise CompareNotFoundError()
        return anchor, await self._deals.same_product(anchor)

    async def history(self, product_id: int) -> list[tuple[date, Decimal]]:
        """The daily lowest price over the last 30 days across the product's compared offers."""
        _, offers = await self.compare(product_id=product_id, q=None)
        return await self._deals.daily_lowest([o.id for o in offers], HISTORY_DAYS)

    async def sale_events(self, top: int) -> list[tuple[SaleEvent, int, list[Product]]]:
        return await self._deals.running_sale_events(top)
