"""The adapter contract: `BaseScraper` subclasses turn store pages into `ScrapedProduct`s."""

import re
from abc import ABC, abstractmethod
from decimal import Decimal
from typing import Literal, Self

from pydantic import BaseModel, Field, HttpUrl, field_validator, model_validator

# Must match the category slugs seeded in `sahi_deal.db.seed`.
CategorySlug = Literal["clothing", "food", "electronics"]

_PRICE_NOISE = re.compile(r"(?i)\s|,|rs\.?|npr|रु\.?")


class ScrapedProduct(BaseModel):
    """One product as read from a store page, validated before it reaches the database."""

    external_id: str = Field(min_length=1, max_length=255)
    category: CategorySlug
    name: str = Field(min_length=1)
    product_url: HttpUrl
    image_url: HttpUrl | None = None
    original_price: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    discounted_price: Decimal = Field(ge=0, max_digits=12, decimal_places=2)

    @field_validator("external_id", "name", mode="before")
    @classmethod
    def _strip(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value

    @field_validator("original_price", "discounted_price", mode="before")
    @classmethod
    def _parse_price(cls, value: object) -> object:
        """Accept store formatting such as "Rs. 1,200" or "NPR 999.00"."""
        return _PRICE_NOISE.sub("", value) if isinstance(value, str) else value

    @model_validator(mode="after")
    def _discount_not_above_original(self) -> Self:
        if self.discounted_price > self.original_price:
            raise ValueError("discounted_price must not exceed original_price")
        return self


class BaseScraper(ABC):
    """A store adapter: which pages to read, how to fetch one, and how to parse it."""

    @abstractmethod
    def listing_urls(self) -> list[str]: ...

    @abstractmethod
    async def fetch(self, url: str) -> str: ...

    @abstractmethod
    def parse(self, html: str) -> list[ScrapedProduct]: ...

    async def scrape(self) -> list[ScrapedProduct]:
        """Fetch and parse every listing page, in order."""
        products: list[ScrapedProduct] = []
        for url in self.listing_urls():
            products.extend(self.parse(await self.fetch(url)))
        return products
