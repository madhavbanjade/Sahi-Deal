from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from sahi_deal.db.models import Product
from sahi_deal.db.sample_data import SAMPLE_PRODUCTS, seed_sample


async def test_seed_sample_is_idempotent(db: AsyncSession) -> None:
    await seed_sample(db)
    await seed_sample(db)

    count = (await db.execute(select(func.count()).select_from(Product))).scalar_one()
    assert count == len(SAMPLE_PRODUCTS)


async def test_seed_sample_discount_is_computed(db: AsyncSession) -> None:
    await seed_sample(db)

    pct = (
        await db.execute(select(Product.discount_pct).where(Product.external_id == "clo-001"))
    ).scalar_one()
    assert pct == Decimal("30.00")
