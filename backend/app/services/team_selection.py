import numpy as np
from datetime import datetime
from typing import List, Dict, Any, Optional
import mlflow.pyfunc

from app.schemas.manager import TeamSelectionResponse, PlayerSelection
from app.db.repositories import PlayerRepository, TeamRepository

class TeamSelectionService:
    """Service for team selection optimization"""
    
    def __init__(self, player_repo: PlayerRepository, team_repo: TeamRepository):
        self.player_repo = player_repo
        self.team_repo = team_repo
    
    async def select_optimal_team(
        self,
        team_name: str,
        opponent_team: str,
        available_players: List[str],
        match_type: str = "T20"
    ) -> TeamSelectionResponse:
        """Select optimal team based on opponent and conditions"""
        
        try:
            # Get team and opponent data
            team = await self.team_repo.get_by_name(team_name)
            opponent = await self.team_repo.get_by_name(opponent_team)
            
            if not team or not opponent:
                raise ValueError("Team or opponent not found")
            
            # Get player data
            players = []
            for player_name in available_players:
                player = await self.player_repo.get_by_name_and_team(player_name, team_name)
                if player:
                    players.append(player)
            
            if len(players) < 11:
                raise ValueError("Insufficient players for team selection")
            
            # Calculate scores for each player
            player_scores = []
            for player in players:
                score = await self._calculate_player_score(
                    player, opponent, match_type
                )
                player_scores.append({
                    'player': player,
                    'score': score
                })
            
            # Sort by score
            player_scores.sort(key=lambda x: x['score']['total'], reverse=True)
            
            # Select playing XI (top 11)
            selected_xi_data = player_scores[:11]
            bench_players_data = player_scores[11:15] if len(player_scores) > 11 else []
            
            # Convert to PlayerSelection objects
            selected_xi = []
            for item in selected_xi_data:
                player = item['player']
                score = item['score']
                selected_xi.append(PlayerSelection(
                    player_name=player.name,
                    role=player.role or "Player",
                    selection_score=score['total'],
                    batting_score=score['batting'],
                    bowling_score=score['bowling'],
                    form_score=score['form'],
                    reason=self._generate_selection_reason(player, score)
                ))
            
            bench_players = []
            for item in bench_players_data:
                player = item['player']
                score = item['score']
                bench_players.append(PlayerSelection(
                    player_name=player.name,
                    role=player.role or "Player",
                    selection_score=score['total'],
                    batting_score=score['batting'],
                    bowling_score=score['bowling'],
                    form_score=score['form'],
                    reason=f"Good backup for {player.role.lower() if player.role else 'player'} position"
                ))
            
            # Calculate team balance
            team_balance = self._calculate_team_balance(selected_xi)
            
            # Calculate confidence score
            confidence_score = self._calculate_confidence_score(selected_xi_data)
            
            return TeamSelectionResponse(
                selected_xi=selected_xi,
                bench_players=bench_players,
                team_balance=team_balance,
                confidence_score=confidence_score,
                model_used="TeamOptimizer_v1"
            )
            
        except Exception as e:
            # Fallback to simple selection
            return await self._simple_team_selection(
                team_name, opponent_team, available_players, match_type
            )
    
    async def _calculate_player_score(
        self, 
        player: Any, 
        opponent: Any, 
        match_type: str
    ) -> Dict[str, float]:
        """Calculate player score for selection"""
        
        # Base scores
        batting_score = 0.0
        bowling_score = 0.0
        form_score = 0.0
        
        # Calculate batting score
        if hasattr(player, 'batting_avg'):
            batting_score += player.batting_avg / 50 * 0.4
        
        if hasattr(player, 'strike_rate'):
            batting_score += min(player.strike_rate / 200, 1) * 0.4
        
        if hasattr(player, 'recent_runs'):
            recent_form = min(player.recent_runs / 200, 1) if player.recent_runs else 0
            batting_score += recent_form * 0.2
        
        # Calculate bowling score
        if hasattr(player, 'bowling_avg'):
            bowling_avg_score = max(0, 1 - (player.bowling_avg / 50))
            bowling_score += bowling_avg_score * 0.4
        
        if hasattr(player, 'economy'):
            economy_score = max(0, 1 - (player.economy / 12))
            bowling_score += economy_score * 0.4
        
        if hasattr(player, 'recent_wickets'):
            recent_wickets = min(player.recent_wickets / 10, 1) if player.recent_wickets else 0
            bowling_score += recent_wickets * 0.2
        
        # Calculate form score (recent performance)
        form_score = (batting_score * 0.5 + bowling_score * 0.5) * 1.2
        
        # Opponent-specific adjustments
        opponent_factor = 1.0
        if hasattr(player, 'vs_team_stats'):
            vs_opponent = player.vs_team_stats.get(opponent.name, {})
            if vs_opponent:
                opponent_factor = 1.1 if vs_opponent.get('advantage', False) else 0.9
        
        total_score = (batting_score + bowling_score + form_score) * opponent_factor
        
        return {
            'batting': batting_score,
            'bowling': bowling_score,
            'form': form_score,
            'total': total_score,
            'opponent_factor': opponent_factor
        }
    
    def _generate_selection_reason(self, player: Any, score: Dict[str, float]) -> str:
        """Generate selection reason for player"""
        
        reasons = []
        
        if score['batting'] > 0.7:
            reasons.append("excellent batting form")
        elif score['batting'] > 0.5:
            reasons.append("good batting performance")
        
        if score['bowling'] > 0.7:
            reasons.append("exceptional bowling skills")
        elif score['bowling'] > 0.5:
            reasons.append("reliable bowling option")
        
        if score['form'] > 0.8:
            reasons.append("outstanding recent form")
        
        if score['opponent_factor'] > 1.0:
            reasons.append("strong record against this opponent")
        
        if not reasons:
            reasons.append("balanced overall performance")
        
        return f"{player.name} selected due to {', '.join(reasons)}."
    
    def _calculate_team_balance(self, selected_xi: List[PlayerSelection]) -> Dict[str, int]:
        """Calculate team composition balance"""
        
        roles_count = {}
        for player in selected_xi:
            role = player.role
            roles_count[role] = roles_count.get(role, 0) + 1
        
        # Ensure all roles are represented
        all_roles = ['Batsman', 'Bowler', 'All-rounder', 'Wicket-keeper']
        for role in all_roles:
            if role not in roles_count:
                roles_count[role] = 0
        
        return roles_count
    
    def _calculate_confidence_score(self, selected_data: List[Dict]) -> float:
        """Calculate confidence score for team selection"""
        
        if not selected_data:
            return 0.0
        
        total_scores = [item['score']['total'] for item in selected_data]
        avg_score = np.mean(total_scores)
        
        # Convert to 0-1 scale
        confidence = min(avg_score, 1.0)
        
        # Adjust based on team balance
        if len(selected_data) >= 11:
            confidence *= 1.1
        
        return round(confidence, 2)
    
    async def _simple_team_selection(
        self,
        team_name: str,
        opponent_team: str,
        available_players: List[str],
        match_type: str
    ) -> TeamSelectionResponse:
        """Simple fallback team selection"""
        
        selected_xi = []
        bench_players = []
        
        # Simple role assignment
        roles = ['Batsman', 'Bowler', 'All-rounder', 'Wicket-keeper']
        
        for i, player_name in enumerate(available_players[:11]):
            role = roles[i % len(roles)]
            selected_xi.append(PlayerSelection(
                player_name=player_name,
                role=role,
                selection_score=0.7 + (i * 0.02),
                batting_score=0.6 + (i * 0.02),
                bowling_score=0.5 + (i * 0.02),
                form_score=0.65 + (i * 0.02),
                reason=f"Selected as {role.lower()} based on availability"
            ))
        
        for i, player_name in enumerate(available_players[11:15]):
            role = roles[i % len(roles)]
            bench_players.append(PlayerSelection(
                player_name=player_name,
                role=role,
                selection_score=0.5 + (i * 0.02),
                batting_score=0.4 + (i * 0.02),
                bowling_score=0.4 + (i * 0.02),
                form_score=0.45 + (i * 0.02),
                reason=f"Bench option for {role.lower()} position"
            ))
        
        team_balance = {
            'Batsman': 5,
            'Bowler': 4,
            'All-rounder': 1,
            'Wicket-keeper': 1
        }
        
        return TeamSelectionResponse(
            selected_xi=selected_xi,
            bench_players=bench_players,
            team_balance=team_balance,
            confidence_score=0.75,
            model_used="SimpleSelection"
        )