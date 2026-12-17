"""The scraper worker, a process of its own (never inside the API).

`python -m sahi_deal.worker` loops: scrape every active store whose interval has passed, one at
a time, then look its picks up in the other shops (the compare pass), then sleep.
`python -m sahi_deal.worker <slug>` does that for one store now, active or not.
"""

import asyncio
import logging
import sys

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from sahi_deal.db.models import Store
from sahi_deal.db.repositories.stores import StoreRepository
from sahi_deal.db.session import get_engine, make_sessionmaker
from sahi_deal.ingest.compare import compare_picks
from sahi_deal.ingest.runner import run_store

logger = logging.getLogger(__name__)

POLL_SECONDS = 60


async def run_due(sessions: async_sessionmaker[AsyncSession]) -> int:
    """Scrape each due store in its own session; return how many were run."""
    async with sessions() as session:
        store_ids = [store.id for store in await StoreRepository(session).list_due()]
    for store_id in store_ids:
        try:
            async with sessions() as session:
                store = await session.get(Store, store_id)
                if store is not None and (await run_store(session, store)).status == "success":
                    await compare_picks(session, store_id)
        except Exception:
            # run_store records scraper errors itself; this is the DB failing around it.
            logger.exception("store %d could not be run; moving on", store_id)
    return len(store_ids)


async def run_one(sessions: async_sessionmaker[AsyncSession], slug: str) -> bool:
    """Scrape the store with `slug`; True if the run succeeded."""
    async with sessions() as session:
        store = await StoreRepository(session).get_by_slug(slug)
        if store is None:
            logger.error("no store with slug %r", slug)
            return False
        store_id = store.id
        run = await run_store(session, store)
        logger.info(
            "%s: %s, %d found, %d upserted", slug, run.status, run.items_found, run.items_upserted
        )
        if run.status != "success":
            return False
        logger.info("%s: %d matched in other shops", slug, await compare_picks(session, store_id))
        return True


async def loop(sessions: async_sessionmaker[AsyncSession]) -> None:
    while True:
        try:
            await run_due(sessions)
        except Exception:
            logger.exception("worker pass failed; retrying after the sleep")
        await asyncio.sleep(POLL_SECONDS)


async def main(argv: list[str]) -> int:
    engine = get_engine()
    sessions = make_sessionmaker(engine)
    try:
        if argv:
            return 0 if await run_one(sessions, argv[0]) else 1
        await loop(sessions)
        return 0
    finally:
        await engine.dispose()


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
    )
    sys.exit(asyncio.run(main(sys.argv[1:])))
