"""Idempotent Cricsheet IPL JSON ingestion script for CricMind AI (Module 2)."""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path
from typing import Any

# Ensure /backend is on sys.path so we can reuse app.db.*
ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT_DIR / "backend"
CRICSHEET_DIR = ROOT_DIR / "data" / "cricsheet"

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from dotenv import load_dotenv

load_dotenv(BACKEND_DIR / ".env")

from app.db.database import Base, SessionLocal, engine
from app.db.models import Match, Player

BOWLER_WICKET_KINDS = {
    "bowled",
    "caught",
    "caught and bowled",
    "lbw",
    "stumped",
    "hit wicket",
}


def parse_match_date(dates_list: list[str] | None) -> date | None:
    """Parse the first ISO date string from Cricsheet info.dates."""
    if not dates_list:
        return None
    try:
        return date.fromisoformat(dates_list[0])
    except (ValueError, TypeError):
        return None


def format_win_margin(outcome: dict[str, Any]) -> str | None:
    """Format Cricsheet outcome.by into a readable win_margin string."""
    by = outcome.get("by")
    if isinstance(by, dict):
        if "runs" in by:
            return f"{by['runs']} runs"
        if "wickets" in by:
            return f"{by['wickets']} wickets"
    result = outcome.get("result")
    if isinstance(result, str) and result:
        return result
    if "eliminator" in outcome:
        return "Super Over"
    return None


def infer_player_role(runs: int, wickets: int, balls_faced: int, balls_bowled: int) -> str:
    """Infer primary cricket role from aggregated IPL batting/bowling volume."""
    if wickets >= 10 and runs >= 300:
        return "All-Rounder"
    if wickets >= 5 and runs >= 150 and balls_bowled >= 120 and balls_faced >= 120:
        return "All-Rounder"
    if wickets > 0 and balls_bowled > balls_faced:
        return "Bowler"
    return "Batsman"


def ingest_cricsheet() -> None:
    """Ingest Cricsheet IPL JSON files from /data/cricsheet into PostgreSQL."""
    if not CRICSHEET_DIR.exists():
        CRICSHEET_DIR.mkdir(parents=True, exist_ok=True)

    json_files = sorted(CRICSHEET_DIR.rglob("*.json"))
    if not json_files:
        print(
            f"[INFO] No Cricsheet JSON files found in '{CRICSHEET_DIR}'.\n"
            "Please download the IPL JSON zip from https://cricsheet.org/downloads/ "
            f"and extract the .json files into '{CRICSHEET_DIR}' (or a subfolder like '{CRICSHEET_DIR / 'ipl_json'}')."
        )
        return

    # Ensure tables exist before ingesting
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        existing_match_ids = {
            row[0] for row in db.query(Match.match_id).all()
        }

        parsed_matches: list[tuple[str, date | None, dict[str, Any]]] = []
        for path in json_files:
            try:
                with path.open("r", encoding="utf-8") as f:
                    data = json.load(f)
                match_id = path.stem
                match_dt = parse_match_date(data.get("info", {}).get("dates"))
                parsed_matches.append((match_id, match_dt, data))
            except Exception as exc:
                print(f"[WARN] Skipping unreadable file '{path.name}': {exc}")

        # Sort chronologically so latest team assignment is accurate
        parsed_matches.sort(key=lambda item: (item[1] or date.min, item[0]))

        new_matches: list[Match] = []
        skipped_matches = 0

        player_stats: dict[str, dict[str, Any]] = defaultdict(
            lambda: {
                "team": None,
                "runs": 0,
                "balls_faced": 0,
                "dismissals": 0,
                "wickets": 0,
                "runs_conceded": 0,
                "balls_bowled": 0,
                "matches_played": set(),
            }
        )

        for match_id, match_dt, data in parsed_matches:
            info = data.get("info", {})
            teams = info.get("teams") or list(info.get("players", {}).keys())
            team1 = teams[0] if len(teams) > 0 else "Unknown"
            team2 = teams[1] if len(teams) > 1 else "Unknown"

            season_raw = info.get("season")
            season = str(season_raw) if season_raw is not None else (
                str(match_dt.year) if match_dt else "Unknown"
            )

            toss = info.get("toss", {})
            outcome = info.get("outcome", {})
            winner = outcome.get("winner") or outcome.get("eliminator")

            if match_id in existing_match_ids:
                skipped_matches += 1
            else:
                new_matches.append(
                    Match(
                        match_id=match_id,
                        season=season,
                        date=match_dt,
                        venue=info.get("venue"),
                        team1=team1,
                        team2=team2,
                        toss_winner=toss.get("winner"),
                        toss_decision=toss.get("decision"),
                        winner=winner,
                        win_margin=format_win_margin(outcome),
                    )
                )

            # Track match participation & latest team
            players_by_team = info.get("players", {})
            for team_name, roster in players_by_team.items():
                for player_name in roster:
                    stats = player_stats[player_name]
                    stats["team"] = team_name
                    stats["matches_played"].add(match_id)

            # Aggregate ball-by-ball batting and bowling stats
            for inning in data.get("innings", []):
                for over in inning.get("overs", []):
                    for delivery in over.get("deliveries", []):
                        batter = delivery.get("batter")
                        bowler = delivery.get("bowler")
                        runs_info = delivery.get("runs", {})
                        extras = delivery.get("extras", {})

                        batter_runs = int(runs_info.get("batter", 0))
                        total_runs = int(runs_info.get("total", 0))

                        if batter:
                            b_stats = player_stats[batter]
                            b_stats["runs"] += batter_runs
                            if "wides" not in extras:
                                b_stats["balls_faced"] += 1
                            b_stats["matches_played"].add(match_id)

                        if bowler:
                            bw_stats = player_stats[bowler]
                            non_bowler_extras = (
                                int(extras.get("byes", 0))
                                + int(extras.get("legbyes", 0))
                                + int(extras.get("penalty", 0))
                            )
                            bw_stats["runs_conceded"] += max(0, total_runs - non_bowler_extras)
                            if "wides" not in extras and "noballs" not in extras:
                                bw_stats["balls_bowled"] += 1
                            bw_stats["matches_played"].add(match_id)

                        for wicket in delivery.get("wickets", []):
                            kind = str(wicket.get("kind", "")).lower()
                            player_out = wicket.get("player_out")
                            if player_out and kind != "retired hurt":
                                player_stats[player_out]["dismissals"] += 1
                            if bowler and kind in BOWLER_WICKET_KINDS:
                                player_stats[bowler]["wickets"] += 1

        if new_matches:
            db.bulk_save_objects(new_matches)

        # Upsert players cleanly
        existing_players = {
            p.player_name: p for p in db.query(Player).all()
        }
        players_inserted = 0
        players_updated = 0

        for player_name, stats in player_stats.items():
            runs = stats["runs"]
            balls_faced = stats["balls_faced"]
            dismissals = stats["dismissals"]
            wickets = stats["wickets"]
            runs_conceded = stats["runs_conceded"]
            balls_bowled = stats["balls_bowled"]
            matches_played = len(stats["matches_played"])

            batting_avg = round(runs / dismissals, 2) if dismissals > 0 else float(runs)
            strike_rate = round((runs / balls_faced) * 100, 2) if balls_faced > 0 else 0.0
            economy_rate = (
                round(runs_conceded / (balls_bowled / 6), 2) if balls_bowled > 0 else 0.0
            )
            role = infer_player_role(runs, wickets, balls_faced, balls_bowled)

            if player_name in existing_players:
                p = existing_players[player_name]
                p.team = stats["team"] or p.team
                p.role = role
                p.batting_avg = batting_avg
                p.strike_rate = strike_rate
                p.economy_rate = economy_rate
                p.runs = runs
                p.wickets = wickets
                p.matches_played = matches_played
                players_updated += 1
            else:
                db.add(
                    Player(
                        player_name=player_name,
                        team=stats["team"],
                        role=role,
                        batting_avg=batting_avg,
                        strike_rate=strike_rate,
                        economy_rate=economy_rate,
                        runs=runs,
                        wickets=wickets,
                        matches_played=matches_played,
                    )
                )
                players_inserted += 1

        db.commit()

        print("=== Cricsheet IPL Ingestion Summary ===")
        print(f"Files scanned    : {len(json_files)}")
        print(f"Matches inserted : {len(new_matches)}")
        print(f"Matches skipped  : {skipped_matches}")
        print(f"Players inserted : {players_inserted}")
        print(f"Players updated  : {players_updated}")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    ingest_cricsheet()
