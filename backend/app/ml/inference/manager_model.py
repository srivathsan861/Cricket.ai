import mlflow.pyfunc
import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional
import logging
from datetime import datetime

from app.core.config import settings

logger = logging.getLogger(__name__)

class TeamInferenceService:
    """Inference service for team selection"""
    
    def __init__(self):
        self.model = None
        self.features = [
            'player_role', 'player_age', 'player_experience',
            'batting_avg', 'strike_rate', 'bowling_avg', 'economy',
            'recent_form', 'vs_opponent_avg', 'venue_record',
            'match_type', 'pitch_condition', 'weather'
        ]
    
    async def load_model(self):
        """Load team selection model"""
        if self.model is None:
            try:
                self.model = mlflow.pyfunc.load_model(
                    model_uri=f"models:/team_selection_model/Production"
                )
                logger.info("Team selection model loaded successfully")
            except Exception as e:
                logger.error(f"Failed to load team selection model: {e}")
                self.model = None
    
    async def predict_team(self, players_data: List[Dict]) -> Dict[str, Any]:
        """Predict optimal team composition"""
        
        try:
            if self.model is None:
                await self.load_model()
            
            if self.model is None:
                return self._fallback_prediction(players_data)
            
            # Prepare features
            features_df = self._prepare_features(players_data)
            
            # Make prediction
            predictions = self.model.predict(features_df)
            probabilities = self.model.predict_proba(features_df)
            
            # Get top 11 players
            top_indices = np.argsort(predictions)[-11:][::-1]
            
            selected_players = []
            for idx in top_indices:
                player = players_data[idx]
                selected_players.append({
                    'player_name': player.get('name', f'Player_{idx}'),
                    'selection_score': float(predictions[idx]),
                    'confidence': float(np.max(probabilities[idx])),
                    'role': player.get('role', 'Player')
                })
            
            return {
                'selected_players': selected_players,
                'confidence': float(np.mean(probabilities[top_indices].max(axis=1))),
                'model_used': 'TeamSelectionModel_v1',
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Team prediction failed: {e}")
            return self._fallback_prediction(players_data)
    
    def _prepare_features(self, players_data: List[Dict]) -> pd.DataFrame:
        """Prepare features for model input"""
        
        features_list = []
        for player in players_data:
            features = {}
            for feature in self.features:
                features[feature] = player.get(feature, 0)
            features_list.append(features)
        
        return pd.DataFrame(features_list)
    
    def _fallback_prediction(self, players_data: List[Dict]) -> Dict[str, Any]:
        """Fallback team prediction"""
        
        selected_players = []
        for i, player in enumerate(players_data[:11]):
            selected_players.append({
                'player_name': player.get('name', f'Player_{i}'),
                'selection_score': 0.7 + (i * 0.02),
                'confidence': 0.75,
                'role': player.get('role', ['Batsman', 'Bowler', 'All-rounder'][i % 3])
            })
        
        return {
            'selected_players': selected_players,
            'confidence': 0.75,
            'model_used': 'FallbackTeamSelector',
            'timestamp': datetime.now().isoformat()
        }

class TransferInferenceService:
    """Inference service for transfer recommendations"""
    
    def __init__(self):
        self.model = None
    
    async def load_model(self):
        """Load transfer recommendation model"""
        if self.model is None:
            try:
                self.model = mlflow.pyfunc.load_model(
                    model_uri=f"models:/transfer_recommendation_model/Production"
                )
                logger.info("Transfer recommendation model loaded successfully")
            except Exception as e:
                logger.error(f"Failed to load transfer model: {e}")
                self.model = None
    
    async def recommend_transfers(
        self,
        team_needs: Dict[str, Any],
        available_players: List[Dict]
    ) -> Dict[str, Any]:
        """Recommend players for transfer"""
        
        try:
            if self.model is None:
                await self.load_model()
            
            if self.model is None:
                return self._fallback_recommendations(team_needs, available_players)
            
            # Prepare features
            features_list = []
            for player in available_players:
                features = {
                    'player_age': player.get('age', 25),
                    'player_role': self._encode_role(player.get('role', 'Player')),
                    'batting_avg': player.get('batting_avg', 0),
                    'strike_rate': player.get('strike_rate', 0),
                    'bowling_avg': player.get('bowling_avg', 0),
                    'economy': player.get('economy', 0),
                    'recent_form': player.get('recent_form_score', 0.5),
                    'market_value': player.get('market_value', 0),
                    'team_budget': team_needs.get('budget', 0),
                    'strength_needed': self._encode_strength(team_needs.get('strength_type', 'neutral'))
                }
                features_list.append(features)
            
            features_df = pd.DataFrame(features_list)
            
            # Make predictions
            predictions = self.model.predict(features_df)
            
            # Get top recommendations
            top_indices = np.argsort(predictions)[-10:][::-1]
            
            recommendations = []
            for idx in top_indices:
                player = available_players[idx]
                recommendations.append({
                    'player_name': player.get('name', f'Player_{idx}'),
                    'recommendation_score': float(predictions[idx]),
                    'current_team': player.get('team', 'Unknown'),
                    'fit_reason': self._generate_fit_reason(player, team_needs)
                })
            
            return {
                'recommendations': recommendations,
                'confidence': 0.85,
                'model_used': 'TransferRecommender_v1',
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Transfer recommendation failed: {e}")
            return self._fallback_recommendations(team_needs, available_players)
    
    def _encode_role(self, role: str) -> int:
        """Encode player role"""
        role_map = {
            'Batsman': 0,
            'Bowler': 1,
            'All-rounder': 2,
            'Wicket-keeper': 3
        }
        return role_map.get(role, 0)
    
    def _encode_strength(self, strength: str) -> int:
        """Encode strength type"""
        strength_map = {
            'batting': 0,
            'bowling': 1,
            'neutral': 2
        }
        return strength_map.get(strength, 2)
    
    def _generate_fit_reason(self, player: Dict, team_needs: Dict) -> str:
        """Generate fit reason for recommendation"""
        
        strength_type = team_needs.get('strength_type', 'neutral')
        
        if strength_type == 'batting':
            return f"Strong batting average of {player.get('batting_avg', 0)} with strike rate {player.get('strike_rate', 0)}"
        elif strength_type == 'bowling':
            return f"Excellent bowling economy {player.get('economy', 0)} with average {player.get('bowling_avg', 0)}"
        else:
            return f"Balanced all-rounder with batting avg {player.get('batting_avg', 0)} and bowling avg {player.get('bowling_avg', 0)}"
    
    def _fallback_recommendations(
        self,
        team_needs: Dict[str, Any],
        available_players: List[Dict]
    ) -> Dict[str, Any]:
        """Fallback transfer recommendations"""
        
        recommendations = []
        for i, player in enumerate(available_players[:10]):
            recommendations.append({
                'player_name': player.get('name', f'Player_{i}'),
                'recommendation_score': 0.7 + (i * 0.03),
                'current_team': player.get('team', 'Team_' + str(i % 5)),
                'fit_reason': f"Good fit for {team_needs.get('strength_type', 'neutral')} strength"
            })
        
        return {
            'recommendations': recommendations,
            'confidence': 0.7,
            'model_used': 'FallbackTransferRecommender',
            'timestamp': datetime.now().isoformat()
        }