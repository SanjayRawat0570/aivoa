"""Chat endpoint that drives the LangGraph agent (conversational log path)."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import schemas
from ..agent import run_agent
from ..database import get_db

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.post("", response_model=schemas.ChatResponse)
def chat(payload: schemas.ChatRequest, db: Session = Depends(get_db)):
    history = [m.model_dump() for m in payload.history]
    result = run_agent(db, payload.message, history, hcp_id=payload.hcp_id)
    return schemas.ChatResponse(
        reply=result["reply"],
        tool_calls=result["tool_calls"],
        llm_enabled=result["llm_enabled"],
        form_patch=result.get("form_patch", {}),
        suggested_follow_ups=result.get("suggested_follow_ups", []),
    )
