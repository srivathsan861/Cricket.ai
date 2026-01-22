from pydantic import BaseModel, Field
from typing import List, Dict, Optional

class TeamSelectionRequest(BaseModel):
    team_name: str
    opponent_team: str
    available_players: List[str]
    match_type: str = "T20"

class PlayerSelection(BaseModel):
    player_name: str
    role: str
    selection_score: float
    batting_score: float
    bowling_score: float
    form_score: float
    reason: str

class TeamSelectionResponse(BaseModel):
    selected_xi: List[PlayerSelection]
    bench_players: List[PlayerSelection]
    team_balance: Dict[str, int]
    confidence_score: float
    model_used: str

class PlayerRecommendationRequest(BaseModel):
    team_name: str
    strength_type: str  # batting, bowling, neutral
    budget: Optional[float] = None

class TransferRecommendation(BaseModel):
    player_name: str
    current_team: str
    role: str
    batting_avg: float
    bowling_avg: float
    strike_rate: float
    economy: float
    recommendation_score: float
    fit_reason: str

class PlayerRecommendationResponse(BaseModel):
    recommendations: List[TransferRecommendation]
    strength_type: str
    confidence_score: float
    model_used: str