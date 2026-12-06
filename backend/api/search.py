from fastapi import APIRouter, Depends

from backend.dependencies import get_search_engine
from backend.core.search_engine import SearchEngine
from backend.models.search_models import SearchRequest, SearchResponse

router = APIRouter()


@router.post("/", response_model=SearchResponse)
def search(request: SearchRequest, engine: SearchEngine = Depends(get_search_engine)):
    return engine.search(request)
