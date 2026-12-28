-- CricMind AI PostgreSQL 16 Schema (Module 2)
-- 6 Core Tables: users, players, matches, auction, messages, reports

CREATE TABLE IF NOT EXISTS users (
    user_id SERIAL PRIMARY KEY,
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(20) NOT NULL DEFAULT 'fan'
        CHECK (role IN ('admin', 'coach', 'analyst', 'player', 'fan')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS players (
    player_id SERIAL PRIMARY KEY,
    player_name VARCHAR(150) NOT NULL UNIQUE,
    team VARCHAR(100),
    role VARCHAR(50),
    batting_avg DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    strike_rate DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    economy_rate DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    runs INTEGER NOT NULL DEFAULT 0,
    wickets INTEGER NOT NULL DEFAULT 0,
    matches_played INTEGER NOT NULL DEFAULT 0
);

CREATE INDEX IF NOT EXISTS ix_players_player_name ON players (player_name);

CREATE TABLE IF NOT EXISTS matches (
    match_id VARCHAR(64) PRIMARY KEY,
    season VARCHAR(20) NOT NULL,
    date DATE,
    venue VARCHAR(200),
    team1 VARCHAR(100) NOT NULL,
    team2 VARCHAR(100) NOT NULL,
    toss_winner VARCHAR(100),
    toss_decision VARCHAR(20),
    winner VARCHAR(100),
    win_margin VARCHAR(50)
);

CREATE INDEX IF NOT EXISTS ix_matches_season ON matches (season);
CREATE INDEX IF NOT EXISTS ix_matches_venue ON matches (venue);

CREATE TABLE IF NOT EXISTS auction (
    auction_id SERIAL PRIMARY KEY,
    player_id INTEGER NOT NULL REFERENCES players(player_id) ON DELETE CASCADE,
    season VARCHAR(20) NOT NULL,
    base_price NUMERIC(12, 2) NOT NULL DEFAULT 0.00,
    sold_price NUMERIC(12, 2),
    team VARCHAR(100),
    status VARCHAR(30) NOT NULL DEFAULT 'unsold'
);

CREATE TABLE IF NOT EXISTS messages (
    message_id SERIAL PRIMARY KEY,
    channel_id VARCHAR(100) NOT NULL,
    sender_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    content TEXT NOT NULL,
    is_ai_response BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_messages_channel_id ON messages (channel_id);

CREATE TABLE IF NOT EXISTS reports (
    report_id SERIAL PRIMARY KEY,
    created_by INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    title VARCHAR(200) NOT NULL,
    report_type VARCHAR(50) NOT NULL,
    file_path VARCHAR(500) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
