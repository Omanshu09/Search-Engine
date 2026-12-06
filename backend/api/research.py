from fastapi import APIRouter, Depends

from backend.dependencies import get_research_engine
from backend.core.research_engine import ResearchEngine
from backend.models.research_models import ResearchRequest, ResearchResponse

router = APIRouter()


@router.post("/", response_model=ResearchResponse)
def research(request: ResearchRequest, engine: ResearchEngine = Depends(get_research_engine)):
    return engine.research(request)
