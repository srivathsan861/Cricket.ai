from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime

class OpponentAnalysisRequest(BaseModel):
    player_name: str
    player_team: str
    opponent_team: str
    opponent_players: List[str]
    match_type: str = "T20"

class ImprovementArea(BaseModel):
    aspect: str
    current_level: str
    improvement_suggestion: str
    priority: str

class PlayerRecommendation(BaseModel):
    player_name: str
    threat_level: str
    batting_avg: float
    strike_rate: float
    wickets: int
    economy: float
    reason: str

class OpponentAnalysisResponse(BaseModel):
    player_name: str
    improvement_areas: List[ImprovementArea]
    players_to_watch: List[PlayerRecommendation]
    confidence_score: float
    model_used: str
    generated_at: datetime = Field(default_factory=datetime.now)