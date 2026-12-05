from decimal import Decimal
from pathlib import Path

import pytest

from sahi_deal.scrapers.kapadaa import KapadaaScraper

FIXTURE = Path(__file__).parents[1] / "fixtures" / "kapadaa" / "listing.html"


@pytest.fixture
def html() -> str:
    return FIXTURE.read_text(encoding="utf-8")


def test_parse_reads_in_stock_cards(html: str) -> None:
    products = KapadaaScraper().parse(html)

    assert [p.external_id for p in products] == ["3507", "2730", "3133", "2770"]
    assert {p.category for p in products} == {"clothing"}


def test_parse_reads_sale_and_regular_prices(html: str) -> None:
    hat, suruwal, *_ = KapadaaScraper().parse(html)

    assert suruwal.name == "Daura Suruwal \u2013 Cultural and National Dress of Nepalese Men"
    assert (suruwal.original_price, suruwal.discounted_price) == (
        Decimal("3450"),
        Decimal("2950"),
    )
    assert str(suruwal.product_url).startswith("https://kapadaa.com/product/")
    assert str(suruwal.image_url) == "https://kapadaa.com/wp-content/uploads/2025/08/10.jpg"
    # Not on sale: both prices are the one shown.
    assert hat.original_price == hat.discounted_price == Decimal("950")


def test_parse_skips_out_of_stock_and_priceless_cards_quietly(
    html: str, caplog: pytest.LogCaptureFixture
) -> None:
    ids = {p.external_id for p in KapadaaScraper().parse(html)}

    assert "835" not in ids  # out of stock
    assert "651" not in ids  # in stock but priced on request
    assert not [r for r in caplog.records if r.levelname == "WARNING"]


def test_next_page_follows_pagination(html: str) -> None:
    scraper = KapadaaScraper()

    assert scraper.next_page(html) == "https://kapadaa.com/shop/page/4/"
    assert scraper.next_page("<ul class='products'></ul>") is None
