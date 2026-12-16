"""Generic readers for the product JSON that store platforms publish, so a store is a config row.

`ShopifyScraper` reads `/products.json`; `WooScraper` reads the WooCommerce Store API's sale items.
`BrowserScraper` loads a JavaScript-rendered store page in headless Chromium (this app's
`browser/` script) and reads the cards with a crossed-out price. All run through `HttpScraper`,
so robots.txt and the user agent still apply.
"""

import asyncio
import json
import re
from decimal import Decimal
from html import unescape
from pathlib import Path
from typing import Any

import httpx2

from sahi_deal.scrapers.base import (
    USER_AGENT,
    HttpScraper,
    RobotsDisallowedError,
    ScrapedProduct,
    validated,
)

READ_SALES = Path(__file__).resolve().parents[3] / "browser" / "read_sales.mjs"


class _PlatformScraper(HttpScraper):
    platform = ""
    per_page = 100

    def __init__(
        self,
        base_url: str,
        category: str | None,
        transport: httpx2.AsyncBaseTransport | None = None,
    ) -> None:
        super().__init__(transport)
        self.base_url = base_url.rstrip("/")
        self.category = category
        self._page = 1

    def page_url(self, page: int) -> str:
        raise NotImplementedError

    def items(self, body: str) -> list[dict[str, Any]]:
        raise NotImplementedError

    def to_raw(self, item: dict[str, Any]) -> dict[str, object] | None:
        raise NotImplementedError

    def listing_urls(self) -> list[str]:
        self._page = 1
        return [self.page_url(1)]

    def next_page(self, html: str) -> str | None:
        if len(self.items(html)) < self.per_page:
            return None
        self._page += 1
        return self.page_url(self._page)

    def parse(self, html: str) -> list[ScrapedProduct]:
        products: list[ScrapedProduct] = []
        for item in self.items(html):
            raw = self.to_raw(item)
            product = validated(raw, self.platform) if raw is not None else None
            if product is not None:
                products.append(product)
        return products


class ShopifyScraper(_PlatformScraper):
    """Every product, priced by its available variant with the biggest discount."""

    platform = "shopify"
    per_page = 250

    def page_url(self, page: int) -> str:
        return f"{self.base_url}/products.json?limit={self.per_page}&page={page}"

    def items(self, body: str) -> list[dict[str, Any]]:
        return json.loads(body)["products"]

    def to_raw(self, item: dict[str, Any]) -> dict[str, object] | None:
        prices = [
            (
                Decimal(v["price"]),
                max(Decimal(v.get("compare_at_price") or v["price"]), Decimal(v["price"])),
            )
            for v in item.get("variants", [])
            if v.get("available")
        ]
        if not prices:
            return None
        sale, original = max(prices, key=lambda p: p[1] - p[0])
        images: list[dict[str, Any]] = item.get("images") or []
        return {
            "external_id": str(item["id"]),
            "category": self.category,
            "name": item.get("title"),
            "product_url": f"{self.base_url}/products/{item['handle']}",
            "image_url": images[0]["src"] if images else None,
            "original_price": original,
            "discounted_price": sale,
        }


class WooScraper(_PlatformScraper):
    """The store's on-sale, in-stock products from the Store API."""

    platform = "woocommerce"

    def page_url(self, page: int) -> str:
        return (
            f"{self.base_url}/wp-json/wc/store/v1/products"
            f"?on_sale=true&per_page={self.per_page}&page={page}"
        )

    def items(self, body: str) -> list[dict[str, Any]]:
        return json.loads(body)

    def to_raw(self, item: dict[str, Any]) -> dict[str, object] | None:
        if not item.get("is_in_stock"):
            return None
        prices = item["prices"]
        unit = Decimal(10) ** int(prices.get("currency_minor_unit", 0))
        images: list[dict[str, Any]] = item.get("images") or []
        return {
            "external_id": str(item["id"]),
            "category": self.category,
            "name": unescape(item.get("name") or ""),
            "product_url": item.get("permalink"),
            "image_url": images[0]["src"] if images else None,
            "original_price": Decimal(prices["regular_price"]) / unit,
            "discounted_price": Decimal(prices["sale_price"]) / unit,
        }


# Words that place a product from a mixed sale page (a store with no category) in a category,
# checked in this order. A name that matches none is skipped.
# shortcut: keyword guessing, wrong for odd names; use the store's own breadcrumbs if that matters.
_CATEGORY_WORDS: list[tuple[str, re.Pattern[str]]] = [
    (cat, re.compile(r"\b(?:" + "|".join(words) + r")", re.IGNORECASE))
    for cat, words in [
        (
            "beauty",
            [
                "lipstick",
                "lip ",
                "mascara",
                "eyeliner",
                "kajal",
                "foundation",
                "concealer",
                "serum",
                "moisturi[sz]er",
                "sunscreen",
                "spf",
                "face ?wash",
                "cleanser",
                "toner",
                "lotion",
                "shampoo",
                "conditioner",
                "hair ?oil",
                "perfume",
                "deodorant",
                "body ?spray",
                "nail",
                "makeup",
                "cosmetic",
                "skin ?care",
                "face ?mask",
                "sheet ?mask",
                "cream",
                "trimmer",
                "shaver",
            ],
        ),
        (
            "electronics",
            [
                "phone",
                "smartphone",
                "mobile",
                "laptop",
                "notebook",
                "tablet",
                "ipad",
                "tv\\b",
                "television",
                "monitor",
                "speaker",
                "earbud",
                "earphone",
                "headphone",
                "neckband",
                "smart ?watch",
                "charger",
                "power ?bank",
                "camera",
                "printer",
                "router",
                "keyboard",
                "mouse",
                "refrigerator",
                "fridge",
                "washing machine",
                "air ?conditioner",
                "microwave",
                "oven",
                "air ?fryer",
                "blender",
                "mixer",
                "kettle",
                "induction",
                "vacuum",
                "iron\\b",
                "heater",
                "fan\\b",
                "ssd",
                "hard ?drive",
                "usb",
                "bluetooth",
                "gaming",
                "console",
            ],
        ),
        (
            "clothing",
            [
                "shoe",
                "sneaker",
                "sandal",
                "slipper",
                "boot",
                "loafer",
                "heel",
                "t-?shirt",
                "shirt",
                "jeans",
                "trouser",
                "pant",
                "jacket",
                "hoodie",
                "sweater",
                "sweatshirt",
                "kurta",
                "saree",
                "sari",
                "dress",
                "skirt",
                "top\\b",
                "shorts",
                "leggings",
                "blazer",
                "coat",
                "cardigan",
                "socks",
                "cap\\b",
                "bag\\b",
                "backpack",
            ],
        ),
        (
            "food",
            [
                "rice",
                "atta",
                "flour",
                "dal\\b",
                "oil\\b",
                "ghee",
                "sugar",
                "salt",
                "tea\\b",
                "coffee",
                "milk",
                "biscuit",
                "cookie",
                "chocolate",
                "noodle",
                "snack",
                "juice",
                "honey",
                "spice",
                "masala",
                "nuts?\\b",
                "almond",
                "cashew",
                "ketchup",
                "sauce",
                "cereal",
                "oats",
                "pasta",
                "chips",
                "drink",
                "syrup",
            ],
        ),
    ]
]


def guess_category(name: str) -> str | None:
    """The category a product name points to, or None when no keyword matches."""
    return next((cat for cat, words in _CATEGORY_WORDS if words.search(name)), None)


class BrowserScraper(_PlatformScraper):
    """The discounted cards on the store's page (`website_url`), as headless Chromium renders it.

    shortcut: reads one page only and does not re-check robots.txt after a browser redirect;
    give the store a sale-page URL as its website_url if its home page shows too few deals.
    """

    platform = "browser"
    timeout = 120.0
    read_args: tuple[str, ...] = ()

    def page_url(self, page: int) -> str:
        return self.base_url

    def next_page(self, html: str) -> str | None:
        return None

    async def fetch(self, url: str) -> str:
        if not (await self._robots_for(url)).can_fetch(USER_AGENT, url):
            raise RobotsDisallowedError(f"robots.txt disallows {url}")
        proc = await asyncio.create_subprocess_exec(
            "node",
            str(READ_SALES),
            url,
            *self.read_args,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        try:
            out, err = await asyncio.wait_for(proc.communicate(), self.timeout)
        except BaseException:  # timeout or cancellation: don't leave node (and Chromium) running
            proc.kill()
            await proc.wait()
            raise
        if proc.returncode != 0:
            raise RuntimeError(
                f"browser read of {url} failed: {err.decode(errors='replace')[-500:]}"
            )
        return out.decode()

    def items(self, body: str) -> list[dict[str, Any]]:
        return json.loads(body)

    def to_raw(self, item: dict[str, Any]) -> dict[str, object] | None:
        category = self.category or guess_category(item["name"])
        if category is None:
            return None
        return {
            "external_id": item["url"][-255:],
            "category": category,
            "name": item["name"],
            "product_url": item["url"],
            "image_url": item.get("image"),
            "original_price": Decimal(str(item["original"])),
            "discounted_price": Decimal(str(item["price"])),
        }


class SearchScraper(BrowserScraper):
    """Every priced card on a store's search results page (`base_url`), full price included."""

    read_args = ("--all",)


PLATFORMS: dict[str, type[_PlatformScraper]] = {
    "shopify": ShopifyScraper,
    "woocommerce": WooScraper,
    "browser": BrowserScraper,
}
