"""Maps a store's `scraper_key` to its adapter class."""

from sahi_deal.scrapers.base import BaseScraper
from sahi_deal.scrapers.demo import DemoScraper

SCRAPERS: dict[str, type[BaseScraper]] = {
    "demo": DemoScraper,
}


def get_scraper(scraper_key: str) -> BaseScraper:
    """Raises KeyError for a key with no adapter."""
    try:
        return SCRAPERS[scraper_key]()
    except KeyError:
        raise KeyError(f"no scraper registered for key {scraper_key!r}") from None
