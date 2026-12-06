from backend.ai.claim_extractor import ClaimExtractor
from backend.ai.embeddings import EmbeddingClient
from backend.ai.llm import LLMClient
from backend.ai.rag import RAGSynthesizer
from backend.ai.semantic_search import SemanticSearch
from backend.core.citation_engine import CitationEngine
from backend.core.evidence_engine import EvidenceEngine
from backend.core.query_processor import QueryProcessor
from backend.core.ranking_engine import RankingEngine
from backend.core.research_engine import ResearchEngine
from backend.core.search_engine import SearchEngine
from backend.crawler.crawler import CrawledPage, DiscoveredResult
from backend.indexing.index_manager import IndexManager
from backend.models.research_models import ResearchRequest
from backend.models.search_models import SearchRequest

_AI_TEXT = (
    "Artificial intelligence is the capability of computer systems to perform tasks that normally need human intelligence. "
    "Modern artificial intelligence relies on machine learning models trained on large datasets of examples."
)


class FakeCrawler:
    def __init__(self, results_by_query, pages_by_url):
        self.results_by_query = results_by_query
        self.pages_by_url = pages_by_url
        self.discover_calls = 0

    def discover_results(self, query, limit=10):
        self.discover_calls += 1
        return list(self.results_by_query.get(query, []))[:limit]

    def crawl_many(self, urls, max_concurrency=5, deadline_seconds=None):
        return [self.pages_by_url[url] for url in urls if url in self.pages_by_url]


class FakeLLM(LLMClient):
    def __init__(self, fail=False):
        super().__init__(provider="fake", api_key="key")
        self.fail = fail
        self.calls = []

    def complete(self, prompt, max_tokens=1000):
        self.calls.append(prompt)
        if self.fail:
            raise RuntimeError("provider down")
        if prompt.startswith("List the distinct"):
            return "Artificial intelligence lets computers perform tasks needing human intelligence.\nMachine learning drives modern artificial intelligence."
        return "Artificial intelligence lets computers do tasks that need human intelligence [1]."


def _result(url, title="AI", snippet="Artificial intelligence overview for readers and learners everywhere."):
    return DiscoveredResult(url=url, title=title, snippet=snippet)


def _page(url, text=_AI_TEXT, title="Artificial intelligence"):
    return CrawledPage(title=title, text=text, links=[], metadata={"url": url, "requested_url": url})


def _build_engine(crawler):
    embeddings = EmbeddingClient()
    return SearchEngine(
        index_manager=IndexManager(storage_path="", embedding_client=embeddings),
        query_processor=QueryProcessor(),
        crawler=crawler,
        semantic_search=SemanticSearch(embedding_client=embeddings),
        ranking_engine=RankingEngine(),
    )


def _sample_crawler():
    general = [
        _result("https://en.wikipedia.org/wiki/Artificial_intelligence"),
        _result("https://en.wikipedia.org/wiki/History_of_artificial_intelligence"),
        _result("https://en.wikipedia.org/wiki/Applications_of_artificial_intelligence"),
        _result("https://spam-blog.example.com/ai-tricks", snippet="Artificial intelligence secrets doctors hate."),
        _result("https://www.ibm.com/topics/artificial-intelligence"),
        _result("https://learn.microsoft.com/en-us/ai"),
        _result("https://www.adobe.com/ai/overview"),
        _result("https://cloud.google.com/learn/what-is-artificial-intelligence"),
        _result("https://www.nvidia.com/en-us/glossary/artificial-intelligence"),
        _result("https://www.britannica.com/technology/artificial-intelligence"),
        _result("https://www.csail.mit.edu/ai", snippet="Artificial intelligence research at MIT."),
        _result("https://www.nature.com/subjects/artificial-intelligence"),
    ]
    pages = {
        general[0].url: _page(general[0].url),
        general[4].url: _page(general[4].url),
        general[9].url: _page(general[9].url),
    }
    return FakeCrawler({"artificial intelligence": general}, pages)


def test_evidence_mode_returns_only_trusted_sources_capped_per_domain():
    engine = _build_engine(_sample_crawler())
    response = engine.search(SearchRequest(query="artificial intelligence", top_k=10, mode="evidence"))
    labels = [r.source_label for r in response.results]
    assert response.mode == "evidence"
    assert len(response.results) == 10
    assert all(r.source_label and r.source_type for r in response.results)
    assert not any("spam-blog" in r.url for r in response.results)
    assert labels.count("Wikipedia") == 2
    assert {"IBM", "Microsoft", "Adobe", "Google", "Britannica"} <= set(labels)


def test_evidence_results_use_crawled_passage_or_search_snippet():
    engine = _build_engine(_sample_crawler())
    response = engine.search(SearchRequest(query="artificial intelligence", top_k=10, mode="evidence"))
    by_url = {r.url: r for r in response.results}
    crawled = by_url["https://www.ibm.com/topics/artificial-intelligence"]
    assert "capability of computer systems" in crawled.snippet
    snippet_only = by_url["https://www.adobe.com/ai/overview"]
    assert snippet_only.snippet.startswith("Artificial intelligence overview")


def test_evidence_mode_drops_results_without_query_overlap():
    crawler = FakeCrawler(
        {"artificial intelligence": [_result("https://www.ibm.com/x", title="Cooking", snippet="Pasta recipes for dinner tonight.")]},
        {},
    )
    engine = _build_engine(crawler)
    response = engine.search(SearchRequest(query="artificial intelligence", top_k=10, mode="evidence"))
    assert response.results == []


def test_web_mode_is_unfiltered_and_does_not_crawl():
    crawler = _sample_crawler()
    engine = _build_engine(crawler)
    response = engine.search(SearchRequest(query="artificial intelligence", top_k=10, mode="web"))
    assert response.mode == "web"
    assert any("spam-blog" in r.url for r in response.results)
    assert len(response.results) == 10


def test_evidence_results_are_cached_between_calls():
    crawler = _sample_crawler()
    engine = _build_engine(crawler)
    request = SearchRequest(query="artificial intelligence", top_k=10, mode="evidence")
    first = engine.search(request)
    calls_after_first = crawler.discover_calls
    second = engine.search(request)
    assert crawler.discover_calls == calls_after_first
    assert [r.id for r in second.results] == [r.id for r in first.results]


def _research_engine(search_engine, llm):
    return ResearchEngine(
        search_engine=search_engine,
        claim_extractor=ClaimExtractor(llm_client=llm),
        evidence_engine=EvidenceEngine(),
        citation_engine=CitationEngine(),
        rag_synthesizer=RAGSynthesizer(llm_client=llm),
    )


def test_research_uses_top_three_sources_and_llm():
    llm = FakeLLM()
    engine = _research_engine(_build_engine(_sample_crawler()), llm)
    response = engine.research(ResearchRequest(question="artificial intelligence"))
    assert response.llm_used is True
    assert "[1]" in response.answer
    assert 1 <= len(response.sources) <= 3
    assert len(llm.calls) == 4


def test_research_falls_back_to_extractive_answer_when_llm_fails():
    engine = _research_engine(_build_engine(_sample_crawler()), FakeLLM(fail=True))
    response = engine.research(ResearchRequest(question="artificial intelligence"))
    assert response.llm_used is False
    assert response.answer
    assert response.sources


def test_research_without_llm_configured_is_extractive():
    engine = _research_engine(_build_engine(_sample_crawler()), LLMClient())
    response = engine.research(ResearchRequest(question="artificial intelligence"))
    assert response.llm_used is False
    assert response.sources
