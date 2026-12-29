from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.services.ai_service import AIServiceError, ask_cricmind

router = APIRouter(tags=["AI Assistant"])


class AskRequest(BaseModel):
    """Request payload for natural-language English/Malayalam/Manglish cricket queries."""

    question: str = Field(..., min_length=2, max_length=500, description="Cricket question in English, Malayalam, or Manglish")


@router.post("/ask")
async def ask_question(payload: AskRequest, db: Session = Depends(get_db)):
    """Answer a cricket question using Groq LLM grounded in PostgreSQL data."""
    question = payload.question.strip()
    if not question:
        return JSONResponse(
            status_code=400,
            content={
                "detail": "Question cannot be empty.",
                "suggestion": "Ask a cricket question, e.g. 'What is Virat Kohli's strike rate?' or 'Kohli average entha?'.",
            },
        )

    try:
        return ask_cricmind(question=question, db=db)
    except AIServiceError as exc:
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "detail": exc.detail,
                "suggestion": exc.suggestion,
            },
        )
