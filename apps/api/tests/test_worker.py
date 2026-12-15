from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from sahi_deal.db.models import Product, ScrapeRun, Store
from sahi_deal.db.seed import seed
from sahi_deal.worker import run_due, run_one


def _sessions(db: AsyncSession) -> async_sessionmaker[AsyncSession]:
    """New sessions on the test's connection, so their commits are rolled back too."""
    return async_sessionmaker(
        bind=db.bind, expire_on_commit=False, join_transaction_mode="create_savepoint"
    )


async def _count(db: AsyncSession, model: type[Product] | type[ScrapeRun]) -> int:
    return (await db.execute(select(func.count()).select_from(model))).scalar_one()


async def test_run_one_scrapes_the_demo_store_even_though_inactive(db: AsyncSession) -> None:
    await seed(db)

    assert await run_one(_sessions(db), "demo-store") is True

    # 6 items on the page; food-003 is at full price, so it is not kept.
    assert await _count(db, Product) == 5


async def test_run_one_unknown_slug_fails(db: AsyncSession) -> None:
    assert await run_one(_sessions(db), "nope") is False
    assert await _count(db, ScrapeRun) == 0


async def test_run_due_keeps_going_after_a_failing_store(db: AsyncSession) -> None:
    # Inserted before the demo store, so it runs (and fails) first.
    db.add(
        Store(
            name="Broken",
            slug="broken",
            website_url="https://b.example.com",
            scraper_key="missing",
            is_active=True,
        )
    )
    await db.flush()
    await seed(db)
    # Only the demo store may run: the real stores would scrape live sites.
    await db.execute(
        update(Store).where(Store.slug != "broken").values(is_active=Store.slug == "demo-store")
    )

    assert await run_due(_sessions(db)) == 2

    rows = await db.execute(select(Store.slug, ScrapeRun.status).join(ScrapeRun))
    assert dict(rows.all()) == {"broken": "error", "demo-store": "success"}
    assert await _count(db, Product) == 5
    # Nothing is due right after a pass.
    assert await run_due(_sessions(db)) == 0
