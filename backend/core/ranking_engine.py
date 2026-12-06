from typing import List, Sequence


class RankingEngine:
    def __init__(self, semantic_weight: float = 0.4):
        self.semantic_weight = semantic_weight

    def rank(self, candidates: Sequence[dict]) -> List[dict]:
        scored = []
        for candidate in candidates:
            bm25 = candidate.get("bm25_score", 0.0)
            semantic = candidate.get("semantic_score", 0.0)
            final = (1 - self.semantic_weight) * bm25 + self.semantic_weight * semantic
            scored.append({**candidate, "final_score": final})
        return sorted(scored, key=lambda c: c["final_score"], reverse=True)
