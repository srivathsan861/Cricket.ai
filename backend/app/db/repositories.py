from typing import Optional, List, Dict, Any, Generic, TypeVar, Type
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import update, delete, and_, or_, func, desc, asc
from sqlalchemy.orm import selectinload, joinedload
import logging

from app.db.models import Base, User, Player, Team, Match, PredictionHistory, MLModel

logger = logging.getLogger(__name__)

ModelType = TypeVar("ModelType", bound=Base)

class BaseRepository(Generic[ModelType]):
    """Base repository class with common CRUD operations"""
    
    def __init__(self, model: Type[ModelType], session: AsyncSession):
        self.model = model
        self.session = session
    
    async def create(self, **kwargs) -> ModelType:
        """Create a new record"""
        try:
            instance = self.model(**kwargs)
            self.session.add(instance)
            await self.session.commit()
            await self.session.refresh(instance)
            return instance
        except Exception as e:
            await self.session.rollback()
            logger.error(f"Error creating {self.model.__name__}: {e}")
            raise
    
    async def get(self, id: UUID) -> Optional[ModelType]:
        """Get record by ID"""
        try:
            result = await self.session.execute(
                select(self.model).where(self.model.id == id)
            )
            return result.scalar_one_or_none()
        except Exception as e:
            logger.error(f"Error getting {self.model.__name__} by id: {e}")
            return None
    
    async def get_multi(
        self, 
        skip: int = 0, 
        limit: int = 100,
        **filters
    ) -> List[ModelType]:
        """Get multiple records with filters"""
        try:
            query = select(self.model)
            
            # Apply filters
            for key, value in filters.items():
                if hasattr(self.model, key):
                    if isinstance(value, list):
                        query = query.where(getattr(self.model, key).in_(value))
                    else:
                        query = query.where(getattr(self.model, key) == value)
            
            query = query.offset(skip).limit(limit)
            result = await self.session.execute(query)
            return result.scalars().all()
        except Exception as e:
            logger.error(f"Error getting multiple {self.model.__name__}: {e}")
            return []
    
    async def update(self, id: UUID, **kwargs) -> Optional[ModelType]:
        """Update record by ID"""
        try:
            instance = await self.get(id)
            if instance:
                for key, value in kwargs.items():
                    setattr(instance, key, value)
                await self.session.commit()
                await self.session.refresh(instance)
            return instance
        except Exception as e:
            await self.session.rollback()
            logger.error(f"Error updating {self.model.__name__}: {e}")
            return None
    
    async def delete(self, id: UUID) -> bool:
        """Delete record by ID"""
        try:
            instance = await self.get(id)
            if instance:
                await self.session.delete(instance)
                await self.session.commit()
                return True
            return False
        except Exception as e:
            await self.session.rollback()
            logger.error(f"Error deleting {self.model.__name__}: {e}")
            return False
    
    async def count(self, **filters) -> int:
        """Count records with filters"""
        try:
            query = select(func.count()).select_from(self.model)
            
            # Apply filters
            for key, value in filters.items():
                if hasattr(self.model, key):
                    query = query.where(getattr(self.model, key) == value)
            
            result = await self.session.execute(query)
            return result.scalar() or 0
        except Exception as e:
            logger.error(f"Error counting {self.model.__name__}: {e}")
            return 0
    
    async def exists(self, **filters) -> bool:
        """Check if record exists with filters"""
        return await self.count(**filters) > 0

class UserRepository(BaseRepository[User]):
    """User repository with user-specific queries"""
    
    async def get_by_email(self, email: str) -> Optional[User]:
        """Get user by email"""
        try:
            result = await self.session.execute(
                select(User).where(User.email == email)
            )
            return result.scalar_one_or_none()
        except Exception as e:
            logger.error(f"Error getting user by email: {e}")
            return None
    
    async def get_by_role(self, role: str) -> List[User]:
        """Get users by role"""
        return await self.get_multi(role=role)
    
    async def get_by_team(self, team_name: str) -> List[User]:
        """Get users by team"""
        return await self.get_multi(team=team_name)
    
    async def search_users(
        self, 
        name: Optional[str] = None,
        email: Optional[str] = None,
        role: Optional[str] = None,
        team: Optional[str] = None,
        skip: int = 0,
        limit: int = 100
    ) -> List[User]:
        """Search users with multiple criteria"""
        try:
            query = select(User)
            
            if name:
                query = query.where(User.name.ilike(f"%{name}%"))
            if email:
                query = query.where(User.email.ilike(f"%{email}%"))
            if role:
                query = query.where(User.role == role)
            if team:
                query = query.where(User.team == team)
            
            query = query.offset(skip).limit(limit)
            result = await self.session.execute(query)
            return result.scalars().all()
        except Exception as e:
            logger.error(f"Error searching users: {e}")
            return []
    
    async def update_last_login(self, user_id: UUID) -> bool:
        """Update user's last login timestamp"""
        try:
            from datetime import datetime
            await self.session.execute(
                update(User)
                .where(User.id == user_id)
                .values(last_login=datetime.utcnow())
            )
            await self.session.commit()
            return True
        except Exception as e:
            await self.session.rollback()
            logger.error(f"Error updating last login: {e}")
            return False

class PlayerRepository(BaseRepository[Player]):
    """Player repository with player-specific queries"""
    
    async def get_by_name(self, name: str) -> Optional[Player]:
        """Get player by name"""
        try:
            result = await self.session.execute(
                select(Player).where(Player.name == name)
            )
            return result.scalar_one_or_none()
        except Exception as e:
            logger.error(f"Error getting player by name: {e}")
            return None
    
    async def get_by_name_and_team(self, name: str, team: str) -> Optional[Player]:
        """Get player by name and team"""
        try:
            result = await self.session.execute(
                select(Player).where(
                    and_(Player.name == name, Player.team == team)
                )
            )
            return result.scalar_one_or_none()
        except Exception as e:
            logger.error(f"Error getting player by name and team: {e}")
            return None
    
    async def get_by_team(self, team: str) -> List[Player]:
        """Get players by team"""
        return await self.get_multi(team=team)
    
    async def get_by_role(self, role: str) -> List[Player]:
        """Get players by role"""
        return await self.get_multi(role=role)
    
    async def get_active_players(self, team: Optional[str] = None) -> List[Player]:
        """Get active players"""
        try:
            query = select(Player).where(Player.is_active == True)
            
            if team:
                query = query.where(Player.team == team)
            
            result = await self.session.execute(query)
            return result.scalars().all()
        except Exception as e:
            logger.error(f"Error getting active players: {e}")
            return []
    
    async def get_all_active_players(self) -> List[Player]:
        """Get all active players across all teams"""
        return await self.get_active_players()
    
    async def search_players(
        self,
        name: Optional[str] = None,
        team: Optional[str] = None,
        role: Optional[str] = None,
        min_batting_avg: Optional[float] = None,
        min_strike_rate: Optional[float] = None,
        max_bowling_avg: Optional[float] = None,
        max_economy: Optional[float] = None,
        skip: int = 0,
        limit: int = 100
    ) -> List[Player]:
        """Search players with advanced filters"""
        try:
            query = select(Player).where(Player.is_active == True)
            
            if name:
                query = query.where(Player.name.ilike(f"%{name}%"))
            if team:
                query = query.where(Player.team == team)
            if role:
                query = query.where(Player.role == role)
            if min_batting_avg:
                query = query.where(Player.batting_avg >= min_batting_avg)
            if min_strike_rate:
                query = query.where(Player.strike_rate >= min_strike_rate)
            if max_bowling_avg:
                query = query.where(Player.bowling_avg <= max_bowling_avg)
            if max_economy:
                query = query.where(Player.economy <= max_economy)
            
            # Order by batting average (highest first)
            query = query.order_by(desc(Player.batting_avg))
            query = query.offset(skip).limit(limit)
            
            result = await self.session.execute(query)
            return result.scalars().all()
        except Exception as e:
            logger.error(f"Error searching players: {e}")
            return []
    
    async def get_top_batsmen(
        self, 
        limit: int = 10, 
        team: Optional[str] = None
    ) -> List[Player]:
        """Get top batsmen by batting average"""
        try:
            query = select(Player).where(
                and_(
                    Player.is_active == True,
                    Player.batting_avg > 0,
                    Player.role.in_(['Batsman', 'All-rounder'])
                )
            )
            
            if team:
                query = query.where(Player.team == team)
            
            query = query.order_by(desc(Player.batting_avg)).limit(limit)
            result = await self.session.execute(query)
            return result.scalars().all()
        except Exception as e:
            logger.error(f"Error getting top batsmen: {e}")
            return []
    
    async def get_top_bowlers(
        self, 
        limit: int = 10, 
        team: Optional[str] = None
    ) -> List[Player]:
        """Get top bowlers by bowling average (lower is better)"""
        try:
            query = select(Player).where(
                and_(
                    Player.is_active == True,
                    Player.bowling_avg > 0,
                    Player.role.in_(['Bowler', 'All-rounder'])
                )
            )
            
            if team:
                query = query.where(Player.team == team)
            
            query = query.order_by(asc(Player.bowling_avg)).limit(limit)
            result = await self.session.execute(query)
            return result.scalars().all()
        except Exception as e:
            logger.error(f"Error getting top bowlers: {e}")
            return []
    
    async def get_players_by_form(
        self, 
        days: int = 30, 
        limit: int = 20
    ) -> List[Player]:
        """Get players sorted by recent form"""
        # This would need actual match data
        # For now, return all active players
        return await self.get_active_players()

class TeamRepository(BaseRepository[Team]):
    """Team repository with team-specific queries"""
    
    async def get_by_name(self, name: str) -> Optional[Team]:
        """Get team by name"""
        try:
            result = await self.session.execute(
                select(Team).where(Team.name == name)
            )
            return result.scalar_one_or_none()
        except Exception as e:
            logger.error(f"Error getting team by name: {e}")
            return None
    
    async def get_by_short_code(self, short_code: str) -> Optional[Team]:
        """Get team by short code"""
        try:
            result = await self.session.execute(
                select(Team).where(Team.short_code == short_code)
            )
            return result.scalar_one_or_none()
        except Exception as e:
            logger.error(f"Error getting team by short code: {e}")
            return None
    
    async def get_all_teams(self) -> List[Team]:
        """Get all teams"""
        return await self.get_multi()
    
    async def get_team_with_players(self, team_id: UUID) -> Optional[Team]:
        """Get team with its players"""
        try:
            result = await self.session.execute(
                select(Team)
                .options(selectinload(Team.players))
                .where(Team.id == team_id)
            )
            return result.scalar_one_or_none()
        except Exception as e:
            logger.error(f"Error getting team with players: {e}")
            return None
    
    async def get_team_stats(self, team_name: str) -> Dict[str, Any]:
        """Get comprehensive team statistics"""
        try:
            # Get team
            team = await self.get_by_name(team_name)
            if not team:
                return {}
            
            # Get team players
            from app.db.models import Player
            result = await self.session.execute(
                select(Player).where(Player.team == team_name)
            )
            players = result.scalars().all()
            
            # Calculate stats
            total_players = len(players)
            active_players = sum(1 for p in players if p.is_active)
            
            # Role distribution
            roles = {}
            for player in players:
                role = player.role or 'Unknown'
                roles[role] = roles.get(role, 0) + 1
            
            # Batting stats
            batsmen = [p for p in players if p.batting_avg > 0]
            avg_batting_avg = sum(p.batting_avg for p in batsmen) / len(batsmen) if batsmen else 0
            avg_strike_rate = sum(p.strike_rate for p in batsmen) / len(batsmen) if batsmen else 0
            
            # Bowling stats
            bowlers = [p for p in players if p.bowling_avg > 0]
            avg_bowling_avg = sum(p.bowling_avg for p in bowlers) / len(bowlers) if bowlers else 0
            avg_economy = sum(p.economy for p in bowlers) / len(bowlers) if bowlers else 0
            
            return {
                "team_name": team_name,
                "total_players": total_players,
                "active_players": active_players,
                "role_distribution": roles,
                "batting_stats": {
                    "average_batting_avg": round(avg_batting_avg, 2),
                    "average_strike_rate": round(avg_strike_rate, 2),
                    "total_batsmen": len(batsmen)
                },
                "bowling_stats": {
                    "average_bowling_avg": round(avg_bowling_avg, 2),
                    "average_economy": round(avg_economy, 2),
                    "total_bowlers": len(bowlers)
                },
                "established_year": team.established_year,
                "home_ground": team.home_ground
            }
        except Exception as e:
            logger.error(f"Error getting team stats: {e}")
            return {}
    
    async def search_teams(
        self,
        name: Optional[str] = None,
        country: Optional[str] = None,
        skip: int = 0,
        limit: int = 100
    ) -> List[Team]:
        """Search teams with filters"""
        try:
            query = select(Team)
            
            if name:
                query = query.where(Team.name.ilike(f"%{name}%"))
            if country:
                query = query.where(Team.country == country)
            
            query = query.offset(skip).limit(limit)
            result = await self.session.execute(query)
            return result.scalars().all()
        except Exception as e:
            logger.error(f"Error searching teams: {e}")
            return []

class MatchRepository(BaseRepository[Match]):
    """Match repository with match-specific queries"""
    
    async def get_by_match_id(self, match_id: str) -> Optional[Match]:
        """Get match by match_id"""
        try:
            result = await self.session.execute(
                select(Match).where(Match.match_id == match_id)
            )
            return result.scalar_one_or_none()
        except Exception as e:
            logger.error(f"Error getting match by match_id: {e}")
            return None
    
    async def get_by_team(self, team_name: str, season: Optional[str] = None) -> List[Match]:
        """Get matches involving a team"""
        try:
            query = select(Match).where(
                or_(Match.team1 == team_name, Match.team2 == team_name)
            )
            
            if season:
                query = query.where(Match.season == season)
            
            query = query.order_by(desc(Match.match_date))
            result = await self.session.execute(query)
            return result.scalars().all()
        except Exception as e:
            logger.error(f"Error getting matches by team: {e}")
            return []
    
    async def get_by_season(self, season: str) -> List[Match]:
        """Get matches by season"""
        return await self.get_multi(season=season)
    
    async def get_head_to_head(
        self, 
        team1: str, 
        team2: str, 
        season: Optional[str] = None
    ) -> Dict[str, Any]:
        """Get head-to-head statistics between two teams"""
        try:
            query = select(Match).where(
                or_(
                    and_(Match.team1 == team1, Match.team2 == team2),
                    and_(Match.team1 == team2, Match.team2 == team1)
                )
            )
            
            if season:
                query = query.where(Match.season == season)
            
            query = query.order_by(desc(Match.match_date))
            result = await self.session.execute(query)
            matches = result.scalars().all()
            
            # Calculate statistics
            team1_wins = 0
            team2_wins = 0
            draws = 0
            
            for match in matches:
                if match.winner == team1:
                    team1_wins += 1
                elif match.winner == team2:
                    team2_wins += 1
                else:
                    draws += 1
            
            # Recent matches (last 5)
            recent_matches = matches[:5]
            
            return {
                "team1": team1,
                "team2": team2,
                "total_matches": len(matches),
                "team1_wins": team1_wins,
                "team2_wins": team2_wins,
                "draws": draws,
                "team1_win_percentage": round(team1_wins / len(matches) * 100, 2) if matches else 0,
                "team2_win_percentage": round(team2_wins / len(matches) * 100, 2) if matches else 0,
                "recent_matches": [
                    {
                        "date": match.match_date,
                        "winner": match.winner,
                        "venue": match.venue,
                        "player_of_match": match.player_of_match
                    }
                    for match in recent_matches
                ]
            }
        except Exception as e:
            logger.error(f"Error getting head-to-head stats: {e}")
            return {}
    
    async def get_venue_stats(
        self, 
        venue: str, 
        team: Optional[str] = None
    ) -> Dict[str, Any]:
        """Get statistics for a venue"""
        try:
            query = select(Match).where(Match.venue == venue)
            
            if team:
                query = query.where(
                    or_(Match.team1 == team, Match.team2 == team)
                )
            
            result = await self.session.execute(query)
            matches = result.scalars().all()
            
            if not matches:
                return {}
            
            # Calculate stats
            total_matches = len(matches)
            
            if team:
                team_wins = sum(1 for m in matches if m.winner == team)
                win_percentage = round(team_wins / total_matches * 100, 2)
            else:
                team_wins = None
                win_percentage = None
            
            # Most frequent winner
            winners = {}
            for match in matches:
                if match.winner:
                    winners[match.winner] = winners.get(match.winner, 0) + 1
            
            most_frequent_winner = max(winners.items(), key=lambda x: x[1])[0] if winners else None
            
            return {
                "venue": venue,
                "total_matches": total_matches,
                "team_wins": team_wins,
                "win_percentage": win_percentage,
                "most_frequent_winner": most_frequent_winner,
                "recent_matches": [
                    {
                        "date": match.match_date,
                        "teams": f"{match.team1} vs {match.team2}",
                        "winner": match.winner,
                        "toss_winner": match.toss_winner
                    }
                    for match in matches[:5]
                ]
            }
        except Exception as e:
            logger.error(f"Error getting venue stats: {e}")
            return {}

class PredictionHistoryRepository(BaseRepository[PredictionHistory]):
    """Prediction history repository"""
    
    async def get_by_user(
        self, 
        user_id: UUID, 
        prediction_type: Optional[str] = None,
        skip: int = 0, 
        limit: int = 100
    ) -> List[PredictionHistory]:
        """Get predictions by user"""
        try:
            query = select(PredictionHistory).where(
                PredictionHistory.user_id == user_id
            )
            
            if prediction_type:
                query = query.where(PredictionHistory.prediction_type == prediction_type)
            
            query = query.order_by(desc(PredictionHistory.created_at))
            query = query.offset(skip).limit(limit)
            
            result = await self.session.execute(query)
            return result.scalars().all()
        except Exception as e:
            logger.error(f"Error getting predictions by user: {e}")
            return []
    
    async def get_recent_predictions(
        self, 
        days: int = 7, 
        limit: int = 50
    ) -> List[PredictionHistory]:
        """Get recent predictions"""
        try:
            from datetime import datetime, timedelta
            from sqlalchemy import text
            
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            
            query = select(PredictionHistory).where(
                PredictionHistory.created_at >= cutoff_date
            ).order_by(desc(PredictionHistory.created_at)).limit(limit)
            
            result = await self.session.execute(query)
            return result.scalars().all()
        except Exception as e:
            logger.error(f"Error getting recent predictions: {e}")
            return []
    
    async def get_aggregated_stats(
        self, 
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """Get aggregated prediction statistics"""
        try:
            from sqlalchemy import func
            
            query = select(
                PredictionHistory.prediction_type,
                func.count().label("count"),
                func.avg(PredictionHistory.confidence_score).label("avg_confidence"),
                func.min(PredictionHistory.created_at).label("first_prediction"),
                func.max(PredictionHistory.created_at).label("last_prediction")
            ).group_by(PredictionHistory.prediction_type)
            
            if start_date:
                query = query.where(PredictionHistory.created_at >= start_date)
            if end_date:
                query = query.where(PredictionHistory.created_at <= end_date)
            
            result = await self.session.execute(query)
            rows = result.all()
            
            stats = {}
            for row in rows:
                stats[row.prediction_type] = {
                    "count": row.count,
                    "avg_confidence": float(row.avg_confidence or 0),
                    "first_prediction": row.first_prediction,
                    "last_prediction": row.last_prediction
                }
            
            # Total stats
            total_predictions = sum(s["count"] for s in stats.values())
            overall_avg_confidence = sum(
                s["avg_confidence"] * s["count"] for s in stats.values()
            ) / total_predictions if total_predictions > 0 else 0
            
            return {
                "total_predictions": total_predictions,
                "overall_avg_confidence": round(overall_avg_confidence, 2),
                "by_type": stats
            }
        except Exception as e:
            logger.error(f"Error getting aggregated stats: {e}")
            return {}

class MLModelRepository(BaseRepository[MLModel]):
    """ML model repository"""
    
    async def get_by_name(self, name: str) -> Optional[MLModel]:
        """Get model by name"""
        try:
            result = await self.session.execute(
                select(MLModel).where(MLModel.name == name)
            )
            return result.scalar_one_or_none()
        except Exception as e:
            logger.error(f"Error getting model by name: {e}")
            return None
    
    async def get_active_model(self, task_type: str) -> Optional[MLModel]:
        """Get active model for task type"""
        try:
            result = await self.session.execute(
                select(MLModel).where(
                    and_(
                        MLModel.task_type == task_type,
                        MLModel.is_active == True
                    )
                ).order_by(desc(MLModel.deployed_at))
            )
            return result.scalar_one_or_none()
        except Exception as e:
            logger.error(f"Error getting active model: {e}")
            return None
    
    async def get_model_versions(self, name: str) -> List[MLModel]:
        """Get all versions of a model"""
        try:
            result = await self.session.execute(
                select(MLModel)
                .where(MLModel.name == name)
                .order_by(desc(MLModel.trained_at))
            )
            return result.scalars().all()
        except Exception as e:
            logger.error(f"Error getting model versions: {e}")
            return []
    
    async def get_latest_models(self, limit: int = 10) -> List[MLModel]:
        """Get latest trained models"""
        try:
            result = await self.session.execute(
                select(MLModel)
                .order_by(desc(MLModel.trained_at))
                .limit(limit)
            )
            return result.scalars().all()
        except Exception as e:
            logger.error(f"Error getting latest models: {e}")
            return []
    
    async def get_model_metrics(self, name: str, days: int = 30) -> Dict[str, Any]:
        """Get model performance metrics"""
        try:
            from datetime import datetime, timedelta
            
            model = await self.get_by_name(name)
            if not model:
                return {}
            
            # Get metrics from model record
            metrics = model.metrics or {}
            
            # Add additional info
            metrics_info = {
                "model_name": name,
                "version": model.version,
                "task_type": model.task_type,
                "is_active": model.is_active,
                "trained_at": model.trained_at,
                "deployed_at": model.deployed_at,
                "metrics": metrics,
                "hyperparameters": model.hyperparameters or {},
                "features_used": model.features_used or []
            }
            
            return metrics_info
        except Exception as e:
            logger.error(f"Error getting model metrics: {e}")
            return {}
    
    async def set_active_model(self, model_id: UUID) -> bool:
        """Set a model as active (deactivate others of same type)"""
        try:
            # Get the model
            model = await self.get(model_id)
            if not model:
                return False
            
            # Deactivate all models of same task type
            await self.session.execute(
                update(MLModel)
                .where(MLModel.task_type == model.task_type)
                .values(is_active=False)
            )
            
            # Activate this model
            from datetime import datetime
            model.is_active = True
            model.deployed_at = datetime.utcnow()
            
            await self.session.commit()
            return True
        except Exception as e:
            await self.session.rollback()
            logger.error(f"Error setting active model: {e}")
            return False