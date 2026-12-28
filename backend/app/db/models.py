from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class User(Base):
    """Platform user account (admin, coach, analyst, player, or fan)."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(
            "role IN ('admin', 'coach', 'analyst', 'player', 'fan')",
            name="ck_users_role",
        ),
    )

    user_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False, default="fan")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    messages: Mapped[list["Message"]] = relationship("Message", back_populates="sender")
    reports: Mapped[list["Report"]] = relationship("Report", back_populates="creator")


class Player(Base):
    """Aggregated IPL player profile and career statistics."""

    __tablename__ = "players"
    __table_args__ = (
        Index("ix_players_player_name", "player_name"),
    )

    player_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    player_name: Mapped[str] = mapped_column(String(150), unique=True, nullable=False)
    team: Mapped[str | None] = mapped_column(String(100), nullable=True)
    role: Mapped[str | None] = mapped_column(String(50), nullable=True)
    batting_avg: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    strike_rate: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    economy_rate: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    runs: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    wickets: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    matches_played: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    auctions: Mapped[list["Auction"]] = relationship("Auction", back_populates="player")


class Match(Base):
    """IPL match metadata and outcome."""

    __tablename__ = "matches"
    __table_args__ = (
        Index("ix_matches_season", "season"),
        Index("ix_matches_venue", "venue"),
    )

    match_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    season: Mapped[str] = mapped_column(String(20), nullable=False)
    date: Mapped[date | None] = mapped_column(Date, nullable=True)
    venue: Mapped[str | None] = mapped_column(String(200), nullable=True)
    team1: Mapped[str] = mapped_column(String(100), nullable=False)
    team2: Mapped[str] = mapped_column(String(100), nullable=False)
    toss_winner: Mapped[str | None] = mapped_column(String(100), nullable=True)
    toss_decision: Mapped[str | None] = mapped_column(String(20), nullable=True)
    winner: Mapped[str | None] = mapped_column(String(100), nullable=True)
    win_margin: Mapped[str | None] = mapped_column(String(50), nullable=True)


class Auction(Base):
    """IPL auction record linked to a player."""

    __tablename__ = "auction"

    auction_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    player_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("players.player_id", ondelete="CASCADE"), nullable=False
    )
    season: Mapped[str] = mapped_column(String(20), nullable=False)
    base_price: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False, default=0)
    sold_price: Mapped[float | None] = mapped_column(Numeric(12, 2), nullable=True)
    team: Mapped[str | None] = mapped_column(String(100), nullable=True)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="unsold")

    player: Mapped["Player"] = relationship("Player", back_populates="auctions")


class Message(Base):
    """Channel chat message (user or @CricMind AI response)."""

    __tablename__ = "messages"

    message_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    channel_id: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    sender_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False
    )
    content: Mapped[str] = mapped_column(Text, nullable=False)
    is_ai_response: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    sender: Mapped["User"] = relationship("User", back_populates="messages")


class Report(Base):
    """Generated scouting or match analytics PDF report."""

    __tablename__ = "reports"

    report_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    created_by: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    report_type: Mapped[str] = mapped_column(String(50), nullable=False)
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    creator: Mapped["User"] = relationship("User", back_populates="reports")
