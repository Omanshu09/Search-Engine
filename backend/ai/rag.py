from typing import List, NamedTuple

from backend.ai.llm import LLMClient
from backend.utils.logging import get_logger

logger = get_logger(__name__)


class SynthesisResult(NamedTuple):
    answer: str
    llm_used: bool


class RAGSynthesizer:
    def __init__(self, llm_client: LLMClient):
        self.llm_client = llm_client

    def synthesize(self, question: str, evidence: List[dict]) -> SynthesisResult:
        if not evidence:
            return SynthesisResult("No evidence was found to answer this question.", False)
        if not self.llm_client.is_configured:
            return SynthesisResult(self._extractive_fallback(evidence), False)

        numbered_evidence = "\n".join(f"[{item['source_index']}] {item['claim']}" for item in evidence)
        prompt = (
            "You are a careful research assistant. Answer the question using only the numbered "
            "evidence below, which comes from trusted sources.\n"
            "Write a clear answer of about 100 to 160 words in plain prose with no headings, "
            "bullet points or markdown. Put the source number in square brackets, like [1], "
            "right after each statement it supports. Never cite a number that is not in the "
            "evidence. If sources disagree, say so. If the evidence does not cover the question, "
            "say what is missing instead of guessing.\n\n"
            f"Question: {question}\n\nEvidence:\n{numbered_evidence}\n\nAnswer:"
        )
        try:
            answer = self.llm_client.complete(prompt, max_tokens=600).strip()
        except Exception as exc:
            logger.warning(
                "LLM synthesis failed (%s: %s); falling back to extractive answer. "
                "Check LLM_PROVIDER/LLM_API_KEY/LLM_MODEL and provider status.",
                type(exc).__name__, exc,
            )
            return SynthesisResult(self._extractive_fallback(evidence), False)
        if not answer:
            return SynthesisResult(self._extractive_fallback(evidence), False)
        return SynthesisResult(answer, True)

    def _extractive_fallback(self, evidence: List[dict]) -> str:
        lines = [f"{item['claim']} [{item['source_index']}]" for item in evidence[:5]]
        return " ".join(lines)
