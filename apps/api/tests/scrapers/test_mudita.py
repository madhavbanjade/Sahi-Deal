from decimal import Decimal
from pathlib import Path

import pytest

from sahi_deal.scrapers.mudita import MuditaScraper

FIXTURE = Path(__file__).parents[1] / "fixtures" / "mudita" / "listing.html"


@pytest.fixture
def html() -> str:
    return FIXTURE.read_text(encoding="utf-8")


def test_parse_reads_in_stock_cards_and_skips_unavailable(html: str) -> None:
    products = MuditaScraper().parse(html)

    # 20 cards on the page, 11 of them out of stock.
    assert len(products) == 9
    assert products[0].external_id == "3827"
    assert {p.category for p in products} == {"electronics"}


def test_parse_reads_sale_prices_from_data_attributes(html: str) -> None:
    vivobook = MuditaScraper().parse(html)[0]

    assert vivobook.name.startswith("ASUS VivoBook Go 14 E410KA (Intel Celeron N4500")
    assert (vivobook.original_price, vivobook.discounted_price) == (
        Decimal("65000"),
        Decimal("49999"),
    )
    assert str(vivobook.product_url) == "https://mudita.com.np/asus-vivobook-go-14-price-nepal.html"
    assert str(vivobook.image_url).startswith("https://mudita.com.np/media/catalog/product/")


def test_parse_card_without_old_price_is_not_discounted(html: str) -> None:
    acer = next(p for p in MuditaScraper().parse(html) if p.external_id == "5219")

    assert acer.original_price == acer.discounted_price == Decimal("57999")


def test_next_page_follows_pagination(html: str) -> None:
    scraper = MuditaScraper()

    assert scraper.next_page(html) == "https://mudita.com.np/laptops-nepal.html?p=2"
    assert scraper.next_page("<ol class='products'></ol>") is None
