from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Dict, Any, Optional
from datetime import datetime

from app.db.database import get_db
from app.schemas.manager import (
    TeamSelectionRequest, TeamSelectionResponse, PlayerSelection,
    PlayerRecommendationRequest, PlayerRecommendationResponse, TransferRecommendation
)
from app.services.team_selection import TeamSelectionService
from app.services.transfer_reco import TransferRecommendationService
from app.db.repositories import PlayerRepository, TeamRepository, PredictionHistoryRepository
from app.core.security import get_current_user, require_role
from app.core.cache import get_cache, cache_result

router = APIRouter()

@router.post("/team-selection", response_model=TeamSelectionResponse)
async def team_selection(
    request: TeamSelectionRequest,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(require_role("manager")),
    db: AsyncSession = Depends(get_db)
):
    """
    Get optimal team selection for a match.
    
    - **team_name**: Your team name
    - **opponent_team**: Opponent team name  
    - **available_players**: List of available players
    - **match_type**: T20 or ODI
    """
    
    # Validate team access
    if current_user.get("team") != request.team_name:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only select teams for your own team"
        )
    
    try:
        # Initialize repositories
        player_repo = PlayerRepository(db)
        team_repo = TeamRepository(db)
        
        # Initialize service
        team_service = TeamSelectionService(player_repo, team_repo)
        
        # Get team selection
        result = await team_service.select_optimal_team(
            team_name=request.team_name,
            opponent_team=request.opponent_team,
            available_players=request.available_players,
            match_type=request.match_type
        )
        
        # Save prediction in background
        background_tasks.add_task(
            save_prediction_history,
            db=db,
            user_id=current_user.get("id"),
            prediction_type="team_selection",
            input_data=request.model_dump(),
            output_data=result.model_dump(),
            confidence_score=result.confidence_score,
            model_used=result.model_used
        )
        
        return result
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Team selection failed: {str(e)}"
        )

@router.post("/player-recommendations", response_model=PlayerRecommendationResponse)
async def player_recommendations(
    request: PlayerRecommendationRequest,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(require_role("manager")),
    db: AsyncSession = Depends(get_db)
):
    """
    Get player transfer recommendations.
    
    - **team_name**: Your team name
    - **strength_type**: batting, bowling, or neutral
    - **budget**: Optional budget constraint
    """
    
    # Validate team access
    if current_user.get("team") != request.team_name:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only get recommendations for your own team"
        )
    
    try:
        # Initialize repositories
        player_repo = PlayerRepository(db)
        team_repo = TeamRepository(db)
        
        # Initialize service
        transfer_service = TransferRecommendationService(player_repo, team_repo)
        
        # Get transfer recommendations
        result = await transfer_service.get_transfer_recommendations(request)
        
        # Save prediction in background
        background_tasks.add_task(
            save_prediction_history,
            db=db,
            user_id=current_user.get("id"),
            prediction_type="transfer_recommendation",
            input_data=request.model_dump(),
            output_data=result.model_dump(),
            confidence_score=result.confidence_score,
            model_used=result.model_used
        )
        
        return result
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Transfer recommendations failed: {str(e)}"
        )

@router.get("/team-analytics/{team_name}")
async def get_team_analytics(
    team_name: str,
    season: Optional[str] = None,
    current_user: dict = Depends(require_role("manager")),
    db: AsyncSession = Depends(get_db)
):
    """Get detailed analytics for a team"""
    
    # Validate team access
    if current_user.get("team") != team_name:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only view analytics for your own team"
        )
    
    try:
        team_repo = TeamRepository(db)
        player_repo = PlayerRepository(db)
        
        # Get team data
        team = await team_repo.get_by_name(team_name)
        if not team:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Team not found"
            )
        
        # Get team players
        players = await player_repo.get_by_team(team_name)
        
        # Calculate team stats
        team_stats = await calculate_team_stats(players, season)
        
        # Get recent performance
        recent_performance = await get_recent_team_performance(team_name, season, db)
        
        # Get strengths and weaknesses
        strengths = await analyze_team_strengths(players)
        weaknesses = await analyze_team_weaknesses(players)
        
        return {
            "team_name": team_name,
            "season": season or "All Time",
            "total_players": len(players),
            "team_stats": team_stats,
            "recent_performance": recent_performance,
            "strengths": strengths,
            "weaknesses": weaknesses,
            "recommendations": generate_team_recommendations(strengths, weaknesses)
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get team analytics: {str(e)}"
        )

@router.get("/player-stats/{player_name}")
async def get_player_stats(
    player_name: str,
    team_name: str,
    season: Optional[str] = None,
    current_user: dict = Depends(require_role("manager")),
    db: AsyncSession = Depends(get_db)
):
    """Get detailed stats for a player"""
    
    # Validate team access
    if current_user.get("team") != team_name:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only view stats for players in your team"
        )
    
    try:
        player_repo = PlayerRepository(db)
        
        # Get player
        player = await player_repo.get_by_name_and_team(player_name, team_name)
        if not player:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Player not found in your team"
            )
        
        # Calculate player metrics
        player_metrics = await calculate_player_metrics(player, season, db)
        
        # Get performance trends
        performance_trends = await get_performance_trends(player_name, season, db)
        
        # Get comparison with team average
        team_avg = await get_team_average_metrics(team_name, season, db)
        
        return {
            "player_name": player_name,
            "team": team_name,
            "season": season or "All Time",
            "basic_info": {
                "role": player.role,
                "batting_style": player.batting_style,
                "bowling_style": player.bowling_style
            },
            "stats": player_metrics,
            "performance_trends": performance_trends,
            "comparison_with_team": {
                "batting_avg": {
                    "player": player_metrics.get("batting_avg", 0),
                    "team_avg": team_avg.get("batting_avg", 0),
                    "difference": player_metrics.get("batting_avg", 0) - team_avg.get("batting_avg", 0)
                },
                "strike_rate": {
                    "player": player_metrics.get("strike_rate", 0),
                    "team_avg": team_avg.get("strike_rate", 0),
                    "difference": player_metrics.get("strike_rate", 0) - team_avg.get("strike_rate", 0)
                }
            },
            "recommendations": generate_player_recommendations(player_metrics, team_avg)
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get player stats: {str(e)}"
        )

@router.post("/save-team-composition")
async def save_team_composition(
    team_name: str,
    players: List[str],
    composition_name: str,
    current_user: dict = Depends(require_role("manager")),
    db: AsyncSession = Depends(get_db)
):
    """Save a team composition for future reference"""
    
    # Validate team access
    if current_user.get("team") != team_name:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only save compositions for your own team"
        )
    
    try:
        # In production, this would save to a database table
        # For now, return success
        return {
            "message": f"Team composition '{composition_name}' saved successfully",
            "team_name": team_name,
            "player_count": len(players),
            "composition_name": composition_name,
            "saved_at": datetime.now().isoformat()
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to save team composition: {str(e)}"
        )

# Helper functions
async def save_prediction_history(
    db: AsyncSession,
    user_id: str,
    prediction_type: str,
    input_data: Dict[str, Any],
    output_data: Dict[str, Any],
    confidence_score: float,
    model_used: str
):
    """Save prediction history in background"""
    try:
        from app.db.models import PredictionHistory
        import uuid
        
        prediction = PredictionHistory(
            id=uuid.uuid4(),
            user_id=user_id,
            prediction_type=prediction_type,
            input_data=input_data,
            output_data=output_data,
            confidence_score=confidence_score,
            model_used=model_used,
            created_at=datetime.utcnow()
        )
        
        db.add(prediction)
        await db.commit()
    except Exception as e:
        print(f"Failed to save prediction history: {e}")

async def calculate_team_stats(players: List, season: Optional[str] = None) -> Dict[str, Any]:
    """Calculate team statistics"""
    
    if not players:
        return {}
    
    total_batting_avg = 0
    total_strike_rate = 0
    total_bowling_avg = 0
    total_economy = 0
    count = 0
    
    for player in players:
        if hasattr(player, 'batting_avg') and player.batting_avg > 0:
            total_batting_avg += player.batting_avg
            total_strike_rate += player.strike_rate if hasattr(player, 'strike_rate') else 0
            count += 1
        
        if hasattr(player, 'bowling_avg') and player.bowling_avg > 0:
            total_bowling_avg += player.bowling_avg
            total_economy += player.economy if hasattr(player, 'economy') else 0
    
    batting_count = sum(1 for p in players if hasattr(p, 'batting_avg') and p.batting_avg > 0)
    bowling_count = sum(1 for p in players if hasattr(p, 'bowling_avg') and p.bowling_avg > 0)
    
    return {
        "batting_average": round(total_batting_avg / batting_count, 2) if batting_count > 0 else 0,
        "strike_rate": round(total_strike_rate / batting_count, 2) if batting_count > 0 else 0,
        "bowling_average": round(total_bowling_avg / bowling_count, 2) if bowling_count > 0 else 0,
        "economy_rate": round(total_economy / bowling_count, 2) if bowling_count > 0 else 0,
        "player_count": len(players),
        "batting_count": batting_count,
        "bowling_count": bowling_count
    }

async def get_recent_team_performance(team_name: str, season: Optional[str], db: AsyncSession) -> List[Dict]:
    """Get recent team performance"""
    # This would query match data from database
    # For now, return mock data
    return [
        {"date": "2024-01-15", "opponent": "CSK", "result": "Win", "score": "180/5 vs 175/8"},
        {"date": "2024-01-10", "opponent": "MI", "result": "Loss", "score": "165/9 vs 168/4"},
        {"date": "2024-01-05", "opponent": "RCB", "result": "Win", "score": "190/3 vs 185/7"}
    ]

async def analyze_team_strengths(players: List) -> List[str]:
    """Analyze team strengths"""
    strengths = []
    
    # Calculate batting strength
    batting_players = [p for p in players if hasattr(p, 'role') and p.role in ['Batsman', 'All-rounder']]
    if len(batting_players) >= 6:
        strengths.append("Strong batting lineup with good depth")
    
    # Calculate bowling strength
    bowling_players = [p for p in players if hasattr(p, 'role') and p.role in ['Bowler', 'All-rounder']]
    if len(bowling_players) >= 5:
        strengths.append("Multiple bowling options with variety")
    
    # Check for experienced players
    experienced = sum(1 for p in players if hasattr(p, 'matches') and p.matches > 50)
    if experienced >= 3:
        strengths.append("Good mix of experienced players")
    
    return strengths if strengths else ["Balanced team with no outstanding weaknesses"]

async def analyze_team_weaknesses(players: List) -> List[str]:
    """Analyze team weaknesses"""
    weaknesses = []
    
    # Check for wicket-keeper
    wk_count = sum(1 for p in players if hasattr(p, 'role') and p.role == 'Wicket-keeper')
    if wk_count == 0:
        weaknesses.append("No dedicated wicket-keeper")
    elif wk_count == 1:
        weaknesses.append("Only one wicket-keeper, no backup")
    
    # Check for death bowling
    death_bowlers = sum(1 for p in players if hasattr(p, 'economy') and p.economy < 8.5)
    if death_bowlers < 2:
        weaknesses.append("Limited death bowling options")
    
    # Check for powerplay hitters
    powerplay_hitters = sum(1 for p in players if hasattr(p, 'strike_rate') and p.strike_rate > 140)
    if powerplay_hitters < 2:
        weaknesses.append("Limited powerplay hitting ability")
    
    return weaknesses if weaknesses else ["No major weaknesses identified"]

def generate_team_recommendations(strengths: List[str], weaknesses: List[str]) -> List[str]:
    """Generate team recommendations"""
    recommendations = []
    
    if "No dedicated wicket-keeper" in weaknesses:
        recommendations.append("Consider acquiring a wicket-keeper in next transfer window")
    
    if "Limited death bowling options" in weaknesses:
        recommendations.append("Develop death bowling specialists or look for experienced death bowlers")
    
    if "Limited powerplay hitting ability" in weaknesses:
        recommendations.append("Train existing batsmen on powerplay hitting or look for aggressive openers")
    
    if not recommendations:
        recommendations.append("Maintain current squad and focus on player development")
    
    return recommendations

async def calculate_player_metrics(player, season: Optional[str], db: AsyncSession) -> Dict[str, Any]:
    """Calculate detailed player metrics"""
    
    metrics = {
        "matches": player.matches if hasattr(player, 'matches') else 0,
        "runs": player.runs if hasattr(player, 'runs') else 0,
        "batting_avg": player.batting_avg if hasattr(player, 'batting_avg') else 0,
        "strike_rate": player.strike_rate if hasattr(player, 'strike_rate') else 0,
        "wickets": player.wickets if hasattr(player, 'wickets') else 0,
        "bowling_avg": player.bowling_avg if hasattr(player, 'bowling_avg') else 0,
        "economy": player.economy if hasattr(player, 'economy') else 0,
        "centuries": player.centuries if hasattr(player, 'centuries') else 0,
        "half_centuries": player.half_centuries if hasattr(player, 'half_centuries') else 0,
        "best_bowling": player.best_bowling if hasattr(player, 'best_bowling') else "N/A"
    }
    
    # Calculate consistency
    if player.matches > 0:
        consistency = min(100, (player.runs / player.matches) * 10) if player.runs > 0 else 0
        metrics["consistency_score"] = round(consistency, 2)
    
    # Calculate impact score
    impact = (
        (player.batting_avg / 50 * 0.3 if player.batting_avg > 0 else 0) +
        (player.strike_rate / 200 * 0.2 if player.strike_rate > 0 else 0) +
        ((1 - player.bowling_avg / 50) * 0.3 if player.bowling_avg > 0 else 0) +
        ((1 - player.economy / 12) * 0.2 if player.economy > 0 else 0)
    )
    metrics["impact_score"] = round(impact * 100, 2)
    
    return metrics

async def get_performance_trends(player_name: str, season: Optional[str], db: AsyncSession) -> List[Dict]:
    """Get player performance trends"""
    # This would query match-by-match performance
    # For now, return mock data
    return [
        {"match": 1, "runs": 45, "wickets": 1, "score": 65},
        {"match": 2, "runs": 28, "wickets": 2, "score": 72},
        {"match": 3, "runs": 62, "wickets": 0, "score": 58},
        {"match": 4, "runs": 35, "wickets": 1, "score": 68},
        {"match": 5, "runs": 51, "wickets": 3, "score": 85}
    ]

async def get_team_average_metrics(team_name: str, season: Optional[str], db: AsyncSession) -> Dict[str, float]:
    """Get team average metrics"""
    # This would calculate team averages from database
    # For now, return mock data
    return {
        "batting_avg": 32.5,
        "strike_rate": 135.2,
        "bowling_avg": 28.7,
        "economy": 8.3
    }

def generate_player_recommendations(player_metrics: Dict, team_avg: Dict) -> List[str]:
    """Generate player-specific recommendations"""
    recommendations = []
    
    if player_metrics.get("batting_avg", 0) < team_avg.get("batting_avg", 0):
        recommendations.append("Work on batting consistency and shot selection")
    
    if player_metrics.get("strike_rate", 0) < 130:
        recommendations.append("Improve strike rate through power-hitting practice")
    
    if player_metrics.get("bowling_avg", 0) > 30:
        recommendations.append("Focus on wicket-taking ability and variations")
    
    if player_metrics.get("economy", 0) > 9:
        recommendations.append("Work on economy rate through line and length control")
    
    if not recommendations:
        recommendations.append("Maintain current performance level")
    
    return recommendations