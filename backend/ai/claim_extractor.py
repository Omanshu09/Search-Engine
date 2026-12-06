import re
from typing import List, Optional

from backend.ai.llm import LLMClient
from backend.core.passages import relevant_sentences, relevant_text
from backend.utils.logging import get_logger
from backend.utils.text import split_sentences

logger = get_logger(__name__)

_NUMBER_OR_DATE_RE = re.compile(r"\d")


class ClaimExtractor:
    def __init__(self, llm_client: LLMClient | None = None, max_claims: int = 6):
        self.llm_client = llm_client
        self.max_claims = max_claims

    def extract(self, source_text: str, query: Optional[str] = None) -> List[str]:
        if self.llm_client and self.llm_client.is_configured:
            return self._extract_with_llm(source_text, query)
        return self._extract_heuristic(source_text, query)

    def _extract_with_llm(self, source_text: str, query: Optional[str]) -> List[str]:
        passage = relevant_text(source_text, query, max_chars=3500) if query else source_text[:4000]
        focus = f"Focus on claims that help answer this question: {query}\n" if query else ""
        prompt = (
            "List the distinct, checkable factual claims made in the passage below. "
            "Return one claim per line, plain text, no numbering, no commentary. "
            f"Return at most {self.max_claims} claims.\n{focus}\nPassage:\n{passage}"
        )
        try:
            raw = self.llm_client.complete(prompt, max_tokens=500)
        except Exception as exc:
            logger.warning(
                "LLM claim extraction failed (%s: %s); falling back to heuristic extraction.",
                type(exc).__name__, exc,
            )
            return self._extract_heuristic(source_text, query)
        claims = [line.strip("-* \t") for line in raw.splitlines() if line.strip()]
        return claims[: self.max_claims] or self._extract_heuristic(source_text, query)

    def _extract_heuristic(self, source_text: str, query: Optional[str]) -> List[str]:
        if query:
            picked = relevant_sentences(source_text, query, self.max_claims)
            if picked:
                return picked
        sentences = split_sentences(source_text)
        candidates = [
            s for s in sentences
            if _NUMBER_OR_DATE_RE.search(s) and 6 <= len(s.split()) <= 40
        ]
        if not candidates:
            candidates = [s for s in sentences if 6 <= len(s.split()) <= 40]
        return candidates[: self.max_claims]
