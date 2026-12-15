import json
import subprocess
from decimal import Decimal
from pathlib import Path

import httpx2

from sahi_deal.scrapers.platforms import (
    READ_SALES,
    BrowserScraper,
    ShopifyScraper,
    WooScraper,
    guess_category,
)

FIXTURES = Path(__file__).parents[1] / "fixtures"
SHOPIFY = (FIXTURES / "shopify" / "products.json").read_text(encoding="utf-8")
WOO = (FIXTURES / "woocommerce" / "on_sale.json").read_text(encoding="utf-8")


def test_shopify_prices_by_the_best_available_variant() -> None:
    kurta, shawl = ShopifyScraper("https://shop.test/", "clothing").parse(SHOPIFY)

    assert (kurta.external_id, kurta.name, str(kurta.product_url)) == (
        "101",
        "Cotton Kurta",
        "https://shop.test/products/cotton-kurta",
    )
    assert (kurta.original_price, kurta.discounted_price) == (Decimal("2000"), Decimal("1200"))
    assert str(kurta.image_url) == "https://cdn.shop.test/kurta.jpg"
    # No compare-at price: listed at full price, so not a deal.
    assert shawl.original_price == shawl.discounted_price == Decimal("3500")
    assert shawl.image_url is None
    assert {kurta.category, shawl.category} == {"clothing"}


def test_woo_reads_minor_units_unescapes_names_and_skips_out_of_stock() -> None:
    products = WooScraper("https://calibershoes.com", "clothing").parse(WOO)

    assert [p.external_id for p in products] == ["46356", "46343"]
    first = products[0]
    assert first.name.startswith("SOPHIA 522C \N{EN DASH} Coffee/R")
    assert (first.original_price, first.discounted_price) == (Decimal("2950"), Decimal("2000"))
    assert str(first.product_url).startswith("https://calibershoes.com/product/")


async def test_woo_pages_until_a_short_page() -> None:
    item = json.loads(WOO)[0]
    pages = {"1": [item] * 2, "2": [{**item, "id": 9}]}
    seen: list[str] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        if request.url.path == "/robots.txt":
            return httpx2.Response(404)
        page = request.url.params["page"]
        seen.append(page)
        return httpx2.Response(200, json=pages[page])

    scraper = WooScraper("https://shop.test", "clothing", httpx2.MockTransport(handler))
    scraper.request_delay, scraper.per_page = 0, 2

    products = await scraper.scrape()

    assert seen == ["1", "2"]
    assert [p.external_id for p in products] == ["46356", "46356", "9"]


def test_browser_reads_only_single_product_cards_with_a_crossed_out_price() -> None:
    page = (FIXTURES / "browser" / "sale_page.html").as_uri()
    out = subprocess.run(
        ["node", str(READ_SALES), page], capture_output=True, text=True, check=True, timeout=120
    ).stdout

    # The full-price shawl and the section listing several sale prices are not products.
    kurta, phone, lamp = BrowserScraper(page, "electronics").parse(out)

    assert kurta.name == "Cotton Kurta"
    assert (kurta.original_price, kurta.discounted_price) == (Decimal("2000"), Decimal("1500"))
    assert str(kurta.product_url) == "https://shop.test/p/kurta"  # tracking query dropped
    assert str(kurta.image_url) == "https://cdn.shop.test/kurta.jpg"  # lazy-load attribute
    assert phone.name == "Phone X"
    assert (phone.original_price, phone.discounted_price) == (Decimal("40000"), Decimal("30000"))
    assert str(phone.image_url) == "https://cdn.shop.test/phone.png"  # unwrapped from the proxy
    assert phone.external_id == str(phone.product_url)
    # The whole card is the link; only the query naming the product is kept, and the name comes
    # from the card's longest non-price text.
    assert str(lamp.product_url) == "https://shop.test/item?id=7"
    assert (lamp.name, lamp.discounted_price) == ("Desk Lamp", Decimal("800"))


def test_a_store_without_category_files_products_by_name_and_skips_the_rest() -> None:
    cards = [
        {"name": "Adidas Pureboost 5 Shoes For Men", "url": "https://s.test/1"},
        {"name": "Lakme Matte Lipstick", "url": "https://s.test/2"},
        {"name": "Kadence Electric Guitar", "url": "https://s.test/3"},
    ]
    body = json.dumps([{**c, "image": None, "price": 90, "original": 100} for c in cards])

    products = BrowserScraper("https://s.test", None).parse(body)

    assert [p.category for p in products] == ["clothing", "beauty"]
    assert guess_category("Gyan Chakki Atta 5kg") == "food"
    assert guess_category("Dell Latitude 5300 Laptop") == "electronics"
