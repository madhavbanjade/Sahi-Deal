"""Adapter for the inactive "demo-store": reads a bundled HTML page instead of the network.

It exercises the whole pipeline (`npm run scrape -- demo-store`) without touching a real site.
"""

import logging
from pathlib import Path
from urllib.parse import urljoin

from pydantic import ValidationError
from selectolax.lexbor import LexborHTMLParser, LexborNode

from sahi_deal.scrapers.base import BaseScraper, ScrapedProduct

logger = logging.getLogger(__name__)

BASE_URL = "https://example.com/"
PAGE = Path(__file__).with_name("demo_store.html")


def _text(card: LexborNode, selector: str) -> str | None:
    node = card.css_first(selector)
    return node.text(strip=True) if node is not None else None


def _attr(card: LexborNode, selector: str, name: str) -> str | None:
    node = card.css_first(selector)
    value = node.attributes.get(name) if node is not None else None
    return urljoin(BASE_URL, value) if value else None


class DemoScraper(BaseScraper):
    def listing_urls(self) -> list[str]:
        return [urljoin(BASE_URL, "deals")]

    async def fetch(self, url: str) -> str:
        return PAGE.read_text(encoding="utf-8")

    def parse(self, html: str) -> list[ScrapedProduct]:
        """One product per `article.product`; cards that fail validation are logged and skipped."""
        products: list[ScrapedProduct] = []
        for card in LexborHTMLParser(html).css("article.product"):
            sale = _text(card, ".price-sale")
            try:
                products.append(
                    ScrapedProduct.model_validate(
                        {
                            "external_id": card.attributes.get("data-id"),
                            "category": card.attributes.get("data-category"),
                            "name": _text(card, ".product-name"),
                            "product_url": _attr(card, "a.product-link", "href"),
                            "image_url": _attr(card, "img", "src"),
                            # No struck-through price means the item is not on sale.
                            "original_price": _text(card, ".price-original") or sale,
                            "discounted_price": sale,
                        }
                    )
                )
            except ValidationError as exc:
                logger.warning(
                    "skipping demo card %r: %s", card.attributes.get("data-id"), exc.errors()
                )
        return products
