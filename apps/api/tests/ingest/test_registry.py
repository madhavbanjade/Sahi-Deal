import pytest

from sahi_deal.db.models import Store
from sahi_deal.db.seed import STORES
from sahi_deal.ingest.registry import SCRAPERS, get_scraper
from sahi_deal.scrapers.platforms import BrowserScraper, WooScraper


def test_every_seeded_adapter_store_has_an_adapter() -> None:
    assert {s["scraper_key"] for s in STORES if not s.get("platform")} <= SCRAPERS.keys()


def test_platform_store_gets_the_platform_reader() -> None:
    store = Store(
        slug="shoes", scraper_key="shoes", platform="woocommerce", website_url="https://s.test/"
    )

    scraper = get_scraper(store, "clothing")

    assert isinstance(scraper, WooScraper)
    assert (scraper.base_url, scraper.category) == ("https://s.test", "clothing")


def test_platform_store_without_category_raises() -> None:
    store = Store(
        slug="shoes", scraper_key="shoes", platform="woocommerce", website_url="https://s.test"
    )

    with pytest.raises(KeyError, match="no category"):
        get_scraper(store, None)


def test_browser_store_may_have_no_category() -> None:
    store = Store(slug="sale", scraper_key="sale", platform="browser", website_url="https://s.test")

    scraper = get_scraper(store, None)

    assert isinstance(scraper, BrowserScraper)
    assert scraper.category is None


def test_unknown_key_raises() -> None:
    with pytest.raises(KeyError, match="nope"):
        get_scraper(Store(slug="nope", scraper_key="nope"), None)
