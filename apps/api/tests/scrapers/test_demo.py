from decimal import Decimal
from pathlib import Path

import pytest

from sahi_deal.scrapers.demo import DemoScraper

FIXTURE = Path(__file__).parents[1] / "fixtures" / "demo-store" / "listing.html"


def test_parse_reads_valid_cards() -> None:
    products = DemoScraper().parse(FIXTURE.read_text(encoding="utf-8"))

    assert [p.external_id for p in products] == ["a-1", "b-2"]
    jacket, thali = products
    assert jacket.name == "Wool Jacket"
    assert jacket.category == "clothing"
    assert str(jacket.product_url) == "https://example.com/products/a-1"
    assert str(jacket.image_url) == "https://cdn.example.com/a-1.jpg"
    assert (jacket.original_price, jacket.discounted_price) == (
        Decimal("12000"),
        Decimal("7800.50"),
    )
    # No struck-through price: not on sale, both prices equal; no image.
    assert thali.original_price == thali.discounted_price == Decimal("450")
    assert thali.image_url is None


def test_parse_logs_and_skips_invalid_cards(caplog: pytest.LogCaptureFixture) -> None:
    DemoScraper().parse(FIXTURE.read_text(encoding="utf-8"))

    skipped = [r.getMessage() for r in caplog.records if r.levelname == "WARNING"]
    assert len(skipped) == 3
    assert any("'c-3'" in m for m in skipped)
    assert any("'d-4'" in m for m in skipped)


def test_parse_of_page_without_products_is_empty() -> None:
    assert DemoScraper().parse("<html><body><p>Closed</p></body></html>") == []


async def test_scrape_reads_the_bundled_page() -> None:
    products = await DemoScraper().scrape()

    assert len(products) == 6
    assert {p.category for p in products} == {"clothing", "food", "electronics"}
