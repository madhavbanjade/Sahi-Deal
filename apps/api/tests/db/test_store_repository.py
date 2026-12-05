from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from sahi_deal.db.models import ScrapeRun, Store
from sahi_deal.db.repositories.stores import StoreRepository


async def _store(db: AsyncSession, slug: str, *, is_active: bool = True) -> Store:
    store = Store(
        name=slug,
        slug=slug,
        website_url="https://shop.example.com",
        scraper_key=slug,
        scrape_interval_min=60,
        is_active=is_active,
    )
    db.add(store)
    await db.flush()
    return store


async def _run_started(db: AsyncSession, store: Store, minutes_ago: int) -> None:
    now = (await db.execute(select(func.now()))).scalar_one()
    db.add(ScrapeRun(store_id=store.id, started_at=now - timedelta(minutes=minutes_ago)))
    await db.flush()


async def test_list_due_picks_active_stores_whose_interval_passed(db: AsyncSession) -> None:
    never = await _store(db, "never-run")
    old = await _store(db, "old-run")
    await _run_started(db, old, minutes_ago=300)
    await _run_started(db, old, minutes_ago=61)
    recent = await _store(db, "recent-run")
    await _run_started(db, recent, minutes_ago=300)
    await _run_started(db, recent, minutes_ago=59)
    await _store(db, "inactive", is_active=False)

    due = await StoreRepository(db).list_due()

    assert [s.slug for s in due] == [never.slug, old.slug]


async def test_get_by_slug(db: AsyncSession) -> None:
    store = await _store(db, "findme")
    repo = StoreRepository(db)

    assert await repo.get_by_slug("findme") is store
    assert await repo.get_by_slug("nope") is None
