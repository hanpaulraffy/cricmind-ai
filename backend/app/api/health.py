from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.db.database import get_db

router = APIRouter(tags=["Health"])


@router.get("/health")
async def health_check(db: Session = Depends(get_db)) -> dict[str, str | int]:
    """Return service and PostgreSQL database health status for CricMind AI."""
    db_status = "connected"
    db_detail = "PostgreSQL connection verified."

    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        db_status = "error"
        db_detail = (
            f"Database connection failed ({exc.__class__.__name__}). "
            "Verify PostgreSQL 16 is running and DATABASE_URL in backend/.env is correct."
        )

    return {
        "status": "ok" if db_status == "connected" else "degraded",
        "project": "CricMind AI",
        "module": 2,
        "database": db_status,
        "database_detail": db_detail,
    }
