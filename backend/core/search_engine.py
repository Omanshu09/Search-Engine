import hashlib
import threading
import time
from concurrent.futures import ThreadPoolExecutor, wait
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from backend.ai.semantic_search import SemanticSearch
from backend.core.passages import best_passage
from backend.core.query_processor import QueryProcessor
from backend.core.ranking_engine import RankingEngine
from backend.core.trust import DISCOVERY_DOMAINS, TrustedSource, classify
from backend.crawler.crawler import CrawledPage, Crawler, DiscoveredResult
from backend.indexing.index_manager import IndexManager
from backend.models.search_models import SearchRequest, SearchResponse, SearchResultItem
from backend.utils.logging import get_logger
from backend.utils.text import truncate
from backend.utils.urls import get_domain

logger = get_logger(__name__)

_MAX_INDEXED_CHARS = 30000
_MAX_CACHE_ENTRIES = 64
_GENERAL_QUERY_LIMIT = 30
_DISCOVERY_WORKERS = 6


def _doc_id_for_url(url: str) -> str:
    return hashlib.sha1(url.encode("utf-8")).hexdigest()[:16]


def _normalize_scores(scores: dict) -> dict:
    if not scores:
        return {}
    values = list(scores.values())
    lo, hi = min(values), max(values)
    if hi == lo:
        return {k: (1.0 if hi > 0 else 0.0) for k in scores}
    return {k: (v - lo) / (hi - lo) for k, v in scores.items()}


@dataclass
class _Candidate:
    doc_id: str
    url: str
    title: str
    excerpt: str
    trusted: TrustedSource


class SearchEngine:
    def __init__(
        self,
        index_manager: IndexManager,
        query_processor: QueryProcessor,
        crawler: Crawler,
        semantic_search: SemanticSearch,
        ranking_engine: RankingEngine,
        seed_urls_per_query: int = 8,
        max_crawl_concurrency: int = 8,
        max_results_per_domain: int = 2,
        crawl_pool_size: int = 16,
        discovery_deadline_seconds: float = 12,
        crawl_deadline_seconds: float = 10,
        cache_ttl_seconds: float = 900,
    ):
        self.index_manager = index_manager
        self.query_processor = query_processor
        self.crawler = crawler
        self.semantic_search = semantic_search
        self.ranking_engine = ranking_engine
        self.seed_urls_per_query = seed_urls_per_query
        self.max_crawl_concurrency = max_crawl_concurrency
        self.max_results_per_domain = max_results_per_domain
        self.crawl_pool_size = crawl_pool_size
        self.discovery_deadline_seconds = discovery_deadline_seconds
        self.crawl_deadline_seconds = crawl_deadline_seconds
        self.cache_ttl_seconds = cache_ttl_seconds
        self._index_lock = threading.Lock()
        self._cache_lock = threading.Lock()
        self._cache: Dict[Tuple[str, int, bool], Tuple[float, SearchResponse]] = {}

    def search(self, request: SearchRequest) -> SearchResponse:
        if request.mode == "web":
            return self._search_web(request)
        return self._search_evidence(request)

    def _search_web(self, request: SearchRequest) -> SearchResponse:
        started = time.perf_counter()
        discovered = self.crawler.discover_results(request.query, limit=request.top_k)
        results = [
            SearchResultItem(
                id=_doc_id_for_url(item.url),
                title=item.title or get_domain(item.url),
                url=item.url,
                snippet=truncate(item.snippet, 280),
                score=0.0,
                source_domain=get_domain(item.url),
            )
            for item in discovered
        ]
        took_ms = (time.perf_counter() - started) * 1000
        return SearchResponse(
            query=request.query, mode="web", results=results, total_results=len(results), took_ms=took_ms
        )

    def _search_evidence(self, request: SearchRequest) -> SearchResponse:
        started = time.perf_counter()
        cache_key = (request.query.strip().lower(), request.top_k, request.use_semantic_search)
        cached = self._cache_get(cache_key)
        if cached is not None:
            return cached.model_copy(update={"took_ms": (time.perf_counter() - started) * 1000})

        discovered = self._discover_trusted(request.query)
        pool = self._select_pool(discovered)
        pages = self.crawler.crawl_many(
            [item.url for item in pool],
            max_concurrency=self.max_crawl_concurrency,
            deadline_seconds=self.crawl_deadline_seconds,
        )
        pages_by_url = {page.metadata.get("requested_url"): page for page in pages}

        candidates: Dict[str, _Candidate] = {}
        with self._index_lock:
            for item in pool:
                candidate = self._index_candidate(item, pages_by_url.get(item.url), request.query)
                if candidate is not None:
                    candidates.setdefault(candidate.doc_id, candidate)

            doc_ids = list(candidates)
            bm25_scores = dict(
                self.index_manager.keyword_search(request.query, top_k=len(doc_ids), restrict_to=doc_ids)
            )
            doc_ids = [doc_id for doc_id in doc_ids if doc_id in bm25_scores]

            semantic_scores = {}
            if request.use_semantic_search and doc_ids:
                doc_vectors = self.index_manager.document_vectors(doc_ids)
                semantic_scores = dict(self.semantic_search.search(request.query, doc_vectors, top_k=len(doc_ids)))

        bm25_norm = _normalize_scores({doc_id: bm25_scores[doc_id] for doc_id in doc_ids})
        semantic_norm = _normalize_scores(semantic_scores)
        ranked = self.ranking_engine.rank(
            [
                {
                    "doc_id": doc_id,
                    "bm25_score": bm25_norm.get(doc_id, 0.0),
                    "semantic_score": semantic_norm.get(doc_id, 0.0),
                }
                for doc_id in doc_ids
            ]
        )

        results: List[SearchResultItem] = []
        for entry in self._pick_diverse(ranked, candidates, request.top_k):
            candidate = candidates[entry["doc_id"]]
            results.append(
                SearchResultItem(
                    id=candidate.doc_id,
                    title=truncate(candidate.title, 140),
                    url=candidate.url,
                    snippet=candidate.excerpt,
                    score=round(entry["final_score"], 4),
                    source_domain=get_domain(candidate.url),
                    source_label=candidate.trusted.label,
                    source_type=candidate.trusted.category,
                )
            )

        took_ms = (time.perf_counter() - started) * 1000
        response = SearchResponse(
            query=request.query, mode="evidence", results=results, total_results=len(results), took_ms=took_ms
        )
        if results:
            self._cache_put(cache_key, response)
        return response

    def _discover_trusted(self, query: str) -> List[DiscoveredResult]:
        searches = [(query, _GENERAL_QUERY_LIMIT)] + [
            (f"{query} site:{domain}", self.seed_urls_per_query) for domain in DISCOVERY_DOMAINS
        ]
        pool = ThreadPoolExecutor(max_workers=_DISCOVERY_WORKERS)
        futures = [pool.submit(self.crawler.discover_results, text, limit) for text, limit in searches]
        wait(futures, timeout=self.discovery_deadline_seconds)
        pool.shutdown(wait=False, cancel_futures=True)

        found: List[DiscoveredResult] = []
        seen = set()
        for future in futures:
            if not future.done() or future.cancelled():
                continue
            try:
                results = future.result()
            except Exception as exc:
                logger.warning("Discovery task failed (%s: %s)", type(exc).__name__, exc)
                continue
            for item in results:
                if item.url in seen or classify(item.url) is None:
                    continue
                seen.add(item.url)
                found.append(item)
        return found

    def _select_pool(self, discovered: List[DiscoveredResult]) -> List[DiscoveredResult]:
        selected: List[DiscoveredResult] = []
        per_label: Dict[str, int] = {}
        leftovers: List[DiscoveredResult] = []
        for item in discovered:
            label = classify(item.url).label
            if per_label.get(label, 0) < self.max_results_per_domain:
                per_label[label] = per_label.get(label, 0) + 1
                selected.append(item)
            else:
                leftovers.append(item)
        selected.extend(leftovers)
        return selected[: self.crawl_pool_size]

    def _index_candidate(
        self, item: DiscoveredResult, page: Optional[CrawledPage], query: str
    ) -> Optional[_Candidate]:
        if page is not None:
            url = page.metadata.get("url") or item.url
            body = page.text[:_MAX_INDEXED_CHARS]
            title = page.title or item.title
            doc_id = _doc_id_for_url(url)
        else:
            url = item.url
            body = ""
            title = item.title
            doc_id = _doc_id_for_url(url + "#snippet")

        trusted = classify(url)
        if trusted is None:
            return None

        title = title or get_domain(url)
        text = ". ".join(part for part in (title, item.snippet, body) if part)
        self.index_manager.index_document(doc_id, url=url, title=title, text=text)

        excerpt = best_passage(body, query) if body else ""
        if not excerpt:
            excerpt = truncate(item.snippet or body, 320)
        return _Candidate(doc_id=doc_id, url=url, title=title, excerpt=excerpt, trusted=trusted)

    def _pick_diverse(self, ranked: List[dict], candidates: Dict[str, _Candidate], limit: int) -> List[dict]:
        picked: List[dict] = []
        skipped: List[dict] = []
        per_label: Dict[str, int] = {}
        for entry in ranked:
            label = candidates[entry["doc_id"]].trusted.label
            if len(picked) < limit and per_label.get(label, 0) < self.max_results_per_domain:
                per_label[label] = per_label.get(label, 0) + 1
                picked.append(entry)
            else:
                skipped.append(entry)
        picked.extend(skipped[: max(limit - len(picked), 0)])
        picked.sort(key=lambda entry: entry["final_score"], reverse=True)
        return picked

    def _cache_get(self, key) -> Optional[SearchResponse]:
        with self._cache_lock:
            entry = self._cache.get(key)
            if entry is None:
                return None
            stored_at, response = entry
            if time.time() - stored_at > self.cache_ttl_seconds:
                del self._cache[key]
                return None
            return response

    def _cache_put(self, key, response: SearchResponse) -> None:
        with self._cache_lock:
            if len(self._cache) >= _MAX_CACHE_ENTRIES:
                oldest = min(self._cache, key=lambda k: self._cache[k][0])
                del self._cache[oldest]
            self._cache[key] = (time.time(), response)
