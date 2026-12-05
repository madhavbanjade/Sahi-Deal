"""Deal listing and detail, plus the category and store lookups that filter them."""

from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from sahi_deal.db.models import Category, Product, Store
from sahi_deal.db.repositories.deals import DealRepository, DealSort
from sahi_deal.services.errors import NotFoundError

__all__ = ["DealService", "DealSort"]


class DealNotFoundError(NotFoundError):
    """No product with this id is a deal right now (404)."""

    default_detail = "Deal not found"


class DealService:
    def __init__(self, session: AsyncSession) -> None:
        self._deals = DealRepository(session)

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
        page: int,
        page_size: int,
    ) -> tuple[list[Product], int]:
        """Page `page` (from 1) of matching deals, and the total across all pages."""
        return await self._deals.list_deals(
            q=q,
            category=category,
            store=store,
            min_price=min_price,
            max_price=max_price,
            min_discount=min_discount,
            sort=sort,
            offset=(page - 1) * page_size,
            limit=page_size,
        )

    async def get_deal(self, product_id: int) -> Product:
        """Raises `DealNotFoundError` when the product is missing or not a deal right now."""
        deal = await self._deals.get_deal(product_id)
        if deal is None:
            raise DealNotFoundError()
        return deal

    async def list_categories(self) -> list[Category]:
        return await self._deals.list_categories()

    async def list_stores(self) -> list[Store]:
        return await self._deals.list_active_stores()
