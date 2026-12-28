from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.models import Match

router = APIRouter(tags=["Matches"])


@router.get("/matches")
async def list_matches(
    season: str | None = Query(default=None, description="Filter by IPL season (e.g., 2024)"),
    team: str | None = Query(default=None, description="Filter by team1 or team2 (case-insensitive)"),
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    """Return IPL matches with optional season and team filters."""
    query = db.query(Match)

    if season and season.strip():
        query = query.filter(Match.season == season.strip())

    if team and team.strip():
        team_term = f"%{team.strip()}%"
        query = query.filter(
            or_(Match.team1.ilike(team_term), Match.team2.ilike(team_term))
        )

    total = query.count()
    matches = (
        query.order_by(Match.date.desc().nullslast(), Match.match_id.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )

    if total == 0 and (season or team):
        available_seasons = [
            row[0]
            for row in db.query(Match.season).distinct().order_by(Match.season.desc()).limit(10).all()
        ]
        return JSONResponse(
            status_code=404,
            content={
                "detail": "No matches found for the given filters.",
                "suggestion": (
                    f"Try one of the available seasons: {', '.join(available_seasons)}"
                    if available_seasons
                    else "Ingest Cricsheet data first using database/ingest_cricsheet.py."
                ),
            },
        )

    return {
        "total": total,
        "count": len(matches),
        "matches": [
            {
                "match_id": m.match_id,
                "season": m.season,
                "date": m.date.isoformat() if m.date else None,
                "venue": m.venue,
                "team1": m.team1,
                "team2": m.team2,
                "toss_winner": m.toss_winner,
                "toss_decision": m.toss_decision,
                "winner": m.winner,
                "win_margin": m.win_margin,
            }
            for m in matches
        ],
    }
