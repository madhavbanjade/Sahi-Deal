from decimal import Decimal
from typing import Any

import pytest
from pydantic import ValidationError

from sahi_deal.scrapers.base import BaseScraper, ScrapedProduct


def _product(**overrides: Any) -> dict[str, Any]:
    return {
        "external_id": "x-1",
        "category": "food",
        "name": "Momo",
        "product_url": "https://example.com/p/x-1",
        "original_price": "300",
        "discounted_price": "250",
        **overrides,
    }


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("Rs. 1,200", "1200"),
        ("NPR 999.50", "999.50"),
        ("रु 4,500", "4500"),
        ("₨\u00a02,950.00", "2950.00"),
        (350, "350"),
    ],
)
def test_price_accepts_store_formatting(raw: object, expected: str) -> None:
    product = ScrapedProduct.model_validate(_product(original_price=raw, discounted_price=raw))
    assert product.original_price == Decimal(expected)


@pytest.mark.parametrize(
    "overrides",
    [
        {"original_price": "0"},
        {"discounted_price": "-1"},
        {"discounted_price": "301"},
        {"original_price": "Rs. abc"},
        {"original_price": "1.234"},
        {"category": "furniture"},
        {"external_id": "  "},
        {"name": ""},
        {"product_url": "not a url"},
    ],
)
def test_invalid_product_is_rejected(overrides: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        ScrapedProduct.model_validate(_product(**overrides))


def test_equal_prices_are_valid() -> None:
    product = ScrapedProduct.model_validate(_product(discounted_price="300"))
    assert product.discounted_price == product.original_price


class _TwoPages(BaseScraper):
    def listing_urls(self) -> list[str]:
        return ["p1", "p2"]

    async def fetch(self, url: str) -> str:
        return url

    def parse(self, html: str) -> list[ScrapedProduct]:
        return [ScrapedProduct.model_validate(_product(external_id=html))]


async def test_scrape_parses_every_listing_page_in_order() -> None:
    products = await _TwoPages().scrape()
    assert [p.external_id for p in products] == ["p1", "p2"]


class PagedScraper(BaseScraper):
    max_pages = 3

    def __init__(self, pages: dict[str, str | None]) -> None:
        self.pages = pages  # url -> the next url
        self.fetched: list[str] = []

    def listing_urls(self) -> list[str]:
        return ["p1"]

    async def fetch(self, url: str) -> str:
        self.fetched.append(url)
        return url

    def parse(self, html: str) -> list[ScrapedProduct]:
        return []

    def next_page(self, html: str) -> str | None:
        return self.pages[html]


async def test_scrape_follows_next_page_until_none() -> None:
    scraper = PagedScraper({"p1": "p2", "p2": None})

    await scraper.scrape()

    assert scraper.fetched == ["p1", "p2"]


async def test_scrape_fails_past_max_pages() -> None:
    scraper = PagedScraper({"p1": "p2", "p2": "p3", "p3": "p4", "p4": None})

    with pytest.raises(RuntimeError, match="more than 3 pages"):
        await scraper.scrape()
    assert scraper.fetched == ["p1", "p2", "p3"]
