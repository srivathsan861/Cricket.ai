from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, JSON, ForeignKey, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.dialects.postgresql import UUID
import uuid
from datetime import datetime

Base = declarative_base()


class User(Base):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)
    name = Column(String, nullable=False)
    role = Column(String, nullable=False)  # 'player', 'manager', 'admin'
    team = Column(String, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Player(Base):
    __tablename__ = "players"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, nullable=False)
    team = Column(String, nullable=False)
    role = Column(String)  # batsman, bowler, all_rounder, wicket_keeper
    batting_style = Column(String)
    bowling_style = Column(String)

    # Career stats
    matches = Column(Integer, default=0)
    innings = Column(Integer, default=0)
    runs = Column(Integer, default=0)
    batting_avg = Column(Float, default=0.0)
    strike_rate = Column(Float, default=0.0)
    centuries = Column(Integer, default=0)
    half_centuries = Column(Integer, default=0)

    # Bowling stats
    wickets = Column(Integer, default=0)
    bowling_avg = Column(Float, default=0.0)
    economy = Column(Float, default=0.0)
    best_bowling = Column(String)

    # Recent form (last 5 matches)
    recent_form = Column(JSON)  # Store array of recent match scores
    created_at = Column(DateTime, default=datetime.utcnow)


class Match(Base):
    __tablename__ = "matches"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    match_id = Column(String, unique=True, index=True)
    season = Column(String)
    match_date = Column(DateTime)
    team1 = Column(String)
    team2 = Column(String)
    winner = Column(String)
    venue = Column(String)
    toss_winner = Column(String)
    toss_decision = Column(String)
    player_of_match = Column(String)
    match_data = Column(JSON)  # Full match details
    created_at = Column(DateTime, default=datetime.utcnow)


class PredictionHistory(Base):
    __tablename__ = "predictions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    prediction_type = Column(String)  # opponent_analysis, team_selection, transfer_recommendation
    input_data = Column(JSON)
    output_data = Column(JSON)
    confidence_score = Column(Float)
    model_used = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)


class MLModel(Base):
    __tablename__ = "ml_models"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, nullable=False)
    version = Column(String, nullable=False)
    task_type = Column(String)  # classification, regression, ranking
    model_type = Column(String)  # xgboost, lightgbm, ensemble
    mlflow_run_id = Column(String)
    mlflow_model_uri = Column(String)
    is_active = Column(Boolean, default=False)
    metrics = Column(JSON)
    trained_at = Column(DateTime, default=datetime.utcnow)
    created_at = Column(DateTime, default=datetime.utcnow)