import httpx2
from sqlalchemy.ext.asyncio import AsyncSession

from sahi_deal.db.e2e_seed import EXTRA_DEALS, seed_e2e
from sahi_deal.db.sample_data import SAMPLE_PRODUCTS

# Sample products sold at full price are not deals.
FULL_PRICE_SAMPLES = sum(
    1 for *_, original, discounted in SAMPLE_PRODUCTS if original == discounted
)


async def test_seed_e2e_products_show_as_deals(
    db: AsyncSession, client: httpx2.AsyncClient
) -> None:
    await seed_e2e(db)
    await seed_e2e(db)

    response = await client.get("/deals", params={"page_size": 24})

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == len(SAMPLE_PRODUCTS) - FULL_PRICE_SAMPLES + EXTRA_DEALS
    assert len(body["items"]) == 24
