"""Maps a store's `scraper_key` to its adapter class."""

from sahi_deal.scrapers.base import BaseScraper
from sahi_deal.scrapers.demo import DemoScraper
from sahi_deal.scrapers.goldstar import GoldstarScraper
from sahi_deal.scrapers.kapadaa import KapadaaScraper
from sahi_deal.scrapers.mudita import MuditaScraper
from sahi_deal.scrapers.prettyclick import PrettyClickScraper

SCRAPERS: dict[str, type[BaseScraper]] = {
    "demo": DemoScraper,
    "goldstar": GoldstarScraper,
    "kapadaa": KapadaaScraper,
    "mudita": MuditaScraper,
    "prettyclick": PrettyClickScraper,
}


def get_scraper(scraper_key: str) -> BaseScraper:
    """Raises KeyError for a key with no adapter."""
    try:
        return SCRAPERS[scraper_key]()
    except KeyError:
        raise KeyError(f"no scraper registered for key {scraper_key!r}") from None
