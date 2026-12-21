from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from sahi_deal.db.models import Product, Store
from sahi_deal.db.repositories.deals import DealRepository
from sahi_deal.db.seed import seed
from sahi_deal.ingest.compare import compare_picks
from sahi_deal.ingest.runner import ingest
from sahi_deal.scrapers.base import ScrapedProduct


def _item(external_id: str, name: str, price: str, original: str = "100000") -> ScrapedProduct:
    return ScrapedProduct.model_validate(
        {
            "external_id": external_id,
            "category": "electronics",
            "name": name,
            "product_url": f"https://shop.test/{external_id}",
            "original_price": original,
            "discounted_price": price,
        }
    )


async def _shop(db: AsyncSession, slug: str, search_url: str | None = None) -> Store:
    store = Store(
        name=slug,
        slug=slug,
        website_url=f"https://{slug}.test",
        scraper_key=slug,
        search_url=search_url,
    )
    db.add(store)
    await db.flush()
    return store


async def _product(db: AsyncSession, store: Store, external_id: str) -> Product:
    product = await db.scalar(
        select(Product).where(Product.store_id == store.id, Product.external_id == external_id)
    )
    assert product is not None
    return product


async def test_a_pick_found_in_another_shop_is_grouped_and_compared(db: AsyncSession) -> None:
    await seed(db)
    here = await _shop(db, "here")
    there = await _shop(db, "there", search_url="https://there.test/search?q={q}")
    await _shop(db, "no-search")  # no search_url: never searched
    await ingest(db, here.id, [_item("a57", "Samsung Galaxy A57", "90000")])
    searched: list[str] = []

    async def search(search_url: str, query: str, category: str) -> list[ScrapedProduct]:
        searched.append(search_url.format(q=query))
        return [
            _item("a08", "Samsung Galaxy A08", "30000", "30000"),
            _item("x-a57", "Samsung Galaxy A57 5G", "96999", "96999"),  # full price there
        ]

    assert await compare_picks(db, here.id, search) == 1

    assert searched == ["https://there.test/search?q=samsung a57"]
    pick, found = await _product(db, here, "a57"), await _product(db, there, "x-a57")
    assert (pick.is_pick, found.is_pick) == (True, False)
    assert pick.match_group == found.match_group == pick.id
    deal = await DealRepository(db).get_deal(pick.id)
    assert deal is not None
    offers = await DealRepository(db).same_product(deal)
    assert [(o.store_id, o.discounted_price) for o in offers] == [
        (here.id, Decimal("90000")),
        (there.id, Decimal("96999")),
    ]


async def test_found_prices_are_not_deals_and_survive_the_shops_own_run(db: AsyncSession) -> None:
    await seed(db)
    here = await _shop(db, "here")
    there = await _shop(db, "there", search_url="https://there.test/search?q={q}")
    await ingest(db, here.id, [_item("a57", "Samsung Galaxy A57", "90000")])

    async def search(search_url: str, query: str, category: str) -> list[ScrapedProduct]:
        return [_item("x-a57", "Samsung Galaxy A57", "80000")]  # discounted there too

    await compare_picks(db, here.id, search)
    # The other shop's own run picks something else: the found price stays, and is no deal.
    await ingest(db, there.id, [_item("tv", "LG 55 Inch OLED TV", "50000")])

    found = await _product(db, there, "x-a57")
    assert found.is_active
    assert not found.is_pick
    deals, _ = await DealRepository(db).list_deals(
        q=None,
        category=None,
        store=["there"],
        min_price=None,
        max_price=None,
        min_discount=None,
        ending_within_days=None,
        sale=None,
        subcategory=None,
        area=None,
        brand=None,
        new_today=False,
        sort="discount_desc",
        offset=0,
        limit=50,
    )
    assert [d.external_id for d in deals] == ["tv"]


async def test_only_compare_categories_are_searched(db: AsyncSession) -> None:
    await seed(db)
    here = await _shop(db, "here")
    await _shop(db, "there", search_url="https://there.test/search?q={q}")
    food = _item("atta", "Samsung Atta 5kg", "90")
    food.category = "food"
    await ingest(db, here.id, [food])
    calls: list[str] = []

    async def search(search_url: str, query: str, category: str) -> list[ScrapedProduct]:
        calls.append(query)
        return []

    assert await compare_picks(db, here.id, search) == 0
    assert calls == []


async def test_a_failing_search_is_skipped(db: AsyncSession) -> None:
    await seed(db)
    here = await _shop(db, "here")
    await _shop(db, "broken", search_url="https://broken.test/search?q={q}")
    await ingest(db, here.id, [_item("a57", "Samsung Galaxy A57", "90000")])

    async def search(search_url: str, query: str, category: str) -> list[ScrapedProduct]:
        raise RuntimeError("page did not load")

    assert await compare_picks(db, here.id, search) == 0
