"""Picks a store's scraper: its platform's generic reader, or the adapter for its `scraper_key`."""

from sahi_deal.db.models import Store
from sahi_deal.scrapers.base import BaseScraper
from sahi_deal.scrapers.demo import DemoScraper
from sahi_deal.scrapers.goldstar import GoldstarScraper
from sahi_deal.scrapers.kapadaa import KapadaaScraper
from sahi_deal.scrapers.mudita import MuditaScraper
from sahi_deal.scrapers.platforms import PLATFORMS
from sahi_deal.scrapers.prettyclick import PrettyClickScraper

SCRAPERS: dict[str, type[BaseScraper]] = {
    "demo": DemoScraper,
    "goldstar": GoldstarScraper,
    "kapadaa": KapadaaScraper,
    "mudita": MuditaScraper,
    "prettyclick": PrettyClickScraper,
}


def get_scraper(store: Store, category: str | None) -> BaseScraper:
    """`category` is the store's category slug, required for a platform store except a browser one
    (a mixed sale page, whose products get a category from their names).

    Raises KeyError for a store with no reader.
    """
    if store.platform is not None:
        if category is None and store.platform != "browser":
            raise KeyError(f"platform store {store.slug!r} has no category")
        return PLATFORMS[store.platform](store.website_url, category)
    try:
        return SCRAPERS[store.scraper_key]()
    except KeyError:
        raise KeyError(f"no scraper registered for key {store.scraper_key!r}") from None
