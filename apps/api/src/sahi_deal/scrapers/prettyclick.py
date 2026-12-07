"""Adapter for PrettyClick (prettyclickcosmetics.com), an Odoo cosmetics and skincare store.

Reads the paginated `/shop` listing. A sale card shows the sale price as the current price and
the old price as the compare price. Out-of-stock cards are skipped.
"""

from selectolax.lexbor import LexborHTMLParser

from sahi_deal.scrapers.base import HttpScraper, ScrapedProduct, attr_of, text_of, validated

BASE_URL = "https://prettyclickcosmetics.com/"


class PrettyClickScraper(HttpScraper):
    max_pages = 100  # about 52 pages of 20 products

    def listing_urls(self) -> list[str]:
        return [f"{BASE_URL}shop"]

    def next_page(self, html: str) -> str | None:
        return attr_of(
            LexborHTMLParser(html),
            "li.page-item.active + li:not(.disabled) a[href]",
            "href",
            BASE_URL,
        )

    def parse(self, html: str) -> list[ScrapedProduct]:
        products: list[ScrapedProduct] = []
        for card in LexborHTMLParser(html).css(".shop-product-card"):
            button = card.css_first("[data-in-stock]")
            if button is None or button.attributes.get("data-in-stock") != "true":
                continue
            price = text_of(card, ".shop-product-current-price .oe_currency_value")
            product = validated(
                {
                    "external_id": button.attributes.get("data-product-template-id"),
                    "category": "beauty",
                    "name": text_of(card, ".shop-product-name"),
                    "product_url": attr_of(card, "a.shop-product-name", "href", BASE_URL),
                    "image_url": attr_of(card, "img.shop-product-image", "src", BASE_URL),
                    "original_price": text_of(
                        card, ".shop-product-compare-price .oe_currency_value"
                    )
                    or price,
                    "discounted_price": price,
                },
                "prettyclick",
            )
            if product is not None:
                products.append(product)
        return products
