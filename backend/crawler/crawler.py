from concurrent.futures import ThreadPoolExecutor, as_completed
from concurrent.futures import TimeoutError as FuturesTimeout
from dataclasses import dataclass
from typing import List, Optional

from backend.crawler.url_manager import URLManager
from backend.crawler.robots import RobotsChecker
from backend.crawler.page_fetcher import PageFetcher, FetchError
from backend.crawler.html_parser import HTMLParser, ParsedPage
from backend.utils.logging import get_logger
from backend.utils.urls import is_valid_http_url

logger = get_logger(__name__)

_SEARCH_BACKENDS = ["bing", "brave", "google", "mojeek", "startpage"]


class CrawledPage(ParsedPage):
    pass


@dataclass
class DiscoveredResult:
    url: str
    title: str
    snippet: str


class Crawler:
    def __init__(
        self,
        url_manager: URLManager,
        robots_checker: RobotsChecker,
        page_fetcher: PageFetcher,
        html_parser: HTMLParser,
    ):
        self.url_manager = url_manager
        self.robots_checker = robots_checker
        self.page_fetcher = page_fetcher
        self.html_parser = html_parser
        self._preferred_backend: Optional[str] = None

    def _backend_order(self) -> List[str]:
        preferred = self._preferred_backend
        if preferred is None:
            return list(_SEARCH_BACKENDS)
        return [preferred] + [b for b in _SEARCH_BACKENDS if b != preferred]

    def discover_results(self, query: str, limit: int = 10) -> List[DiscoveredResult]:
        try:
            from ddgs import DDGS
        except ImportError:
            logger.error("ddgs is not installed; cannot discover results. pip install ddgs")
            return []

        for backend in self._backend_order():
            try:
                with DDGS(timeout=8) as ddgs:
                    raw_results = ddgs.text(query, max_results=limit, backend=backend)
            except Exception as exc:
                logger.warning(
                    "DDGS backend=%s failed for %r (%s: %s); trying next backend",
                    backend, query, type(exc).__name__, exc,
                )
                continue

            results: List[DiscoveredResult] = []
            seen = set()
            for item in raw_results or []:
                url = item.get("href") or item.get("url")
                if not url or not is_valid_http_url(url):
                    continue
                normalized = self.url_manager.normalize(url)
                if normalized in seen:
                    continue
                seen.add(normalized)
                results.append(
                    DiscoveredResult(
                        url=normalized,
                        title=(item.get("title") or "").strip(),
                        snippet=(item.get("body") or "").strip(),
                    )
                )
                if len(results) >= limit:
                    break

            if results:
                self._preferred_backend = backend
                logger.info("Discovered %d results for %r using backend=%s", len(results), query, backend)
                return results

        logger.warning("All DDGS search backends failed for %r; no results found.", query)
        return []

    def crawl_url(self, url: str) -> Optional[CrawledPage]:
        normalized = self.url_manager.normalize(url)

        if not self.robots_checker.is_allowed(normalized):
            logger.info("Skipping %s: disallowed by robots.txt", normalized)
            return None

        try:
            fetched = self.page_fetcher.fetch(normalized)
        except FetchError as exc:
            logger.info("Skipping %s: %s", normalized, exc)
            return None

        try:
            parsed = self.html_parser.parse(fetched.content, base_url=fetched.url)
        except Exception as exc:
            logger.info("Failed to parse %s: %s", normalized, exc)
            return None

        if not parsed.text:
            return None

        return CrawledPage(
            title=parsed.title,
            text=parsed.text,
            links=parsed.links,
            metadata={
                **parsed.metadata,
                "url": fetched.url,
                "requested_url": normalized,
            },
        )

    def crawl_many(
        self,
        urls: List[str],
        max_concurrency: int = 5,
        deadline_seconds: Optional[float] = None,
    ) -> List[CrawledPage]:
        pages: List[CrawledPage] = []
        if not urls:
            return pages

        executor = ThreadPoolExecutor(max_workers=max(1, max_concurrency))
        futures = {executor.submit(self.crawl_url, url): url for url in urls}
        try:
            for future in as_completed(futures, timeout=deadline_seconds):
                try:
                    page = future.result()
                except Exception as exc:
                    logger.info("Crawl task for %s raised: %s", futures[future], exc)
                    continue
                if page is not None:
                    pages.append(page)
        except FuturesTimeout:
            logger.info("Crawl deadline reached with %d of %d pages fetched", len(pages), len(urls))
        finally:
            executor.shutdown(wait=False, cancel_futures=True)

        return pages
