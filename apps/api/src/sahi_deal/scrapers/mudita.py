"""Adapter for Mudita (mudita.com.np), a Magento electronics store in Kathmandu.

Reads the paginated laptop, monitor and accessory listings. Prices come from the price box's
`data-price-amount` (final, and old when on sale). Out-of-stock cards are skipped.
"""

from selectolax.lexbor import LexborHTMLParser, LexborNode

from sahi_deal.scrapers.base import HttpScraper, ScrapedProduct, attr_of, text_of, validated

BASE_URL = "https://mudita.com.np/"
LISTINGS = ["laptops-nepal.html", "monitor.html", "accessories.html"]


def _amount(card: LexborNode, price_type: str) -> str | None:
    node = card.css_first(f'.price-box [data-price-type="{price_type}"]')
    return node.attributes.get("data-price-amount") if node is not None else None


class MuditaScraper(HttpScraper):
    def listing_urls(self) -> list[str]:
        return [BASE_URL + path for path in LISTINGS]

    def next_page(self, html: str) -> str | None:
        return attr_of(LexborHTMLParser(html), ".pages a.action.next", "href", BASE_URL)

    def parse(self, html: str) -> list[ScrapedProduct]:
        products: list[ScrapedProduct] = []
        for card in LexborHTMLParser(html).css("ol.products li.product-item"):
            if card.css_first(".stock.unavailable") is not None:
                continue
            price_box = card.css_first(".price-box")
            final = _amount(card, "finalPrice")
            product = validated(
                {
                    "external_id": price_box.attributes.get("data-product-id")
                    if price_box is not None
                    else None,
                    "category": "electronics",
                    "name": text_of(card, "a.product-item-link"),
                    "product_url": attr_of(card, "a.product-item-link", "href", BASE_URL),
                    "image_url": attr_of(card, "img.product-image-photo", "src", BASE_URL),
                    "original_price": _amount(card, "oldPrice") or final,
                    "discounted_price": final,
                },
                "mudita",
            )
            if product is not None:
                products.append(product)
        return products
