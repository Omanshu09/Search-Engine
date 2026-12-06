from typing import List, Literal, Optional

from pydantic import BaseModel, Field


class SearchRequest(BaseModel):
    query: str = Field(..., min_length=1)
    top_k: int = Field(10, ge=1, le=50)
    use_semantic_search: bool = True
    mode: Literal["web", "evidence"] = "evidence"


class SearchResultItem(BaseModel):
    id: str
    title: str
    url: str
    snippet: str
    score: float
    source_domain: Optional[str] = None
    source_label: Optional[str] = None
    source_type: Optional[str] = None


class SearchResponse(BaseModel):
    query: str
    mode: str = "evidence"
    results: List[SearchResultItem] = []
    total_results: int = 0
    took_ms: Optional[float] = None
