import mlflow.pyfunc
import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional
import logging
from datetime import datetime
import joblib
import json
from pathlib import Path

from app.core.config import settings

logger = logging.getLogger(__name__)

class ModelCache:
    """Singleton model cache"""
    
    _instance = None
    _models = {}
    _cache_time = {}
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def get_model(self, model_name: str) -> Optional[mlflow.pyfunc.PyFuncModel]:
        """Get model from cache"""
        if model_name in self._models:
            # Check if cache is still valid (1 hour)
            if model_name in self._cache_time:
                cache_age = (datetime.now() - self._cache_time[model_name]).total_seconds()
                if cache_age < 3600:  # 1 hour
                    return self._models[model_name]
                else:
                    # Cache expired
                    del self._models[model_name]
                    del self._cache_time[model_name]
        return None
    
    def set_model(self, model_name: str, model: mlflow.pyfunc.PyFuncModel):
        """Set model in cache"""
        self._models[model_name] = model
        self._cache_time[model_name] = datetime.now()
    
    def clear_cache(self):
        """Clear model cache"""
        self._models.clear()
        self._cache_time.clear()

class PlayerInferenceService:
    """Service for player opponent analysis predictions"""
    
    def __init__(self):
        self.model_cache = ModelCache()
        self.local_models_path = Path("ml_models/player_opponent")
        
        # Feature columns for the model
        self.feature_columns = [
            'player_role', 'opponent_team', 'venue', 'match_type',
            'career_batting_avg', 'career_strike_rate',
            'career_bowling_avg', 'career_economy',
            'recent_batting_avg', 'recent_strike_rate',
            'recent_bowling_avg', 'recent_economy',
            'vs_opponent_batting_avg', 'vs_opponent_strike_rate',
            'vs_opponent_bowling_avg', 'vs_opponent_economy',
            'is_home', 'pitch_type', 'weather',
            'batting_form_index', 'bowling_form_index', 'home_advantage'
        ]
        
        # Feature mappings
        self.feature_mappings = {
            'player_role': {'batsman': 0, 'bowler': 1, 'all_rounder': 2, 'wicket_keeper': 3},
            'opponent_team': {
                'MI': 0, 'CSK': 1, 'RCB': 2, 'KKR': 3, 'DC': 4,
                'SRH': 5, 'RR': 6, 'PBKS': 7, 'GT': 8, 'LSG': 9
            },
            'venue': {
                'Wankhede': 0, 'Chepauk': 1, 'Chinnaswamy': 2, 'Eden': 3,
                'Arun Jaitley': 4, 'Rajiv Gandhi': 5, 'Sawai Mansingh': 6,
                'PCA': 7, 'Narendra Modi': 8, 'Ekana': 9
            },
            'match_type': {'T20': 0, 'ODI': 1, 'Test': 2},
            'pitch_type': {'batting': 0, 'bowling': 1, 'neutral': 2},
            'weather': {'clear': 0, 'humid': 1, 'overcast': 2, 'rainy': 3}
        }
    
    async def load_model(self, use_mlflow: bool = True) -> Optional[mlflow.pyfunc.PyFuncModel]:
        """Load the player model from MLflow or local cache"""
        
        model_name = "player_opponent_model"
        
        # Check cache first
        cached_model = self.model_cache.get_model(model_name)
        if cached_model:
            logger.info("Using cached model")
            return cached_model
        
        try:
            if use_mlflow and settings.MLFLOW_TRACKING_URI:
                # Try to load from MLflow
                mlflow.set_tracking_uri(settings.MLFLOW_TRACKING_URI)
                
                # Try production model first
                try:
                    model = mlflow.pyfunc.load_model(
                        model_uri=f"models:/{model_name}/Production"
                    )
                    logger.info(f"Loaded {model_name} from MLflow (Production)")
                except Exception as e1:
                    logger.warning(f"Failed to load Production model: {e1}")
                    # Try latest version
                    try:
                        model = mlflow.pyfunc.load_model(
                            model_uri=f"models:/{model_name}/latest"
                        )
                        logger.info(f"Loaded {model_name} from MLflow (latest)")
                    except Exception as e2:
                        logger.error(f"Failed to load model from MLflow: {e2}")
                        model = None
            
            # Fallback to local model
            if not model and self.local_models_path.exists():
                local_model_path = self.local_models_path / "player_model.pkl"
                if local_model_path.exists():
                    model = joblib.load(local_model_path)
                    logger.info(f"Loaded local model from {local_model_path}")
                else:
                    logger.warning("Local model file not found")
                    model = None
            
            # Cache the model
            if model:
                self.model_cache.set_model(model_name, model)
            
            return model
            
        except Exception as e:
            logger.error(f"Failed to load model: {e}")
            return None
    
    async def predict(
        self,
        player_data: Dict[str, Any],
        opponent_team: str,
        match_conditions: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Make prediction for player vs opponent"""
        
        try:
            # Load model
            model = await self.load_model()
            if not model:
                logger.warning("Model not available, using fallback prediction")
                return self._fallback_prediction(player_data, opponent_team, match_conditions)
            
            # Prepare features
            features = self._prepare_features(player_data, opponent_team, match_conditions)
            
            if features is None:
                return self._fallback_prediction(player_data, opponent_team, match_conditions)
            
            # Make prediction
            try:
                # For MLflow models
                if hasattr(model, 'predict'):
                    prediction = model.predict(features)
                    probabilities = model.predict_proba(features) if hasattr(model, 'predict_proba') else None
                else:
                    # For sklearn models loaded locally
                    prediction = model.predict(features)
                    probabilities = model.predict_proba(features) if hasattr(model, 'predict_proba') else None
                
                # Process results
                if probabilities is not None:
                    confidence = float(np.max(probabilities))
                    prob_list = probabilities.tolist()
                else:
                    confidence = 0.7  # Default confidence
                    prob_list = []
                
                # Get prediction explanation
                explanation = await self._generate_explanation(
                    model, features, prediction, player_data, opponent_team
                )
                
                # Generate improvement suggestions
                improvements = self._generate_improvements(
                    prediction, player_data, explanation
                )
                
                # Get players to watch
                players_to_watch = await self._get_players_to_watch(
                    opponent_team, player_data
                )
                
                return {
                    'prediction': int(prediction[0]) if hasattr(prediction, '__len__') else int(prediction),
                    'confidence': confidence,
                    'probabilities': prob_list,
                    'explanation': explanation,
                    'improvement_areas': improvements,
                    'players_to_watch': players_to_watch,
                    'model_version': 'player_opponent_v1',
                    'timestamp': datetime.now().isoformat()
                }
                
            except Exception as e:
                logger.error(f"Prediction failed: {e}")
                return self._fallback_prediction(player_data, opponent_team, match_conditions)
                
        except Exception as e:
            logger.error(f"Prediction service failed: {e}")
            return self._fallback_prediction(player_data, opponent_team, match_conditions)
    
    def _prepare_features(
        self,
        player_data: Dict[str, Any],
        opponent_team: str,
        match_conditions: Dict[str, Any]
    ) -> Optional[pd.DataFrame]:
        """Prepare features for model input"""
        
        try:
            features = {}
            
            # Map player role
            player_role = player_data.get('role', 'batsman')
            features['player_role'] = self.feature_mappings['player_role'].get(
                player_role.lower().replace(' ', '_'), 0
            )
            
            # Map opponent team
            features['opponent_team'] = self.feature_mappings['opponent_team'].get(
                opponent_team, 0
            )
            
            # Map venue
            venue = match_conditions.get('venue', 'neutral')
            features['venue'] = self.feature_mappings['venue'].get(venue, 0)
            
            # Map match type
            match_type = match_conditions.get('match_type', 'T20')
            features['match_type'] = self.feature_mappings['match_type'].get(match_type, 0)
            
            # Map pitch type
            pitch_type = match_conditions.get('pitch_type', 'neutral')
            features['pitch_type'] = self.feature_mappings['pitch_type'].get(pitch_type, 2)
            
            # Map weather
            weather = match_conditions.get('weather', 'clear')
            features['weather'] = self.feature_mappings['weather'].get(weather, 0)
            
            # Player stats
            features['career_batting_avg'] = player_data.get('career_batting_avg', 30.0)
            features['career_strike_rate'] = player_data.get('career_strike_rate', 120.0)
            features['career_bowling_avg'] = player_data.get('career_bowling_avg', 35.0)
            features['career_economy'] = player_data.get('career_economy', 8.5)
            
            # Recent form (last 5 matches average)
            features['recent_batting_avg'] = player_data.get('recent_batting_avg', 25.0)
            features['recent_strike_rate'] = player_data.get('recent_strike_rate', 115.0)
            features['recent_bowling_avg'] = player_data.get('recent_bowling_avg', 32.0)
            features['recent_economy'] = player_data.get('recent_economy', 8.0)
            
            # Opponent-specific stats (would come from database in production)
            features['vs_opponent_batting_avg'] = player_data.get('vs_opponent_batting_avg', 28.0)
            features['vs_opponent_strike_rate'] = player_data.get('vs_opponent_strike_rate', 125.0)
            features['vs_opponent_bowling_avg'] = player_data.get('vs_opponent_bowling_avg', 30.0)
            features['vs_opponent_economy'] = player_data.get('vs_opponent_economy', 7.5)
            
            # Home advantage
            features['is_home'] = 1 if match_conditions.get('is_home', False) else 0
            
            # Derived features
            features['batting_form_index'] = (
                features['recent_batting_avg'] * 
                features['recent_strike_rate'] / 100
            )
            features['bowling_form_index'] = (
                (1 / features['recent_bowling_avg'] if features['recent_bowling_avg'] > 0 else 0) * 
                (10 - features['recent_economy'])
            )
            features['home_advantage'] = (
                features['is_home'] * 
                features['career_batting_avg']
            )
            
            # Create DataFrame with correct column order
            # Ensure all expected columns are present
            for col in self.feature_columns:
                if col not in features:
                    features[col] = 0  # Default value
            
            df = pd.DataFrame([features])[self.feature_columns]
            
            return df
            
        except Exception as e:
            logger.error(f"Feature preparation failed: {e}")
            return None
    
    async def _generate_explanation(
        self,
        model: Any,
        features: pd.DataFrame,
        prediction: Any,
        player_data: Dict[str, Any],
        opponent_team: str
    ) -> Dict[str, Any]:
        """Generate explanation for the prediction"""
        
        try:
            # Get feature importances if available
            if hasattr(model, 'feature_importances_'):
                importances = model.feature_importances_
                top_features = []
                
                for i, col in enumerate(features.columns):
                    if i < len(importances):
                        top_features.append({
                            'feature': col,
                            'importance': float(importances[i])
                        })
                
                # Sort by importance
                top_features.sort(key=lambda x: x['importance'], reverse=True)
                top_features = top_features[:5]  # Top 5 features
            else:
                # Fallback to rule-based explanation
                top_features = self._rule_based_explanation(player_data, opponent_team)
            
            # Generate textual explanation
            explanation_text = self._generate_explanation_text(
                prediction, top_features, player_data, opponent_team
            )
            
            return {
                'top_features': top_features,
                'explanation': explanation_text,
                'prediction_confidence': 'High' if len(top_features) > 0 else 'Medium'
            }
            
        except Exception as e:
            logger.error(f"Explanation generation failed: {e}")
            return {
                'top_features': [],
                'explanation': 'Model predicts based on overall player performance and conditions.',
                'prediction_confidence': 'Medium'
            }
    
    def _rule_based_explanation(
        self,
        player_data: Dict[str, Any],
        opponent_team: str
    ) -> List[Dict[str, Any]]:
        """Generate rule-based feature explanations"""
        
        features = []
        
        # Recent form
        recent_batting_avg = player_data.get('recent_batting_avg', 0)
        if recent_batting_avg > 40:
            features.append({
                'feature': 'recent_batting_avg',
                'importance': 0.3,
                'reason': 'Excellent recent batting form'
            })
        elif recent_batting_avg < 20:
            features.append({
                'feature': 'recent_batting_avg',
                'importance': -0.2,
                'reason': 'Poor recent batting form'
            })
        
        # Career average
        career_batting_avg = player_data.get('career_batting_avg', 0)
        if career_batting_avg > 35:
            features.append({
                'feature': 'career_batting_avg',
                'importance': 0.25,
                'reason': 'Strong career batting average'
            })
        
        # Strike rate
        strike_rate = player_data.get('career_strike_rate', 0)
        if strike_rate > 140:
            features.append({
                'feature': 'career_strike_rate',
                'importance': 0.2,
                'reason': 'High strike rate indicating aggressive batting'
            })
        
        # Bowling economy
        economy = player_data.get('career_economy', 10)
        if economy < 7:
            features.append({
                'feature': 'career_economy',
                'importance': 0.25,
                'reason': 'Excellent economy rate'
            })
        
        return features[:5]
    
    def _generate_explanation_text(
        self,
        prediction: Any,
        top_features: List[Dict[str, Any]],
        player_data: Dict[str, Any],
        opponent_team: str
    ) -> str:
        """Generate textual explanation"""
        
        pred_value = int(prediction[0]) if hasattr(prediction, '__len__') else int(prediction)
        
        if pred_value >= 4:
            base = f"Expected to perform exceptionally well against {opponent_team}. "
        elif pred_value >= 3:
            base = f"Likely to perform well against {opponent_team}. "
        elif pred_value >= 2:
            base = f"Expected to have an average performance against {opponent_team}. "
        else:
            base = f"May struggle against {opponent_team}. "
        
        # Add feature reasons
        if top_features:
            reasons = []
            for feat in top_features[:2]:
                reason = feat.get('reason', '')
                if reason:
                    reasons.append(reason.lower())
            
            if reasons:
                base += "Key factors: " + ", ".join(reasons) + "."
        
        return base
    
    def _generate_improvements(
        self,
        prediction: Any,
        player_data: Dict[str, Any],
        explanation: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Generate improvement suggestions"""
        
        improvements = []
        pred_value = int(prediction[0]) if hasattr(prediction, '__len__') else int(prediction)
        
        # Based on prediction score
        if pred_value <= 2:
            improvements.append({
                'aspect': 'Overall Performance',
                'current_level': 'Low',
                'improvement_suggestion': 'Focus on building confidence and consistency. Work on mental preparation.',
                'priority': 'High'
            })
        
        # Based on player stats
        batting_avg = player_data.get('career_batting_avg', 0)
        if batting_avg < 25:
            improvements.append({
                'aspect': 'Batting Average',
                'current_level': 'Below Average',
                'improvement_suggestion': 'Work on shot selection and running between wickets to improve average.',
                'priority': 'High'
            })
        
        strike_rate = player_data.get('career_strike_rate', 0)
        if strike_rate < 120:
            improvements.append({
                'aspect': 'Strike Rate',
                'current_level': 'Low',
                'improvement_suggestion': 'Practice power-hitting and improve boundary percentage.',
                'priority': 'Medium'
            })
        
        economy = player_data.get('career_economy', 10)
        if economy > 9:
            improvements.append({
                'aspect': 'Bowling Economy',
                'current_level': 'High',
                'improvement_suggestion': 'Work on line and length control, especially in death overs.',
                'priority': 'High'
            })
        
        # If no specific improvements, add general ones
        if not improvements:
            improvements.append({
                'aspect': 'Match Preparation',
                'current_level': 'Good',
                'improvement_suggestion': 'Study opponent bowling/batting patterns and prepare accordingly.',
                'priority': 'Medium'
            })
        
        return improvements
    
    async def _get_players_to_watch(
        self,
        opponent_team: str,
        player_data: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Get key opponent players to watch"""
        
        # This would normally query a database
        # For now, generate mock data
        
        players = []
        threat_levels = ['High', 'Medium', 'Low']
        
        # Generate 3-5 opponent players
        for i in range(np.random.randint(3, 6)):
            threat = threat_levels[i % len(threat_levels)]
            
            # Generate player stats based on threat level
            if threat == 'High':
                batting_avg = round(np.random.uniform(35, 50), 2)
                strike_rate = round(np.random.uniform(140, 180), 2)
                wickets = np.random.randint(20, 40)
                economy = round(np.random.uniform(7, 8.5), 2)
                reason = f"Consistent performer with excellent record. Key player for {opponent_team}."
            elif threat == 'Medium':
                batting_avg = round(np.random.uniform(28, 40), 2)
                strike_rate = round(np.random.uniform(125, 150), 2)
                wickets = np.random.randint(15, 30)
                economy = round(np.random.uniform(8, 9.5), 2)
                reason = f"Solid performer who can change the game. Important for {opponent_team}."
            else:
                batting_avg = round(np.random.uniform(22, 35), 2)
                strike_rate = round(np.random.uniform(115, 135), 2)
                wickets = np.random.randint(10, 25)
                economy = round(np.random.uniform(9, 10.5), 2)
                reason = f"Capable player who can contribute. Worth watching for {opponent_team}."
            
            players.append({
                'player_name': f"Player_{np.random.randint(100, 999)}",
                'threat_level': threat,
                'batting_avg': batting_avg,
                'strike_rate': strike_rate,
                'wickets': wickets,
                'economy': economy,
                'reason': reason
            })
        
        return players
    
    def _fallback_prediction(
        self,
        player_data: Dict[str, Any],
        opponent_team: str,
        match_conditions: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Fallback prediction when model is not available"""
        
        # Simple rule-based prediction
        batting_avg = player_data.get('career_batting_avg', 30)
        strike_rate = player_data.get('career_strike_rate', 120)
        bowling_avg = player_data.get('career_bowling_avg', 35)
        economy = player_data.get('career_economy', 8.5)
        
        # Calculate score
        score = (
            (batting_avg / 50) * 0.3 +
            (strike_rate / 180) * 0.2 +
            (1 - bowling_avg / 50) * 0.3 +
            (1 - economy / 12) * 0.2
        )
        
        # Convert to 1-5 rating
        rating = max(1, min(5, int(score * 4) + 1))
        
        # Generate improvements
        improvements = []
        if batting_avg < 25:
            improvements.append({
                'aspect': 'Batting Average',
                'current_level': 'Low',
                'improvement_suggestion': 'Focus on building innings and reducing dot balls.',
                'priority': 'High'
            })
        
        if strike_rate < 120:
            improvements.append({
                'aspect': 'Strike Rate',
                'current_level': 'Low',
                'improvement_suggestion': 'Practice boundary hitting and improve running between wickets.',
                'priority': 'Medium'
            })
        
        if not improvements:
            improvements.append({
                'aspect': 'General Performance',
                'current_level': 'Good',
                'improvement_suggestion': 'Maintain current form and focus on match situations.',
                'priority': 'Low'
            })
        
        # Get players to watch
        players_to_watch = [
            {
                'player_name': 'Key Opponent Batsman',
                'threat_level': 'High',
                'batting_avg': 42.5,
                'strike_rate': 148.3,
                'wickets': 15,
                'economy': 8.2,
                'reason': f'Top run-scorer for {opponent_team} with excellent recent form.'
            },
            {
                'player_name': 'Key Opponent Bowler',
                'threat_level': 'Medium',
                'batting_avg': 18.7,
                'strike_rate': 125.4,
                'wickets': 28,
                'economy': 7.6,
                'reason': f'Leading wicket-taker for {opponent_team} with good economy.'
            }
        ]
        
        return {
            'prediction': rating,
            'confidence': 0.6,
            'probabilities': [],
            'explanation': {
                'top_features': [
                    {'feature': 'career_batting_avg', 'importance': 0.3, 'reason': 'Batting average'},
                    {'feature': 'career_strike_rate', 'importance': 0.2, 'reason': 'Strike rate'}
                ],
                'explanation': f'Based on career stats and recent form against {opponent_team}.',
                'prediction_confidence': 'Medium'
            },
            'improvement_areas': improvements,
            'players_to_watch': players_to_watch,
            'model_version': 'Fallback_RuleBased',
            'timestamp': datetime.now().isoformat()
        }