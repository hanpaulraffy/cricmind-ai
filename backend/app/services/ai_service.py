from __future__ import annotations

import json
from difflib import get_close_matches
from typing import Any

import groq
from groq import Groq
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.models import Match, Player

TEAM_ALIASES: dict[str, str] = {
    "csk": "Chennai Super Kings",
    "mi": "Mumbai Indians",
    "rcb": "Royal Challengers",
    "rr": "Rajasthan Royals",
    "kkr": "Kolkata Knight Riders",
    "srh": "Sunrisers Hyderabad",
    "dc": "Delhi",
    "dd": "Delhi",
    "pbks": "Punjab",
    "kxip": "Punjab",
    "gt": "Gujarat Titans",
    "lsg": "Lucknow Super Giants",
}

ALLOWED_LANGUAGES = {"en", "ml", "manglish"}
ALLOWED_INTENTS = {"player_stats", "match_info", "top_players", "general_cricket"}


class AIServiceError(Exception):
    """Structured error raised by the Groq AI service."""

    def __init__(self, status_code: int, detail: str, suggestion: str) -> None:
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail
        self.suggestion = suggestion


def _get_groq_client() -> tuple[Groq, str]:
    """Validate GROQ_API_KEY and return an initialized Groq client and model name."""
    settings = get_settings()
    api_key = (settings.GROQ_API_KEY or "").strip()

    if not api_key or api_key == "your_groq_api_key_here":
        raise AIServiceError(
            status_code=503,
            detail="GROQ_API_KEY is not configured.",
            suggestion="Set a valid GROQ_API_KEY in backend/.env and restart the FastAPI server.",
        )

    client = Groq(api_key=api_key, timeout=25.0, max_retries=1)
    return client, settings.GROQ_MODEL


def _call_groq_chat(
    client: Groq,
    model: str,
    messages: list[dict[str, str]],
    *,
    json_mode: bool = False,
    temperature: float = 0.2,
) -> str:
    """Execute a Groq chat completion with consistent error handling."""
    kwargs: dict[str, Any] = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
    }
    if json_mode:
        kwargs["response_format"] = {"type": "json_object"}

    try:
        completion = client.chat.completions.create(**kwargs)
        content = completion.choices[0].message.content
        return (content or "").strip()
    except groq.AuthenticationError as exc:
        raise AIServiceError(
            status_code=401,
            detail="Groq authentication failed. Your GROQ_API_KEY may be invalid or expired.",
            suggestion="Verify GROQ_API_KEY in backend/.env and restart the server.",
        ) from exc
    except groq.RateLimitError as exc:
        raise AIServiceError(
            status_code=429,
            detail="Groq API rate limit exceeded.",
            suggestion="Wait a few seconds and retry, or switch GROQ_MODEL to llama-3.1-8b-instant in backend/.env.",
        ) from exc
    except groq.APITimeoutError as exc:
        raise AIServiceError(
            status_code=504,
            detail="Groq API request timed out.",
            suggestion="Please try your question again in a moment.",
        ) from exc
    except groq.APIConnectionError as exc:
        raise AIServiceError(
            status_code=503,
            detail="Could not connect to the Groq API.",
            suggestion="Check your internet connection and try again.",
        ) from exc
    except groq.APIError as exc:
        raise AIServiceError(
            status_code=502,
            detail=f"Groq API returned an error: {exc}",
            suggestion="Verify GROQ_MODEL in backend/.env (e.g., llama-3.3-70b-versatile) and try again.",
        ) from exc


def _extract_intent_and_entities(
    client: Groq, model: str, question: str
) -> dict[str, Any]:
    """Step 1: Extract language, cricket intent, and query entities as JSON."""
    system_prompt = (
        "You are an NLU parser for CricMind AI, an IPL cricket analytics assistant.\n"
        "Analyze the user's question and return ONLY a valid JSON object with these keys:\n"
        '- "language": one of "en" (English), "ml" (Malayalam script), or "manglish" '
        "(Malayalam written in Latin/English letters, e.g. 'entha', 'ethra', 'aanu', 'parayoo').\n"
        '- "intent": one of "player_stats", "match_info", "top_players", or "general_cricket".\n'
        '- "player_name": extracted player name string or null.\n'
        '- "team": extracted IPL team name or abbreviation string or null.\n'
        '- "season": extracted 4-digit year string (e.g. "2024") or null.\n'
        '- "metric": one of "batting_avg", "strike_rate", "economy_rate", "runs", "wickets", "matches_played", or null.\n'
    )

    raw = _call_groq_chat(
        client,
        model,
        [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": question},
        ],
        json_mode=True,
        temperature=0.0,
    )

    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        parsed = {}

    language = str(parsed.get("language", "en")).lower()
    if language not in ALLOWED_LANGUAGES:
        language = "en"

    intent = str(parsed.get("intent", "general_cricket")).lower()
    if intent not in ALLOWED_INTENTS:
        intent = "general_cricket"

    return {
        "language": language,
        "intent": intent,
        "player_name": parsed.get("player_name"),
        "team": parsed.get("team"),
        "season": str(parsed["season"]) if parsed.get("season") else None,
        "metric": parsed.get("metric"),
    }


def _serialize_player(p: Player) -> dict[str, Any]:
    return {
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


def _serialize_match(m: Match) -> dict[str, Any]:
    return {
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


def _lookup_player_with_suggestions(
    db: Session, raw_name: str
) -> tuple[list[dict[str, Any]], list[str]]:
    """Find matching players (supporting Cricsheet initials like 'V Kohli') or return suggestions."""
    term = raw_name.strip()
    matches = (
        db.query(Player)
        .filter(Player.player_name.ilike(f"%{term}%"))
        .order_by(Player.runs.desc())
        .limit(5)
        .all()
    )

    # Handle full-name queries like "Virat Kohli" against Cricsheet "V Kohli"
    if not matches and " " in term:
        parts = [part for part in term.split() if part]
        first_initial = parts[0][0].lower()
        last_name = parts[-1]
        candidates = (
            db.query(Player)
            .filter(Player.player_name.ilike(f"%{last_name}%"))
            .order_by(Player.runs.desc())
            .limit(10)
            .all()
        )
        initial_matched = [
            c for c in candidates if c.player_name.lower().startswith(first_initial)
        ]
        matches = initial_matched or candidates[:5]

    if matches:
        return [_serialize_player(p) for p in matches], []

    all_names = [row[0] for row in db.query(Player.player_name).all()]
    suggestions = get_close_matches(term, all_names, n=5, cutoff=0.4)
    return [], suggestions


def _lookup_database(
    db: Session, entities: dict[str, Any]
) -> tuple[dict[str, Any], list[str]]:
    """Step 2: Query PostgreSQL via SQLAlchemy based on extracted intent and entities."""
    intent = entities["intent"]
    player_name = entities.get("player_name")
    team = entities.get("team")
    season = entities.get("season")
    metric = entities.get("metric")

    if team:
        team = TEAM_ALIASES.get(team.strip().lower(), team.strip())

    if intent == "player_stats" and player_name:
        players, suggestions = _lookup_player_with_suggestions(db, player_name)
        return {"players": players}, suggestions

    if intent == "match_info":
        query = db.query(Match)
        if season:
            query = query.filter(Match.season == season)
        if team:
            team_like = f"%{team}%"
            query = query.filter(
                or_(Match.team1.ilike(team_like), Match.team2.ilike(team_like))
            )
        rows = (
            query.order_by(Match.date.desc().nullslast(), Match.match_id.desc())
            .limit(10)
            .all()
        )
        return {"matches": [_serialize_match(m) for m in rows]}, []

    if intent == "top_players":
        query = db.query(Player)
        if team:
            query = query.filter(Player.team.ilike(f"%{team}%"))

        order_map = {
            "wickets": Player.wickets.desc(),
            "batting_avg": Player.batting_avg.desc(),
            "strike_rate": Player.strike_rate.desc(),
            "economy_rate": Player.economy_rate.asc(),
            "matches_played": Player.matches_played.desc(),
            "runs": Player.runs.desc(),
        }
        order_col = order_map.get(metric or "runs", Player.runs.desc())
        rows = query.order_by(order_col, Player.player_name.asc()).limit(5).all()
        return {"players": [_serialize_player(p) for p in rows]}, []

    return {}, []


def _generate_bilingual_answer(
    client: Groq,
    model: str,
    question: str,
    language: str,
    intent: str,
    data: dict[str, Any],
    suggestions: list[str],
) -> str:
    """Step 3: Generate a grounded answer in the user's language using verified DB rows."""
    lang_instruction = {
        "en": "Respond in clear, concise, friendly English.",
        "ml": "Respond in natural Malayalam script (മലയാളം).",
        "manglish": (
            "Respond in natural Manglish (Malayalam written in English/Latin letters, "
            "matching the conversational style of the user's question)."
        ),
    }[language]

    system_prompt = (
        "You are CricMind AI, a helpful IPL cricket analytics assistant.\n"
        f"{lang_instruction}\n"
        "CRITICAL GROUNDING RULES:\n"
        "1. Use ONLY the verified database records provided below for any statistics, scores, or match facts.\n"
        "2. NEVER invent or guess numbers that are not in the verified records.\n"
        "3. If 'suggestions' is non-empty and 'players' is empty, politely inform the user that the exact player "
        "was not found and mention the suggested player names.\n"
        "4. Keep the answer concise (2-4 sentences)."
    )

    context_payload = json.dumps(
        {
            "intent": intent,
            "verified_database_data": data,
            "suggestions": suggestions,
        },
        ensure_ascii=False,
    )

    return _call_groq_chat(
        client,
        model,
        [
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": f"User question: {question}\n\nContext:\n{context_payload}",
            },
        ],
        json_mode=False,
        temperature=0.2,
    )


def ask_cricmind(question: str, db: Session) -> dict[str, Any]:
    """Run the 3-step grounded bilingual Groq pipeline for a user cricket question."""
    client, model = _get_groq_client()

    entities = _extract_intent_and_entities(client, model, question)
    data, suggestions = _lookup_database(db, entities)
    answer = _generate_bilingual_answer(
        client=client,
        model=model,
        question=question,
        language=entities["language"],
        intent=entities["intent"],
        data=data,
        suggestions=suggestions,
    )

    return {
        "question": question,
        "language": entities["language"],
        "intent": entities["intent"],
        "answer": answer,
        "data": data,
        "suggestions": suggestions,
        "model": model,
    }
