"""Writes to `products` from scrape runs."""

from typing import Any

from sqlalchemy import String, all_, bindparam, case, func, or_, select, update
from sqlalchemy.dialects.postgresql import ARRAY, insert
from sqlalchemy.ext.asyncio import AsyncSession

from sahi_deal.db.models import PriceHistory, Product

KATHMANDU_TODAY = func.date(func.timezone("Asia/Kathmandu", func.now()))
# Keeps each INSERT well under Postgres' 32,767 bind-parameter limit.
_BATCH = 1000
_SCRAPED_FIELDS = (
    "category_id",
    "product_url",
    "name",
    "image_url",
    "original_price",
    "discounted_price",
)


class ProductRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def upsert_scraped(self, store_id: int, rows: list[dict[str, Any]]) -> None:
        """Insert or update the store's picks by (store_id, external_id); reactivate, mark seen now.

        Each row has `external_id` plus every `_SCRAPED_FIELDS` key. External ids must be unique.
        """
        for start in range(0, len(rows), _BATCH):
            stmt = insert(Product).values(
                [{**row, "store_id": store_id} for row in rows[start : start + _BATCH]]
            )
            await self._session.execute(
                stmt.on_conflict_do_update(
                    index_elements=[Product.store_id, Product.external_id],
                    set_={
                        **{k: stmt.excluded[k] for k in _SCRAPED_FIELDS},
                        "is_active": True,
                        "is_pick": True,
                        "last_seen_at": func.now(),
                    },
                )
            )

    async def upsert_found(self, store_id: int, row: dict[str, Any]) -> int:
        """Save a price the compare pass found in the store's search; return the product id.

        A new row is not a pick. An existing one keeps its pick flag while active, so finding a
        store's own pick by search does not hide it from the deals.
        """
        stmt = insert(Product).values({**row, "store_id": store_id, "is_pick": False})
        product_id = await self._session.scalar(
            stmt.on_conflict_do_update(
                index_elements=[Product.store_id, Product.external_id],
                set_={
                    **{k: stmt.excluded[k] for k in _SCRAPED_FIELDS},
                    "is_pick": case((Product.is_active, Product.is_pick), else_=False),
                    "is_active": True,
                    "last_seen_at": func.now(),
                },
            ).returning(Product.id)
        )
        assert product_id is not None
        return product_id

    async def join_group(self, product_ids: list[int]) -> None:
        """Put the products, and every product already grouped with any of them, in one group."""
        groups = {
            g
            for g in await self._session.scalars(
                select(Product.match_group).where(Product.id.in_(product_ids))
            )
            if g is not None
        }
        target = min(groups | set(product_ids))
        await self._session.execute(
            update(Product)
            .where(or_(Product.id.in_(product_ids), Product.match_group.in_(groups)))
            .values(match_group=target)
        )

    async def active_external_ids(self, store_id: int) -> set[str]:
        rows = await self._session.scalars(
            select(Product.external_id).where(
                Product.store_id == store_id, Product.is_active, Product.is_pick
            )
        )
        return set(rows)

    async def deactivate_missing(self, store_id: int, seen_external_ids: list[str]) -> None:
        """Mark the store's active picks not in `seen_external_ids` inactive.

        Prices the compare pass found are left alone: they go stale on their own if not found again.
        """
        await self._session.execute(
            update(Product)
            .where(
                Product.store_id == store_id,
                Product.is_active,
                Product.is_pick,
                # One array parameter, however many ids: no bind-parameter limit.
                Product.external_id
                != all_(bindparam("seen", seen_external_ids, type_=ARRAY(String))),
            )
            .values(is_active=False)
        )

    async def record_prices(self, store_id: int) -> None:
        """Keep today's (Kathmandu date) lowest price for each of the store's active products."""
        stmt = insert(PriceHistory).from_select(
            ["product_id", "day", "price"],
            select(Product.id, KATHMANDU_TODAY, Product.discounted_price).where(
                Product.store_id == store_id, Product.is_active
            ),
        )
        await self._session.execute(
            stmt.on_conflict_do_update(
                index_elements=[PriceHistory.product_id, PriceHistory.day],
                set_={"price": func.least(PriceHistory.price, stmt.excluded.price)},
            )
        )
