import time
from concurrent.futures import ThreadPoolExecutor
from typing import Dict, List

from backend.ai.claim_extractor import ClaimExtractor
from backend.ai.rag import RAGSynthesizer
from backend.core.citation_engine import CitationEngine
from backend.core.evidence_engine import EvidenceEngine
from backend.core.search_engine import SearchEngine
from backend.models.research_models import ResearchRequest, ResearchResponse
from backend.models.search_models import SearchRequest
from backend.models.source_models import SourceRef
from backend.utils.logging import get_logger

logger = get_logger(__name__)

_EVIDENCE_POOL_SIZE = 10


class ResearchEngine:
    def __init__(
        self,
        search_engine: SearchEngine,
        claim_extractor: ClaimExtractor,
        evidence_engine: EvidenceEngine,
        citation_engine: CitationEngine,
        rag_synthesizer: RAGSynthesizer,
    ):
        self.search_engine = search_engine
        self.claim_extractor = claim_extractor
        self.evidence_engine = evidence_engine
        self.citation_engine = citation_engine
        self.rag_synthesizer = rag_synthesizer

    def research(self, request: ResearchRequest) -> ResearchResponse:
        started = time.perf_counter()

        search_response = self.search_engine.search(
            SearchRequest(query=request.question, top_k=_EVIDENCE_POOL_SIZE, mode="evidence")
        )
        selected = search_response.results[: request.max_sources]

        sources_by_id: Dict[str, SourceRef] = {}
        texts: Dict[str, str] = {}
        for result in selected:
            sources_by_id[result.id] = SourceRef(
                id=result.id, title=result.title, url=result.url, domain=result.source_domain
            )
            doc = self.search_engine.index_manager.get_document(result.id)
            texts[result.id] = doc.text if doc else result.snippet

        claims_by_source = self._extract_claims(texts, request.question)
        evidence = self.evidence_engine.evaluate(claims_by_source, sources_by_id)
        cited_sources = self.citation_engine.attach_citations(evidence)

        source_index_by_id = {source.id: i + 1 for i, source in enumerate(cited_sources)}
        rag_evidence = []
        for claim_evidence in evidence:
            for source in claim_evidence.supporting_sources:
                index = source_index_by_id.get(source.id)
                if index is not None:
                    rag_evidence.append({"claim": claim_evidence.claim, "source_index": index})
                    break

        synthesis = self.rag_synthesizer.synthesize(request.question, rag_evidence)

        took_ms = (time.perf_counter() - started) * 1000
        return ResearchResponse(
            question=request.question,
            answer=synthesis.answer,
            llm_used=synthesis.llm_used,
            claims=evidence,
            sources=cited_sources,
            took_ms=took_ms,
        )

    def _extract_claims(self, texts: Dict[str, str], question: str) -> Dict[str, List[str]]:
        if not texts:
            return {}
        with ThreadPoolExecutor(max_workers=len(texts)) as pool:
            futures = {
                source_id: pool.submit(self.claim_extractor.extract, text, question)
                for source_id, text in texts.items()
            }
            return {source_id: future.result() for source_id, future in futures.items()}
