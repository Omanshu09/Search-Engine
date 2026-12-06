from dataclasses import dataclass, field
from typing import List


@dataclass
class ProcessedQuery:
    raw_query: str
    normalized_text: str
    keywords: List[str] = field(default_factory=list)


class QueryProcessor:
    def process(self, raw_query: str) -> ProcessedQuery:
        normalized = raw_query.strip().lower()
        keywords = [w for w in normalized.split() if w]
        return ProcessedQuery(raw_query=raw_query, normalized_text=normalized, keywords=keywords)
