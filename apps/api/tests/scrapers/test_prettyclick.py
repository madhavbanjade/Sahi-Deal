from decimal import Decimal
from pathlib import Path

import pytest

from sahi_deal.scrapers.prettyclick import PrettyClickScraper

FIXTURE = Path(__file__).parents[1] / "fixtures" / "prettyclick" / "listing.html"


@pytest.fixture
def html() -> str:
    return FIXTURE.read_text(encoding="utf-8")


def test_parse_reads_in_stock_cards(html: str) -> None:
    products = PrettyClickScraper().parse(html)

    assert [p.external_id for p in products] == ["17113", "17544"]
    assert {p.category for p in products} == {"beauty"}


def test_parse_reads_sale_and_regular_prices(html: str) -> None:
    sale, regular = PrettyClickScraper().parse(html)

    assert sale.name == "Vanicream Moisturizing Cream 453g"
    assert (sale.original_price, sale.discounted_price) == (Decimal("3900"), Decimal("2925"))
    assert str(sale.product_url) == (
        "https://prettyclickcosmetics.com/shop/28880-vanicream-moisturizing-cream-453g-17113"
    )
    assert str(sale.image_url) == (
        "https://prettyclickcosmetics.com/web/image/product.template/17113/image_1920"
    )
    assert regular.original_price == regular.discounted_price == Decimal("1950")


def test_parse_skips_out_of_stock_cards_quietly(
    html: str, caplog: pytest.LogCaptureFixture
) -> None:
    ids = {p.external_id for p in PrettyClickScraper().parse(html)}

    assert "16673" not in ids
    assert not [r for r in caplog.records if r.levelname == "WARNING"]


def test_next_page_follows_pagination(html: str) -> None:
    scraper = PrettyClickScraper()

    assert scraper.next_page(html) == "https://prettyclickcosmetics.com/shop/page/11?ppg=False"
    last = '<ul><li class="page-item active"><a href="/shop/page/52">52</a></li></ul>'
    assert scraper.next_page(last) is None
