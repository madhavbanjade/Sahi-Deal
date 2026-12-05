from collections.abc import Callable

import httpx2
import pytest

from sahi_deal.scrapers.base import (
    USER_AGENT,
    HttpScraper,
    RobotsDisallowedError,
    ScrapedProduct,
)

Handler = Callable[[httpx2.Request], httpx2.Response]


class PageScraper(HttpScraper):
    request_delay = 0
    backoff = 0

    def __init__(self, handler: Handler, urls: list[str] | None = None) -> None:
        super().__init__(httpx2.MockTransport(handler))
        self.urls = urls or ["https://shop.test/deals"]
        self.pages: list[str] = []

    def listing_urls(self) -> list[str]:
        return self.urls

    def parse(self, html: str) -> list[ScrapedProduct]:
        self.pages.append(html)
        return []


def _site(
    robots: httpx2.Response, page: Callable[[], httpx2.Response] | None = None
) -> tuple[Handler, list[httpx2.Request]]:
    requests: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        requests.append(request)
        if request.url.path == "/robots.txt":
            return robots
        return page() if page else httpx2.Response(200, text=f"page {request.url.path}")

    return handler, requests


async def test_fetches_pages_with_user_agent_and_reads_robots_once() -> None:
    handler, requests = _site(httpx2.Response(200, text="User-agent: *\nAllow: /"))
    scraper = PageScraper(handler, ["https://shop.test/a", "https://shop.test/b"])

    await scraper.scrape()

    assert scraper.pages == ["page /a", "page /b"]
    assert [r.url.path for r in requests] == ["/robots.txt", "/a", "/b"]
    assert all(r.headers["User-Agent"] == USER_AGENT for r in requests)


async def test_robots_disallow_raises_without_fetching_the_page() -> None:
    handler, requests = _site(httpx2.Response(200, text="User-agent: *\nDisallow: /deals"))

    with pytest.raises(RobotsDisallowedError):
        await PageScraper(handler).scrape()
    assert [r.url.path for r in requests] == ["/robots.txt"]


async def test_missing_robots_allows_everything() -> None:
    handler, _ = _site(httpx2.Response(404))
    scraper = PageScraper(handler)

    await scraper.scrape()

    assert scraper.pages == ["page /deals"]


@pytest.mark.parametrize("status", [403, 503])
async def test_forbidden_or_unreachable_robots_disallows_everything(status: int) -> None:
    handler, _ = _site(httpx2.Response(status))

    with pytest.raises(RobotsDisallowedError):
        await PageScraper(handler).scrape()


async def test_retries_transient_errors_then_succeeds() -> None:
    replies = iter([httpx2.Response(503), httpx2.Response(429), httpx2.Response(200, text="ok")])
    handler, requests = _site(httpx2.Response(404), lambda: next(replies))
    scraper = PageScraper(handler)

    await scraper.scrape()

    assert scraper.pages == ["ok"]
    assert [r.url.path for r in requests] == ["/robots.txt", "/deals", "/deals", "/deals"]


async def test_gives_up_after_max_attempts() -> None:
    handler, requests = _site(httpx2.Response(404), lambda: httpx2.Response(500))

    with pytest.raises(httpx2.HTTPStatusError):
        await PageScraper(handler).scrape()
    assert len(requests) == 1 + PageScraper.max_attempts


async def test_retries_network_errors() -> None:
    calls = iter([httpx2.ConnectError("down"), None])

    def page() -> httpx2.Response:
        error = next(calls)
        if error:
            raise error
        return httpx2.Response(200, text="ok")

    handler, _ = _site(httpx2.Response(404), page)
    scraper = PageScraper(handler)

    await scraper.scrape()

    assert scraper.pages == ["ok"]


async def test_waits_between_requests(monkeypatch: pytest.MonkeyPatch) -> None:
    waits: list[float] = []

    async def fake_sleep(seconds: float) -> None:
        waits.append(seconds)

    monkeypatch.setattr("sahi_deal.scrapers.base.asyncio.sleep", fake_sleep)
    handler, _ = _site(httpx2.Response(200, text="User-agent: *\nCrawl-delay: 5"))
    scraper = PageScraper(handler, ["https://shop.test/a", "https://shop.test/b"])

    await scraper.scrape()

    # Crawl-delay applies to every request after robots.txt: before /a and before /b.
    assert len(waits) == 2
    assert all(4 < wait <= 5 for wait in waits)


async def test_retry_waits_for_backoff_and_retry_after(monkeypatch: pytest.MonkeyPatch) -> None:
    waits: list[float] = []

    async def fake_sleep(seconds: float) -> None:
        waits.append(seconds)

    monkeypatch.setattr("sahi_deal.scrapers.base.asyncio.sleep", fake_sleep)
    replies = iter(
        [
            httpx2.Response(503),
            httpx2.Response(429, headers={"Retry-After": "30"}),
            httpx2.Response(200, text="ok"),
        ]
    )
    handler, _ = _site(httpx2.Response(404), lambda: next(replies))
    scraper = PageScraper(handler)
    scraper.backoff = 4

    await scraper.scrape()

    # No wait before /deals (delay 0); then the 4s backoff, then the 30s Retry-After.
    assert len(waits) == 2
    assert 3 < waits[0] <= 4
    assert 29 < waits[1] <= 30


async def test_redirect_into_disallowed_path_raises() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        if request.url.path == "/robots.txt":
            return httpx2.Response(200, text="User-agent: *\nDisallow: /private")
        if request.url.path == "/deals":
            return httpx2.Response(302, headers={"Location": "/private/deals"})
        return httpx2.Response(200, text="secret")

    with pytest.raises(RobotsDisallowedError, match="redirected"):
        await PageScraper(handler).scrape()
