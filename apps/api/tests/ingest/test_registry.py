import pytest

from sahi_deal.db.seed import STORES
from sahi_deal.ingest.registry import SCRAPERS, get_scraper


def test_every_seeded_store_has_an_adapter() -> None:
    assert {store["scraper_key"] for store in STORES} <= SCRAPERS.keys()


def test_unknown_key_raises() -> None:
    with pytest.raises(KeyError, match="nope"):
        get_scraper("nope")
