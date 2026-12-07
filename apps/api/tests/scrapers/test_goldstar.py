from decimal import Decimal
from pathlib import Path

import pytest

from sahi_deal.scrapers.goldstar import GoldstarScraper

# Trimmed from the live Store API; the third item's is_in_stock was set to false by hand.
FIXTURE = Path(__file__).parents[1] / "fixtures" / "goldstar" / "products.json"


@pytest.fixture
def body() -> str:
    return FIXTURE.read_text(encoding="utf-8")


def test_parse_reads_in_stock_products(body: str) -> None:
    products = GoldstarScraper().parse(body)

    assert [p.external_id for p in products] == ["27299", "27281"]
    assert {p.category for p in products} == {"clothing"}


def test_parse_reads_sale_and_regular_prices(body: str) -> None:
    regular, sale = GoldstarScraper().parse(body)

    assert (sale.name, sale.original_price, sale.discounted_price) == (
        "AX -3",
        Decimal("2700"),
        Decimal("2000"),
    )
    assert str(sale.product_url) == "https://goldstarshoes.com/product/ax-1/"
    assert str(sale.image_url).startswith("https://goldstarshoes.com/wp-content/uploads/")
    assert regular.original_price == regular.discounted_price == Decimal("3500")


def test_parse_divides_by_minor_unit() -> None:
    body = (
        '[{"id": 1, "name": "X", "permalink": "https://goldstarshoes.com/product/x/",'
        ' "is_in_stock": true, "images": [], "prices": {"price": "199950",'
        ' "regular_price": "250000", "currency_minor_unit": 2}}]'
    )

    (product,) = GoldstarScraper().parse(body)

    assert (product.original_price, product.discounted_price) == (
        Decimal("2500"),
        Decimal("1999.5"),
    )
    assert product.image_url is None


def test_parse_refuses_a_full_page() -> None:
    item = (
        '{"id": 1, "name": "X", "permalink": "https://goldstarshoes.com/product/x/",'
        ' "is_in_stock": true, "images": [], "prices": {"price": "1",'
        ' "regular_price": "1", "currency_minor_unit": 0}}'
    )

    with pytest.raises(RuntimeError, match="pagination"):
        GoldstarScraper().parse("[" + ",".join([item] * 100) + "]")
