import httpx2
from sqlalchemy.ext.asyncio import AsyncSession

from sahi_deal.db.e2e_seed import COMPARE_NAME, EXTRA_DEALS, seed_e2e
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
    # + the compare product at two shops
    assert body["total"] == len(SAMPLE_PRODUCTS) - FULL_PRICE_SAMPLES + EXTRA_DEALS + 2
    assert len(body["items"]) == 24


async def test_seed_e2e_compare_product_is_in_two_shops_with_history(
    db: AsyncSession, client: httpx2.AsyncClient
) -> None:
    await seed_e2e(db)
    await seed_e2e(db)

    compare = (await client.get("/compare", params={"q": COMPARE_NAME})).json()
    history = (await client.get(f"/compare/{compare['offers'][0]['id']}/history")).json()

    assert [o["discounted_price"] for o in compare["offers"]] == ["2899.00", "3299.00"]
    assert len(history) == 30


async def test_seed_e2e_snack_packs_fill_the_bakery_subcategory(
    db: AsyncSession, client: httpx2.AsyncClient
) -> None:
    await seed_e2e(db)

    tree = (await client.get("/categories/tree")).json()

    food = next(c for c in tree if c["slug"] == "food")
    assert [c["slug"] for c in food["children"]] == ["bakery"]
