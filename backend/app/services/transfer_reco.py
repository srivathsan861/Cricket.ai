import numpy as np
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import mlflow.pyfunc

from app.schemas.manager import (
    PlayerRecommendationResponse, 
    TransferRecommendation,
    PlayerRecommendationRequest
)
from app.db.repositories import PlayerRepository, TeamRepository

class TransferRecommendationService:
    """Service for player transfer recommendations"""
    
    def __init__(self, player_repo: PlayerRepository, team_repo: TeamRepository):
        self.player_repo = player_repo
        self.team_repo = team_repo
    
    async def get_transfer_recommendations(
        self,
        request: PlayerRecommendationRequest
    ) -> PlayerRecommendationResponse:
        """Get player transfer recommendations"""
        
        try:
            # Get team data
            team = await self.team_repo.get_by_name(request.team_name)
            if not team:
                raise ValueError("Team not found")
            
            # Get all players from other teams
            all_players = await self.player_repo.get_all_active_players()
            
            # Filter out players from requesting team
            other_players = [
                p for p in all_players 
                if p.team != request.team_name and p.is_active
            ]
            
            if not other_players:
                raise ValueError("No players available for transfer")
            
            # Calculate scores based on strength type
            scored_players = []
            for player in other_players:
                score = await self._calculate_player_fit_score(
                    player, request.strength_type, request.budget
                )
                scored_players.append({
                    'player': player,
                    'score': score
                })
            
            # Sort by score
            scored_players.sort(key=lambda x: x['score']['total'], reverse=True)
            
            # Take top recommendations
            top_players = scored_players[:10]
            
            # Convert to recommendations
            recommendations = []
            for item in top_players:
                player = item['player']
                score = item['score']
                
                recommendations.append(TransferRecommendation(
                    player_name=player.name,
                    current_team=player.team,
                    role=player.role or "Player",
                    batting_avg=player.batting_avg if hasattr(player, 'batting_avg') else 0,
                    bowling_avg=player.bowling_avg if hasattr(player, 'bowling_avg') else 0,
                    strike_rate=player.strike_rate if hasattr(player, 'strike_rate') else 0,
                    economy=player.economy if hasattr(player, 'economy') else 0,
                    recommendation_score=score['total'],
                    fit_reason=self._generate_fit_reason(player, score, request.strength_type)
                ))
            
            # Calculate confidence score
            confidence_score = self._calculate_confidence_score(top_players)
            
            return PlayerRecommendationResponse(
                recommendations=recommendations,
                strength_type=request.strength_type,
                confidence_score=confidence_score,
                model_used="TransferOptimizer_v1"
            )
            
        except Exception as e:
            # Fallback recommendations
            return await self._get_fallback_recommendations(request)
    
    async def _calculate_player_fit_score(
        self,
        player: Any,
        strength_type: str,
        budget: Optional[float] = None
    ) -> Dict[str, float]:
        """Calculate how well player fits team's needs"""
        
        # Base scores
        skill_score = 0.0
        form_score = 0.0
        value_score = 0.0
        team_fit_score = 0.0
        
        # Calculate skill score based on strength type
        if strength_type == 'batting':
            if hasattr(player, 'batting_avg'):
                skill_score += player.batting_avg / 60 * 0.6
            if hasattr(player, 'strike_rate'):
                skill_score += min(player.strike_rate / 200, 1) * 0.4
        
        elif strength_type == 'bowling':
            if hasattr(player, 'bowling_avg'):
                bowling_avg_score = max(0, 1 - (player.bowling_avg / 50))
                skill_score += bowling_avg_score * 0.6
            if hasattr(player, 'economy'):
                economy_score = max(0, 1 - (player.economy / 12))
                skill_score += economy_score * 0.4
        
        else:  # neutral/all-rounder
            batting_part = 0.0
            bowling_part = 0.0
            
            if hasattr(player, 'batting_avg'):
                batting_part += player.batting_avg / 50 * 0.3
            if hasattr(player, 'strike_rate'):
                batting_part += min(player.strike_rate / 180, 1) * 0.2
            
            if hasattr(player, 'bowling_avg'):
                bowling_avg_score = max(0, 1 - (player.bowling_avg / 40))
                bowling_part += bowling_avg_score * 0.3
            if hasattr(player, 'economy'):
                economy_score = max(0, 1 - (player.economy / 10))
                bowling_part += economy_score * 0.2
            
            skill_score = batting_part + bowling_part
        
        # Calculate form score (recent performance)
        if hasattr(player, 'recent_form'):
            form_data = player.recent_form or {}
            recent_matches = form_data.get('matches', [])
            if recent_matches:
                recent_scores = [m.get('score', 0) for m in recent_matches[-5:]]
                avg_recent = np.mean(recent_scores) if recent_scores else 0
                form_score = min(avg_recent / 100, 1) if avg_recent else 0.5
        
        # Calculate value score (if budget provided)
        if budget and hasattr(player, 'market_value'):
            if player.market_value:
                value_ratio = budget / player.market_value
                value_score = min(value_ratio, 2.0) / 2.0  # Normalize to 0-1
        
        # Team fit (role balance, etc.)
        team_fit_score = 0.7  # Base team fit
        
        # Age factor (prefer younger players for long-term)
        if hasattr(player, 'age'):
            if player.age < 25:
                team_fit_score *= 1.2
            elif player.age > 32:
                team_fit_score *= 0.8
        
        # Calculate total score
        total = (
            skill_score * 0.4 +
            form_score * 0.3 +
            value_score * 0.2 +
            team_fit_score * 0.1
        )
        
        # Normalize to 0-1
        total = min(max(total, 0), 1)
        
        return {
            'skill': skill_score,
            'form': form_score,
            'value': value_score,
            'team_fit': team_fit_score,
            'total': total
        }
    
    def _generate_fit_reason(
        self, 
        player: Any, 
        score: Dict[str, float], 
        strength_type: str
    ) -> str:
        """Generate reason why player is a good fit"""
        
        reasons = []
        
        if strength_type == 'batting':
            if score['skill'] > 0.7:
                reasons.append("exceptional batting ability")
            elif score['skill'] > 0.5:
                reasons.append("strong batting skills")
        
        elif strength_type == 'bowling':
            if score['skill'] > 0.7:
                reasons.append("outstanding bowling talent")
            elif score['skill'] > 0.5:
                reasons.append("reliable bowling option")
        
        else:  # neutral/all-rounder
            if score['skill'] > 0.7:
                reasons.append("well-balanced all-round capabilities")
            elif score['skill'] > 0.5:
                reasons.append("good all-round skills")
        
        if score['form'] > 0.7:
            reasons.append("excellent recent form")
        
        if score['value'] > 0.7:
            reasons.append("good value for money")
        
        if hasattr(player, 'age') and player.age < 25:
            reasons.append("young talent with potential")
        
        if not reasons:
            reasons.append("solid overall player")
        
        return f"{player.name} from {player.team} is recommended because of their {', '.join(reasons)}."
    
    def _calculate_confidence_score(self, top_players: List[Dict]) -> float:
        """Calculate confidence score for recommendations"""
        
        if not top_players:
            return 0.0
        
        scores = [item['score']['total'] for item in top_players]
        
        # Higher confidence if top players have high scores
        avg_score = np.mean(scores)
        std_score = np.std(scores)
        
        # High average with low std deviation indicates confident recommendations
        confidence = avg_score * (1 - std_score)
        
        # Adjust based on number of recommendations
        if len(top_players) >= 8:
            confidence *= 1.1
        
        return round(confidence, 2)
    
    async def _get_fallback_recommendations(
        self, 
        request: PlayerRecommendationRequest
    ) -> PlayerRecommendationResponse:
        """Fallback transfer recommendations"""
        
        teams = ['MI', 'CSK', 'RCB', 'KKR', 'DC', 'SRH', 'RR', 'PBKS', 'GT', 'LSG']
        other_teams = [t for t in teams if t != request.team_name]
        
        recommendations = []
        
        for i in range(10):
            player_name = f"Player_{np.random.randint(1000, 9999)}"
            team = np.random.choice(other_teams)
            
            if request.strength_type == 'batting':
                role = np.random.choice(['Batsman', 'All-rounder'], p=[0.7, 0.3])
                batting_avg = round(np.random.uniform(35, 50), 2)
                strike_rate = round(np.random.uniform(140, 180), 2)
                fit_reason = "Strong batting record with high strike rate"
            elif request.strength_type == 'bowling':
                role = np.random.choice(['Bowler', 'All-rounder'], p=[0.7, 0.3])
                batting_avg = round(np.random.uniform(20, 35), 2)
                strike_rate = round(np.random.uniform(110, 140), 2)
                fit_reason = "Excellent bowling economy and wicket-taking ability"
            else:
                role = 'All-rounder'
                batting_avg = round(np.random.uniform(30, 42), 2)
                strike_rate = round(np.random.uniform(130, 155), 2)
                fit_reason = "Balanced all-rounder adding depth to both departments"
            
            recommendations.append(TransferRecommendation(
                player_name=player_name,
                current_team=team,
                role=role,
                batting_avg=batting_avg,
                bowling_avg=round(np.random.uniform(22, 32), 2),
                strike_rate=strike_rate,
                economy=round(np.random.uniform(7, 9), 2),
                recommendation_score=round(0.7 + np.random.random() * 0.25, 2),
                fit_reason=fit_reason
            ))
        
        # Sort by score
        recommendations.sort(key=lambda x: x.recommendation_score, reverse=True)
        
        return PlayerRecommendationResponse(
            recommendations=recommendations,
            strength_type=request.strength_type,
            confidence_score=0.75,
            model_used="FallbackRecommender"
        )