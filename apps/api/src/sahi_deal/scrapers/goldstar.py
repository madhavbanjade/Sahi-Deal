"""Adapter for Goldstar (goldstarshoes.com), a WooCommerce shoe store.

Reads WooCommerce's public Store API instead of the theme's HTML. Prices come in the currency's
minor unit. Out-of-stock products are skipped.

shortcut: a variable product reports its lowest price and lowest regular price, which may come
from different variations, so its discount can be understated; read variations if that matters.
"""

import json
from decimal import Decimal

from sahi_deal.scrapers.base import HttpScraper, ScrapedProduct, validated

PER_PAGE = 100
API_URL = f"https://goldstarshoes.com/wp-json/wc/store/v1/products?per_page={PER_PAGE}"


class GoldstarScraper(HttpScraper):
    def listing_urls(self) -> list[str]:
        return [API_URL]

    def parse(self, html: str) -> list[ScrapedProduct]:
        items = json.loads(html)
        if len(items) >= PER_PAGE:
            # Ingesting a partial catalogue would deactivate every product past the first page.
            raise RuntimeError(f"goldstar returned {len(items)} products; add pagination")
        products: list[ScrapedProduct] = []
        for item in items:
            if not item.get("is_in_stock"):
                continue
            prices = item["prices"]
            scale = Decimal(10) ** int(prices["currency_minor_unit"])
            product = validated(
                {
                    "external_id": str(item["id"]),
                    "category": "clothing",
                    "name": item["name"],
                    "product_url": item["permalink"],
                    "image_url": item["images"][0]["src"] if item["images"] else None,
                    "original_price": Decimal(prices["regular_price"]) / scale,
                    "discounted_price": Decimal(prices["price"]) / scale,
                },
                "goldstar",
            )
            if product is not None:
                products.append(product)
        return products
