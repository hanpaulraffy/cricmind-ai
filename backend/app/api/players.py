from difflib import get_close_matches

from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.models import Player

router = APIRouter(tags=["Players"])


@router.get("/players")
async def list_players(
    search: str | None = Query(default=None, description="Filter by player name (case-insensitive)"),
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    """Return players, or suggest similar player names if search finds no match."""
    query = db.query(Player)

    if search and search.strip():
        term = search.strip()
        matches = (
            query.filter(Player.player_name.ilike(f"%{term}%"))
            .order_by(Player.runs.desc(), Player.player_name.asc())
            .offset(offset)
            .limit(limit)
            .all()
        )

        if not matches:
            all_names = [row[0] for row in db.query(Player.player_name).all()]
            suggestions = get_close_matches(term, all_names, n=5, cutoff=0.4)
            return JSONResponse(
                status_code=404,
                content={
                    "detail": f"No player found matching '{term}'.",
                    "suggestions": suggestions,
                    "suggestion": (
                        f"Did you mean: {', '.join(suggestions)}?"
                        if suggestions
                        else "Try a shorter or different player name."
                    ),
                },
            )

        total = query.filter(Player.player_name.ilike(f"%{term}%")).count()
        return {
            "total": total,
            "count": len(matches),
            "players": [
                {
                    "player_id": p.player_id,
                    "player_name": p.player_name,
                    "team": p.team,
                    "role": p.role,
                    "batting_avg": p.batting_avg,
                    "strike_rate": p.strike_rate,
                    "economy_rate": p.economy_rate,
                    "runs": p.runs,
                    "wickets": p.wickets,
                    "matches_played": p.matches_played,
                }
                for p in matches
            ],
        }

    total = query.count()
    players = (
        query.order_by(Player.runs.desc(), Player.player_name.asc())
        .offset(offset)
        .limit(limit)
        .all()
    )

    return {
        "total": total,
        "count": len(players),
        "players": [
            {
                "player_id": p.player_id,
                "player_name": p.player_name,
                "team": p.team,
                "role": p.role,
                "batting_avg": p.batting_avg,
                "strike_rate": p.strike_rate,
                "economy_rate": p.economy_rate,
                "runs": p.runs,
                "wickets": p.wickets,
                "matches_played": p.matches_played,
            }
            for p in players
        ],
    }
