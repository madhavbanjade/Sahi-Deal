"""Adapter for Kapadaa (kapadaa.com), a WooCommerce clothing store.

Reads the paginated `/shop/` listing. A sale card shows the old price in `<del>` and the sale
price in `<ins>`; a variable product shows its lowest price first. Out-of-stock cards, and cards
that show no price at all (wholesale fabric, priced on request), are skipped.
"""

import re

from selectolax.lexbor import LexborHTMLParser

from sahi_deal.scrapers.base import HttpScraper, ScrapedProduct, attr_of, text_of, validated

BASE_URL = "https://kapadaa.com/"
_POST_ID = re.compile(r"\bpost-(\d+)\b")


class KapadaaScraper(HttpScraper):
    def listing_urls(self) -> list[str]:
        return [f"{BASE_URL}shop/"]

    def next_page(self, html: str) -> str | None:
        return attr_of(LexborHTMLParser(html), "a.next.page-numbers", "href", BASE_URL)

    def parse(self, html: str) -> list[ScrapedProduct]:
        products: list[ScrapedProduct] = []
        for card in LexborHTMLParser(html).css("ul.products > li.product"):
            classes = card.attributes.get("class") or ""
            if "outofstock" in classes:
                continue
            price = text_of(card, ".price ins .amount") or text_of(card, ".price .amount")
            if price is None:
                continue
            post_id = _POST_ID.search(classes)
            product = validated(
                {
                    "external_id": post_id.group(1) if post_id else None,
                    "category": "clothing",
                    "name": text_of(card, ".woocommerce-loop-product__title"),
                    "product_url": attr_of(
                        card, "a.woocommerce-LoopProduct-link", "href", BASE_URL
                    ),
                    "image_url": attr_of(card, "img", "src", BASE_URL),
                    "original_price": text_of(card, ".price del .amount") or price,
                    "discounted_price": price,
                },
                "kapadaa",
            )
            if product is not None:
                products.append(product)
        return products
