"""Stores, their scrape runs, and the category lookup that ingest needs."""

from sqlalchemy import func, literal_column, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from sahi_deal.db.models import Category, ScrapeRun, Store


class StoreRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_slug(self, slug: str) -> Store | None:
        return await self._session.scalar(select(Store).where(Store.slug == slug))

    async def list_due(self) -> list[Store]:
        """Active stores never scraped, or whose last run started a full interval ago."""
        last = (
            select(ScrapeRun.store_id, func.max(ScrapeRun.started_at).label("started_at"))
            .group_by(ScrapeRun.store_id)
            .subquery()
        )
        interval = Store.scrape_interval_min * literal_column("interval '1 minute'")
        stmt = (
            select(Store)
            .outerjoin(last, last.c.store_id == Store.id)
            .where(
                Store.is_active,
                or_(last.c.started_at.is_(None), last.c.started_at <= func.now() - interval),
            )
            .order_by(Store.id)
        )
        return list(await self._session.scalars(stmt))

    async def category_ids(self) -> dict[str, int]:
        """Category slug → id."""
        rows = await self._session.execute(select(Category.slug, Category.id))
        return {slug: id_ for slug, id_ in rows}

    async def categories(self) -> list[Category]:
        return list(await self._session.scalars(select(Category).order_by(Category.id)))

    async def start_run(self, store_id: int) -> ScrapeRun:
        run = ScrapeRun(store_id=store_id, status="running")
        self._session.add(run)
        await self._session.flush()
        await self._session.refresh(run)
        return run

    async def previous_items_found(self, store_id: int, before_run_id: int) -> int | None:
        """`items_found` of the store's latest successful, non-empty run before `before_run_id`."""
        return await self._session.scalar(
            select(ScrapeRun.items_found)
            .where(
                ScrapeRun.store_id == store_id,
                ScrapeRun.status == "success",
                ScrapeRun.items_found > 0,
                ScrapeRun.id < before_run_id,
            )
            .order_by(ScrapeRun.id.desc())
            .limit(1)
        )
