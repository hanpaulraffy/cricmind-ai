-- CricMind AI Seed Data (Module 2)
-- 5 sample user accounts (one for each role) + fallback sample players, matches, and auction rows

INSERT INTO users (full_name, email, password_hash, role) VALUES
    ('Arjun Menon', 'admin@cricmind.ai', '$2b$12$placeholderAdminHashDoNotUseInProd000000000000000000', 'admin'),
    ('Rahul Dravid', 'coach@cricmind.ai', '$2b$12$placeholderCoachHashDoNotUseInProd000000000000000000', 'coach'),
    ('Meera Nair', 'analyst@cricmind.ai', '$2b$12$placeholderAnalystHashDoNotUseInProd000000000000000', 'analyst'),
    ('Sanju Samson', 'player@cricmind.ai', '$2b$12$placeholderPlayerHashDoNotUseInProd00000000000000000', 'player'),
    ('Kiran Varma', 'fan@cricmind.ai', '$2b$12$placeholderFanHashDoNotUseInProd00000000000000000000', 'fan')
ON CONFLICT (email) DO NOTHING;

INSERT INTO players (player_name, team, role, batting_avg, strike_rate, economy_rate, runs, wickets, matches_played) VALUES
    ('Virat Kohli', 'Royal Challengers Bengaluru', 'Batsman', 38.66, 131.97, 8.80, 8004, 4, 252),
    ('Jasprit Bumrah', 'Mumbai Indians', 'Bowler', 12.10, 88.50, 7.30, 68, 165, 133),
    ('Sanju Samson', 'Rajasthan Royals', 'Wicketkeeper', 30.69, 138.96, 0.00, 4419, 0, 168),
    ('Ravindra Jadeja', 'Chennai Super Kings', 'All-Rounder', 27.39, 129.73, 7.62, 2959, 160, 240),
    ('Rashid Khan', 'Gujarat Titans', 'Bowler', 15.20, 137.45, 6.82, 545, 149, 121)
ON CONFLICT (player_name) DO NOTHING;

INSERT INTO matches (match_id, season, date, venue, team1, team2, toss_winner, toss_decision, winner, win_margin) VALUES
    ('seed-ipl-2024-01', '2024', '2024-03-22', 'MA Chidambaram Stadium, Chepauk, Chennai', 'Chennai Super Kings', 'Royal Challengers Bengaluru', 'Royal Challengers Bengaluru', 'bat', 'Chennai Super Kings', '6 wickets'),
    ('seed-ipl-2024-02', '2024', '2024-03-24', 'Sawai Mansingh Stadium, Jaipur', 'Rajasthan Royals', 'Lucknow Super Giants', 'Rajasthan Royals', 'bat', 'Rajasthan Royals', '20 runs')
ON CONFLICT (match_id) DO NOTHING;

INSERT INTO auction (player_id, season, base_price, sold_price, team, status)
SELECT p.player_id, '2025', 20000000.00, 210000000.00, p.team, 'sold'
FROM players p
WHERE p.player_name IN ('Virat Kohli', 'Jasprit Bumrah', 'Sanju Samson')
  AND NOT EXISTS (
      SELECT 1 FROM auction a WHERE a.player_id = p.player_id AND a.season = '2025'
  );
