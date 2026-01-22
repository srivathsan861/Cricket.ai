from pydantic import BaseModel
from typing import Dict, Any, List
from datetime import datetime

class MLModelMetrics(BaseModel):
    model_name: str
    accuracy: float
    precision: float
    recall: float
    f1_score: float
    is_active: bool
    trained_at: datetime

class TrainingRequest(BaseModel):
    pipeline: str  # 'player_opponent', 'team_selection', 'transfer_recommendation'
    data_source: Optional[str] = None
    hyperparameters: Optional[Dict[str, Any]] = None

class TrainingResponse(BaseModel):
    status: str
    pipeline: str
    run_id: str
    metrics: Dict[str, float]
    message: str