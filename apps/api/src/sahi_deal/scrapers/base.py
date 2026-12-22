"""The adapter contract: `BaseScraper` subclasses turn store pages into `ScrapedProduct`s."""

import asyncio
import logging
import re
import time
from abc import ABC, abstractmethod
from decimal import Decimal
from typing import Literal, Self
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser

import httpx2
from pydantic import (
    BaseModel,
    Field,
    HttpUrl,
    ValidationError,
    field_validator,
    model_validator,
)
from selectolax.lexbor import LexborHTMLParser, LexborNode

logger = logging.getLogger(__name__)

# Must match the category slugs seeded in `sahi_deal.db.seed`.
CategorySlug = Literal["clothing", "food", "electronics", "beauty"]

_PRICE_NOISE = re.compile(r"(?i)\s|,|rs\.?|npr|रु\.?|₨")


class ScrapedProduct(BaseModel):
    """One product as read from a store page, validated before it reaches the database."""

    external_id: str = Field(min_length=1, max_length=255)
    # None: the store has no single category; ingest classifies the product by its name.
    category: CategorySlug | None = None
    # Over-long names fail validation, so `validated` skips the card instead of the run failing.
    name: str = Field(min_length=1, max_length=500)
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

    # Stops a pagination loop on a site that keeps linking to "next". Reaching it fails the run,
    # since ingesting a partial catalogue would deactivate every product past the cap.
    max_pages = 50

    @abstractmethod
    def listing_urls(self) -> list[str]: ...

    @abstractmethod
    async def fetch(self, url: str) -> str: ...

    @abstractmethod
    def parse(self, html: str) -> list[ScrapedProduct]: ...

    def next_page(self, html: str) -> str | None:
        """The URL of the listing page after `html`; None when it is the last."""
        return None

    async def scrape(self) -> list[ScrapedProduct]:
        """Fetch and parse every listing page, following `next_page` from each, in order."""
        products: list[ScrapedProduct] = []
        for url in self.listing_urls():
            next_url: str | None = url
            pages = 0
            while next_url is not None and pages < self.max_pages:
                html = await self.fetch(next_url)
                products.extend(self.parse(html))
                next_url, pages = self.next_page(html), pages + 1
            if next_url is not None:
                raise RuntimeError(f"{url} has more than {self.max_pages} pages")
        return products


def text_of(node: LexborNode, selector: str) -> str | None:
    """Stripped text of the first match of `selector` inside `node`, or None."""
    match = node.css_first(selector)
    return match.text(strip=True) if match is not None else None


def attr_of(
    node: LexborNode | LexborHTMLParser, selector: str, name: str, base_url: str
) -> str | None:
    """Attribute `name` of the first match of `selector`, resolved against `base_url`."""
    match = node.css_first(selector)
    value = match.attributes.get(name) if match is not None else None
    return urljoin(base_url, value) if value else None


def validated(raw: dict[str, object], store: str) -> ScrapedProduct | None:
    """`raw` as a `ScrapedProduct`, or None (logged) when a card fails validation."""
    try:
        return ScrapedProduct.model_validate(raw)
    except ValidationError as exc:
        logger.warning("skipping %s card %r: %s", store, raw.get("external_id"), exc.errors())
        return None


USER_AGENT = "SahiDealBot/0.1 (+https://github.com/madhavbanjade/Sahi-Deal)"
_RETRY_STATUSES = {429, 500, 502, 503, 504}


class RobotsDisallowedError(Exception):
    """robots.txt forbids the URL, or could not be read and so forbids everything."""


class HttpScraper(BaseScraper):
    """A `BaseScraper` that fetches over HTTP politely.

    It identifies itself with `USER_AGENT`, obeys robots.txt (and its Crawl-delay), waits
    `request_delay` seconds between requests and retries network errors, 429 and 5xx with
    exponential backoff. One client and one robots.txt per host are shared by a `scrape()`.
    """

    request_delay = 2.0
    max_attempts = 3
    backoff = 1.0
    timeout = 20.0

    def __init__(self, transport: httpx2.AsyncBaseTransport | None = None) -> None:
        self._transport = transport
        self._client: httpx2.AsyncClient | None = None
        self._robots: dict[str, RobotFileParser] = {}
        self._last_request = 0.0

    async def scrape(self) -> list[ScrapedProduct]:
        async with httpx2.AsyncClient(
            headers={"User-Agent": USER_AGENT},
            timeout=self.timeout,
            follow_redirects=True,
            transport=self._transport,
        ) as client:
            self._client, self._robots, self._last_request = client, {}, 0.0
            try:
                return await super().scrape()
            finally:
                self._client = None

    async def fetch(self, url: str) -> str:
        robots = await self._robots_for(url)
        if not robots.can_fetch(USER_AGENT, url):
            raise RobotsDisallowedError(f"robots.txt disallows {url}")
        response = await self._get(url, robots.crawl_delay(USER_AGENT))
        final_url = str(response.url)
        if final_url != url and not (await self._robots_for(final_url)).can_fetch(
            USER_AGENT, final_url
        ):
            raise RobotsDisallowedError(f"robots.txt disallows {final_url} (redirected from {url})")
        response.raise_for_status()
        return response.text

    async def _robots_for(self, url: str) -> RobotFileParser:
        parts = urlsplit(url)
        origin = f"{parts.scheme}://{parts.netloc}"
        if origin not in self._robots:
            robots = RobotFileParser()
            try:
                response = await self._get(f"{origin}/robots.txt", None)
            except httpx2.HTTPError:
                response = None
            if (
                response is None
                or response.status_code >= 500
                or response.status_code in (401, 403)
            ):
                robots.parse(["User-agent: *", "Disallow: /"])  # unreadable or forbidden
            elif response.status_code >= 400:
                robots.parse([])  # no robots.txt: everything is allowed
            else:
                robots.parse(response.text.splitlines())
            self._robots[origin] = robots
        return self._robots[origin]

    async def _get(self, url: str, crawl_delay: str | float | None) -> httpx2.Response:
        """GET `url` after the polite delay, retrying transient failures with backoff.

        A retry waits at least the backoff (or the server's Retry-After, up to a minute) on top
        of the time since the last response.
        """
        if self._client is None:
            raise RuntimeError("fetch() runs only inside scrape()")
        pause = max(self.request_delay, float(crawl_delay or 0))
        for attempt in range(1, self.max_attempts + 1):
            wait = self._last_request + pause - time.monotonic()
            if self._last_request and wait > 0:
                await asyncio.sleep(wait)
            try:
                response = await self._client.get(url)
            except httpx2.TransportError:
                if attempt == self.max_attempts:
                    raise
                retry_after = None
            else:
                if response.status_code not in _RETRY_STATUSES or attempt == self.max_attempts:
                    self._last_request = time.monotonic()
                    return response
                retry_after = response.headers.get("Retry-After")
            self._last_request = time.monotonic()
            pause = max(pause, self.backoff * 2 ** (attempt - 1), _seconds(retry_after))
            logger.info("retrying %s in %.1fs (attempt %d)", url, pause, attempt + 1)
        raise AssertionError("unreachable")


def _seconds(retry_after: str | None) -> float:
    """Retry-After in seconds, capped at a minute; 0 for an HTTP date or nothing."""
    return min(float(retry_after), 60.0) if retry_after and retry_after.isdigit() else 0.0
