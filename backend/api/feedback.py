from fastapi import APIRouter

from pydantic import BaseModel

router = APIRouter()


class FeedbackPayload(BaseModel):
    query: str
    result_id: str
    helpful: bool
    comment: str | None = None


@router.post("/")
def submit_feedback(payload: FeedbackPayload):
    return {"status": "received"}
