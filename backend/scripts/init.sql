-- Initialize database schema for Cricket.ai

-- Create extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Create tables
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    name VARCHAR(100) NOT NULL,
    role VARCHAR(20) NOT NULL CHECK (role IN ('player', 'manager', 'admin')),
    team VARCHAR(100),
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_login TIMESTAMP
);

CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_role ON users(role);

CREATE TABLE teams (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(100) UNIQUE NOT NULL,
    short_code VARCHAR(10),
    country VARCHAR(50),
    established_year INTEGER,
    home_ground VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_teams_name ON teams(name);

CREATE TABLE players (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(100) NOT NULL,
    team VARCHAR(100) NOT NULL,
    role VARCHAR(50),
    batting_style VARCHAR(50),
    bowling_style VARCHAR(50),
    date_of_birth DATE,
    nationality VARCHAR(50),
    is_active BOOLEAN DEFAULT TRUE,
    
    -- Career stats
    matches INTEGER DEFAULT 0,
    innings INTEGER DEFAULT 0,
    runs INTEGER DEFAULT 0,
    batting_avg DECIMAL(5,2) DEFAULT 0.0,
    strike_rate DECIMAL(5,2) DEFAULT 0.0,
    centuries INTEGER DEFAULT 0,
    half_centuries INTEGER DEFAULT 0,
    
    -- Bowling stats
    wickets INTEGER DEFAULT 0,
    bowling_avg DECIMAL(5,2) DEFAULT 0.0,
    economy DECIMAL(5,2) DEFAULT 0.0,
    best_bowling VARCHAR(20),
    
    -- Recent form (JSON)
    recent_form JSONB,
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_players_name ON players(name);
CREATE INDEX idx_players_team ON players(team);
CREATE INDEX idx_players_role ON players(role);

CREATE TABLE matches (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    match_id VARCHAR(50) UNIQUE NOT NULL,
    season VARCHAR(20),
    match_date TIMESTAMP,
    team1 VARCHAR(100),
    team2 VARCHAR(100),
    winner VARCHAR(100),
    venue VARCHAR(100),
    toss_winner VARCHAR(100),
    toss_decision VARCHAR(20),
    player_of_match VARCHAR(100),
    umpire1 VARCHAR(100),
    umpire2 VARCHAR(100),
    match_data JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_matches_season ON matches(season);
CREATE INDEX idx_matches_date ON matches(match_date);
CREATE INDEX idx_matches_teams ON matches(team1, team2);

CREATE TABLE predictions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    prediction_type VARCHAR(50) NOT NULL,
    input_data JSONB NOT NULL,
    output_data JSONB NOT NULL,
    confidence_score DECIMAL(5,2),
    model_used VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_predictions_user ON predictions(user_id);
CREATE INDEX idx_predictions_type ON predictions(prediction_type);
CREATE INDEX idx_predictions_date ON predictions(created_at);

CREATE TABLE ml_models (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(100) NOT NULL,
    version VARCHAR(50) NOT NULL,
    task_type VARCHAR(50),
    model_type VARCHAR(50),
    mlflow_run_id VARCHAR(100),
    mlflow_model_uri VARCHAR(500),
    is_active BOOLEAN DEFAULT FALSE,
    metrics JSONB,
    hyperparameters JSONB,
    features_used JSONB,
    trained_at TIMESTAMP,
    deployed_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_ml_models_name ON ml_models(name);
CREATE INDEX idx_ml_models_active ON ml_models(is_active);
CREATE INDEX idx_ml_models_task ON ml_models(task_type);

-- Create performance stats tables
CREATE TABLE batting_stats (
    id SERIAL PRIMARY KEY,
    player_id UUID REFERENCES players(id) ON DELETE CASCADE,
    season VARCHAR(20),
    matches INTEGER DEFAULT 0,
    innings INTEGER DEFAULT 0,
    runs INTEGER DEFAULT 0,
    balls_faced INTEGER DEFAULT 0,
    batting_avg DECIMAL(5,2) DEFAULT 0.0,
    strike_rate DECIMAL(5,2) DEFAULT 0.0,
    centuries INTEGER DEFAULT 0,
    half_centuries INTEGER DEFAULT 0,
    fours INTEGER DEFAULT 0,
    sixes INTEGER DEFAULT 0,
    not_outs INTEGER DEFAULT 0,
    highest_score INTEGER DEFAULT 0,
    vs_team_stats JSONB,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_batting_player ON batting_stats(player_id);
CREATE INDEX idx_batting_season ON batting_stats(season);

CREATE TABLE bowling_stats (
    id SERIAL PRIMARY KEY,
    player_id UUID REFERENCES players(id) ON DELETE CASCADE,
    season VARCHAR(20),
    matches INTEGER DEFAULT 0,
    innings INTEGER DEFAULT 0,
    overs DECIMAL(5,1) DEFAULT 0.0,
    maidens INTEGER DEFAULT 0,
    runs_conceded INTEGER DEFAULT 0,
    wickets INTEGER DEFAULT 0,
    bowling_avg DECIMAL(5,2) DEFAULT 0.0,
    economy DECIMAL(5,2) DEFAULT 0.0,
    strike_rate DECIMAL(5,2) DEFAULT 0.0,
    four_wickets INTEGER DEFAULT 0,
    five_wickets INTEGER DEFAULT 0,
    best_bowling VARCHAR(20),
    vs_team_stats JSONB,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_bowling_player ON bowling_stats(player_id);
CREATE INDEX idx_bowling_season ON bowling_stats(season);

-- Create audit log table
CREATE TABLE audit_logs (
    id SERIAL PRIMARY KEY,
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    action VARCHAR(100) NOT NULL,
    resource_type VARCHAR(50),
    resource_id VARCHAR(100),
    details JSONB,
    ip_address INET,
    user_agent TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_audit_user ON audit_logs(user_id);
CREATE INDEX idx_audit_action ON audit_logs(action);
CREATE INDEX idx_audit_date ON audit_logs(created_at);

-- Create refresh tokens table
CREATE TABLE refresh_tokens (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    token VARCHAR(500) NOT NULL,
    expires_at TIMESTAMP NOT NULL,
    revoked BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_refresh_tokens_token ON refresh_tokens(token);
CREATE INDEX idx_refresh_tokens_user ON refresh_tokens(user_id);

-- Create API keys table
CREATE TABLE api_keys (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(100) NOT NULL,
    key_hash VARCHAR(500) NOT NULL,
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    scopes JSONB,
    expires_at TIMESTAMP,
    is_active BOOLEAN DEFAULT TRUE,
    last_used TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_api_keys_hash ON api_keys(key_hash);
CREATE INDEX idx_api_keys_user ON api_keys(user_id);

-- Create triggers for updated_at
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_users_updated_at BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_players_updated_at BEFORE UPDATE ON players
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Insert sample data
INSERT INTO teams (name, short_code, country, established_year, home_ground) VALUES
    ('Mumbai Indians', 'MI', 'India', 2008, 'Wankhede Stadium'),
    ('Chennai Super Kings', 'CSK', 'India', 2008, 'M. A. Chidambaram Stadium'),
    ('Royal Challengers Bangalore', 'RCB', 'India', 2008, 'M. Chinnaswamy Stadium'),
    ('Kolkata Knight Riders', 'KKR', 'India', 2008, 'Eden Gardens'),
    ('Delhi Capitals', 'DC', 'India', 2008, 'Arun Jaitley Stadium'),
    ('Sunrisers Hyderabad', 'SRH', 'India', 2012, 'Rajiv Gandhi International Stadium'),
    ('Rajasthan Royals', 'RR', 'India', 2008, 'Sawai Mansingh Stadium'),
    ('Punjab Kings', 'PBKS', 'India', 2008, 'PCA Stadium'),
    ('Gujarat Titans', 'GT', 'India', 2022, 'Narendra Modi Stadium'),
    ('Lucknow Super Giants', 'LSG', 'India', 2022, 'Ekana Cricket Stadium')
ON CONFLICT (name) DO NOTHING;

-- Create admin user (password: admin123)
INSERT INTO users (email, password_hash, name, role, is_active) VALUES
    ('admin@cricket.ai', '$2b$12$LQv3c1yqBWVHxkd0qB8gCuG6o5E5cR5p5N5b5J5l5M5n5V5c5X5z5', 'Admin User', 'admin', TRUE)
ON CONFLICT (email) DO NOTHING;

-- Create function for daily stats aggregation
CREATE OR REPLACE FUNCTION aggregate_daily_stats()
RETURNS void AS $$
BEGIN
    -- This function would aggregate daily stats
    -- Implementation depends on specific requirements
    NULL;
END;
$$ LANGUAGE plpgsql;

-- Create view for player career stats
CREATE VIEW player_career_stats AS
SELECT 
    p.id,
    p.name,
    p.team,
    p.role,
    COALESCE(bs.matches, 0) as total_matches,
    COALESCE(bs.runs, 0) as career_runs,
    COALESCE(bs.batting_avg, 0.0) as career_batting_avg,
    COALESCE(bs.strike_rate, 0.0) as career_strike_rate,
    COALESCE(bws.wickets, 0) as career_wickets,
    COALESCE(bws.bowling_avg, 0.0) as career_bowling_avg,
    COALESCE(bws.economy, 0.0) as career_economy
FROM players p
LEFT JOIN (
    SELECT player_id, 
           SUM(matches) as matches,
           SUM(runs) as runs,
           CASE WHEN SUM(runs) > 0 THEN 
               ROUND(SUM(runs)::DECIMAL / NULLIF(SUM(innings) - SUM(not_outs), 0), 2)
           ELSE 0 END as batting_avg,
           CASE WHEN SUM(balls_faced) > 0 THEN 
               ROUND((SUM(runs)::DECIMAL / SUM(balls_faced)) * 100, 2)
           ELSE 0 END as strike_rate
    FROM batting_stats
    GROUP BY player_id
) bs ON p.id = bs.player_id
LEFT JOIN (
    SELECT player_id,
           SUM(wickets) as wickets,
           CASE WHEN SUM(wickets) > 0 THEN 
               ROUND(SUM(runs_conceded)::DECIMAL / SUM(wickets), 2)
           ELSE 0 END as bowling_avg,
           CASE WHEN SUM(overs) > 0 THEN 
               ROUND(SUM(runs_conceded)::DECIMAL / SUM(overs), 2)
           ELSE 0 END as economy
    FROM bowling_stats
    GROUP BY player_id
) bws ON p.id = bws.player_id;

-- Create materialized view for team statistics
CREATE MATERIALIZED VIEW team_statistics AS
SELECT 
    team,
    COUNT(*) as total_players,
    SUM(CASE WHEN role = 'Batsman' THEN 1 ELSE 0 END) as batsmen_count,
    SUM(CASE WHEN role = 'Bowler' THEN 1 ELSE 0 END) as bowlers_count,
    SUM(CASE WHEN role = 'All-rounder' THEN 1 ELSE 0 END) as all_rounders_count,
    AVG(batting_avg) as avg_batting_avg,
    AVG(strike_rate) as avg_strike_rate,
    AVG(bowling_avg) as avg_bowling_avg,
    AVG(economy) as avg_economy
FROM players
WHERE is_active = TRUE
GROUP BY team;

CREATE INDEX idx_team_stats ON team_statistics(team);

-- Refresh materialized view function
CREATE OR REPLACE FUNCTION refresh_team_statistics()
RETURNS TRIGGER AS $$
BEGIN
    REFRESH MATERIALIZED VIEW team_statistics;
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

-- Grant permissions (adjust as needed)
GRANT SELECT ON ALL TABLES IN SCHEMA public TO cricket;
GRANT INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO cricket;
GRANT USAGE ON ALL SEQUENCES IN SCHEMA public TO cricket;