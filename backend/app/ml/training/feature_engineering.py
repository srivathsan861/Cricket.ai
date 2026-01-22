import pandas as pd
import numpy as np
from typing import Tuple, List, Dict, Any, Optional
from datetime import datetime, timedelta
import logging
from sklearn.preprocessing import StandardScaler, LabelEncoder, OneHotEncoder
from sklearn.feature_selection import SelectKBest, f_classif, mutual_info_classif
import joblib
from pathlib import Path

logger = logging.getLogger(__name__)

class FeatureEngineering:
    """Feature engineering for cricket analytics"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or {
            'window_sizes': [5, 10, 20],  # Rolling window sizes
            'lag_features': [1, 2, 3],    # Lag periods
            'interaction_features': True,
            'polynomial_features': False,
            'feature_selection': 'mutual_info',
            'n_features': 50
        }
        
        self.scaler = StandardScaler()
        self.label_encoders = {}
        self.onehot_encoders = {}
        self.feature_selector = None
        self.selected_features = []
        
    def create_player_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create comprehensive features for player analysis"""
        
        logger.info("Creating player features...")
        
        # Make a copy to avoid modifying original
        features_df = df.copy()
        
        # 1. Basic player info features
        features_df = self._create_basic_features(features_df)
        
        # 2. Career statistics features
        features_df = self._create_career_features(features_df)
        
        # 3. Recent form features (rolling windows)
        features_df = self._create_recent_form_features(features_df)
        
        # 4. Match-up features
        features_df = self._create_matchup_features(features_df)
        
        # 5. Derived features
        features_df = self._create_derived_features(features_df)
        
        # 6. Lag features
        features_df = self._create_lag_features(features_df)
        
        # 7. Interaction features
        if self.config['interaction_features']:
            features_df = self._create_interaction_features(features_df)
        
        logger.info(f"Created {len(features_df.columns)} features")
        
        return features_df
    
    def _create_basic_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create basic player information features"""
        
        # Encode categorical features
        categorical_cols = ['player_role', 'batting_style', 'bowling_style', 'nationality']
        
        for col in categorical_cols:
            if col in df.columns and df[col].notna().any():
                # Label encode for tree-based models
                le = LabelEncoder()
                df[f'{col}_encoded'] = le.fit_transform(df[col].fillna('Unknown'))
                self.label_encoders[col] = le
                
                # One-hot encode for linear models
                if len(df[col].unique()) <= 10:  # Limit to avoid too many columns
                    ohe = OneHotEncoder(sparse_output=False, handle_unknown='ignore')
                    encoded = ohe.fit_transform(df[[col]].fillna('Unknown'))
                    encoded_df = pd.DataFrame(
                        encoded,
                        columns=[f'{col}_{cat}' for cat in ohe.categories_[0]]
                    )
                    df = pd.concat([df, encoded_df], axis=1)
                    self.onehot_encoders[col] = ohe
        
        # Age features (if date_of_birth available)
        if 'date_of_birth' in df.columns:
            df['age'] = (pd.to_datetime('today') - pd.to_datetime(df['date_of_birth'])).dt.days / 365.25
            df['age_group'] = pd.cut(
                df['age'],
                bins=[0, 23, 28, 33, 100],
                labels=['Young', 'Prime', 'Experienced', 'Veteran']
            )
            
            # Encode age group
            if 'age_group' in df.columns:
                le = LabelEncoder()
                df['age_group_encoded'] = le.fit_transform(df['age_group'].fillna('Prime'))
                self.label_encoders['age_group'] = le
        
        # Experience features
        if 'matches' in df.columns:
            df['experience_level'] = pd.cut(
                df['matches'],
                bins=[0, 30, 100, 500, 1000],
                labels=['Rookie', 'Established', 'Experienced', 'Veteran']
            )
            
            # Encode experience level
            if 'experience_level' in df.columns:
                le = LabelEncoder()
                df['experience_level_encoded'] = le.fit_transform(df['experience_level'].fillna('Established'))
                self.label_encoders['experience_level'] = le
        
        return df
    
    def _create_career_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create features from career statistics"""
        
        # Batting features
        batting_features = [
            'batting_avg', 'strike_rate', 'centuries', 'half_centuries',
            'runs', 'innings', 'matches'
        ]
        
        for feat in batting_features:
            if feat in df.columns:
                # Original values
                df[f'career_{feat}'] = df[feat]
                
                # Normalized by innings
                if feat in ['runs', 'centuries', 'half_centuries'] and 'innings' in df.columns:
                    df[f'{feat}_per_innings'] = df[feat] / df['innings'].replace(0, 1)
                
                # Percentiles
                if df[feat].nunique() > 1:
                    df[f'{feat}_percentile'] = df[feat].rank(pct=True)
        
        # Bowling features
        bowling_features = [
            'bowling_avg', 'economy', 'wickets', 'best_bowling'
        ]
        
        for feat in bowling_features:
            if feat in df.columns:
                # Original values
                df[f'career_{feat}'] = df[feat]
                
                # For best_bowling, extract wickets
                if feat == 'best_bowling' and df[feat].notna().any():
                    # Extract wickets from "X/Y" format
                    def extract_wickets(val):
                        try:
                            if pd.isna(val):
                                return 0
                            if '/' in str(val):
                                return int(str(val).split('/')[0])
                            return int(val)
                        except:
                            return 0
                    
                    df['best_wickets'] = df[feat].apply(extract_wickets)
        
        # Composite batting metrics
        if 'batting_avg' in df.columns and 'strike_rate' in df.columns:
            df['batting_index'] = df['batting_avg'] * df['strike_rate'] / 100
            df['batting_consistency'] = df['batting_avg'] / df['batting_avg'].std() if df['batting_avg'].std() > 0 else 0
        
        # Composite bowling metrics
        if 'bowling_avg' in df.columns and 'economy' in df.columns:
            df['bowling_index'] = (1 / df['bowling_avg']) * (10 - df['economy'])
            df['bowling_efficiency'] = df['wickets'] / df['economy'].replace(0, 1) if 'wickets' in df.columns else 0
        
        # All-rounder index
        if all(col in df.columns for col in ['batting_index', 'bowling_index']):
            df['all_rounder_index'] = (df['batting_index'] + df['bowling_index']) / 2
        
        return df
    
    def _create_recent_form_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create features for recent form"""
        
        # This would normally use match-by-match data
        # For now, create synthetic recent form features
        
        if 'recent_form' in df.columns and df['recent_form'].notna().any():
            try:
                # Parse recent form JSON
                def parse_recent_form(val):
                    try:
                        if pd.isna(val):
                            return []
                        if isinstance(val, list):
                            return val[:10]  # Last 10 matches
                        if isinstance(val, str):
                            import json
                            return json.loads(val)[:10]
                        return []
                    except:
                        return []
                
                df['recent_matches'] = df['recent_form'].apply(parse_recent_form)
                
                # Calculate recent stats
                def calculate_recent_stats(matches):
                    if not matches:
                        return {'runs': 0, 'wickets': 0, 'matches': 0}
                    
                    total_runs = sum(m.get('runs', 0) for m in matches)
                    total_wickets = sum(m.get('wickets', 0) for m in matches)
                    
                    return {
                        'recent_runs': total_runs,
                        'recent_wickets': total_wickets,
                        'recent_matches_played': len(matches),
                        'recent_avg': total_runs / len(matches) if len(matches) > 0 else 0,
                        'recent_wickets_per_match': total_wickets / len(matches) if len(matches) > 0 else 0
                    }
                
                recent_stats = df['recent_matches'].apply(calculate_recent_stats)
                stats_df = pd.json_normalize(recent_stats)
                df = pd.concat([df, stats_df], axis=1)
                
                # Rolling averages (if we had time-series data)
                for window in self.config['window_sizes']:
                    df[f'recent_{window}_match_avg'] = df['recent_avg'].rolling(window=window, min_periods=1).mean()
                    df[f'recent_{window}_wicket_avg'] = df['recent_wickets_per_match'].rolling(window=window, min_periods=1).mean()
                
                # Form trends
                if 'recent_avg' in df.columns:
                    df['form_trend'] = df['recent_avg'].diff().fillna(0)
                    df['form_momentum'] = df['form_trend'].rolling(window=3, min_periods=1).mean()
                    
            except Exception as e:
                logger.warning(f"Failed to parse recent form: {e}")
        
        # Fallback: create synthetic recent form
        else:
            # Use career stats with some noise
            np.random.seed(42)
            
            if 'batting_avg' in df.columns:
                noise = np.random.normal(0, 5, len(df))
                df['recent_batting_avg'] = df['batting_avg'] + noise
                df['recent_batting_avg'] = df['recent_batting_avg'].clip(0, 100)
            
            if 'strike_rate' in df.columns:
                noise = np.random.normal(0, 10, len(df))
                df['recent_strike_rate'] = df['strike_rate'] + noise
                df['recent_strike_rate'] = df['recent_strike_rate'].clip(50, 200)
            
            if 'bowling_avg' in df.columns:
                noise = np.random.normal(0, 3, len(df))
                df['recent_bowling_avg'] = df['bowling_avg'] + noise
                df['recent_bowling_avg'] = df['recent_bowling_avg'].clip(10, 60)
            
            if 'economy' in df.columns:
                noise = np.random.normal(0, 0.5, len(df))
                df['recent_economy'] = df['economy'] + noise
                df['recent_economy'] = df['recent_economy'].clip(4, 12)
        
        return df
    
    def _create_matchup_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create features for player vs opponent/venue matchups"""
        
        # This would normally use historical matchup data
        # For now, create placeholder features
        
        # Team matchup features (would come from database)
        df['home_advantage'] = 0  # Would be 1 for home matches
        
        # Venue performance (would come from database)
        df['venue_experience'] = 0  # Number of matches at venue
        df['venue_avg'] = 0  # Average at venue
        
        # Opponent-specific features (would come from database)
        df['vs_opponent_matches'] = 0
        df['vs_opponent_avg'] = 0
        df['vs_opponent_strike_rate'] = 0
        df['vs_opponent_wickets'] = 0
        df['vs_opponent_economy'] = 0
        
        # Create matchup advantage indicator
        df['matchup_advantage'] = np.where(
            (df['vs_opponent_avg'] > df['batting_avg']) | 
            (df['vs_opponent_economy'] < df['economy']),
            1, 0
        )
        
        return df
    
    def _create_derived_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create derived/composite features"""
        
        # Performance indices
        if all(col in df.columns for col in ['batting_avg', 'strike_rate']):
            df['batting_power_index'] = (df['batting_avg'] / 50) * (df['strike_rate'] / 150) * 100
        
        if all(col in df.columns for col in ['bowling_avg', 'economy']):
            df['bowling_effectiveness_index'] = (1 / (df['bowling_avg'] / 30)) * (10 / df['economy']) * 100
        
        # Form indices
        if all(col in df.columns for col in ['recent_batting_avg', 'batting_avg']):
            df['form_ratio'] = df['recent_batting_avg'] / df['batting_avg'].replace(0, 1)
            df['form_consistency'] = 1 - (abs(df['form_ratio'] - 1) / 2)
        
        # Pressure performance (simplified)
        df['pressure_performance'] = 0.5  # Would come from death over/situational stats
        
        # Fitness/availability indicator
        df['fitness_indicator'] = 1  # Would come from injury data
        
        # Create skill clusters
        if 'batting_avg' in df.columns and 'strike_rate' in df.columns:
            # Simple clustering
            df['batting_profile'] = pd.cut(
                df['batting_avg'],
                bins=[0, 25, 35, 45, 100],
                labels=['Low', 'Medium', 'High', 'Elite']
            )
            
            df['strike_rate_profile'] = pd.cut(
                df['strike_rate'],
                bins=[0, 120, 140, 160, 200],
                labels=['Defensive', 'Balanced', 'Aggressive', 'Explosive']
            )
            
            # Encode profiles
            for col in ['batting_profile', 'strike_rate_profile']:
                if col in df.columns:
                    le = LabelEncoder()
                    df[f'{col}_encoded'] = le.fit_transform(df[col].fillna('Balanced'))
                    self.label_encoders[col] = le
        
        return df
    
    def _create_lag_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create lag features for time-series analysis"""
        
        # Sort by player and date if available
        if 'player_id' in df.columns and 'date' in df.columns:
            df = df.sort_values(['player_id', 'date'])
            
            # Create lag features for performance metrics
            lag_cols = ['batting_avg', 'strike_rate', 'bowling_avg', 'economy']
            
            for col in lag_cols:
                if col in df.columns:
                    for lag in self.config['lag_features']:
                        df[f'{col}_lag_{lag}'] = df.groupby('player_id')[col].shift(lag)
        
        return df
    
    def _create_interaction_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create interaction features between important variables"""
        
        # Batting interactions
        if all(col in df.columns for col in ['batting_avg', 'strike_rate']):
            df['avg_strike_interaction'] = df['batting_avg'] * df['strike_rate'] / 100
        
        # Bowling interactions
        if all(col in df.columns for col in ['bowling_avg', 'economy']):
            df['avg_economy_interaction'] = df['bowling_avg'] * df['economy']
        
        # Experience-form interaction
        if all(col in df.columns for col in ['matches', 'form_ratio']):
            df['experience_form_interaction'] = np.log1p(df['matches']) * df['form_ratio']
        
        # Role-specific interactions
        if 'player_role_encoded' in df.columns:
            role = df['player_role_encoded']
            
            if 'batting_avg' in df.columns:
                df['role_batting_interaction'] = role * df['batting_avg']
            
            if 'bowling_avg' in df.columns:
                df['role_bowling_interaction'] = role * df['bowling_avg']
        
        return df
    
    def select_features(
        self, 
        X: pd.DataFrame, 
        y: pd.Series, 
        method: str = 'mutual_info'
    ) -> Tuple[pd.DataFrame, List[str]]:
        """Select most important features"""
        
        logger.info(f"Selecting features using {method}...")
        
        # Handle missing values
        X_filled = X.fillna(X.mean())
        
        if method == 'mutual_info':
            selector = SelectKBest(mutual_info_classif, k=min(self.config['n_features'], X_filled.shape[1]))
        elif method == 'anova':
            selector = SelectKBest(f_classif, k=min(self.config['n_features'], X_filled.shape[1]))
        else:
            logger.warning(f"Unknown feature selection method: {method}. Using all features.")
            return X, X.columns.tolist()
        
        try:
            X_selected = selector.fit_transform(X_filled, y)
            self.feature_selector = selector
            
            # Get selected feature names
            selected_mask = selector.get_support()
            self.selected_features = X.columns[selected_mask].tolist()
            
            logger.info(f"Selected {len(self.selected_features)} features")
            
            return pd.DataFrame(X_selected, columns=self.selected_features), self.selected_features
            
        except Exception as e:
            logger.error(f"Feature selection failed: {e}")
            return X, X.columns.tolist()
    
    def scale_features(self, X: pd.DataFrame) -> pd.DataFrame:
        """Scale features using StandardScaler"""
        
        logger.info("Scaling features...")
        
        # Scale only numerical features
        numerical_cols = X.select_dtypes(include=[np.number]).columns.tolist()
        
        if numerical_cols:
            X_scaled = X.copy()
            X_scaled[numerical_cols] = self.scaler.fit_transform(X[numerical_cols])
            return X_scaled
        
        return X
    
    def save_artifacts(self, path: Path):
        """Save feature engineering artifacts"""
        
        path.mkdir(parents=True, exist_ok=True)
        
        # Save scaler
        joblib.dump(self.scaler, path / 'scaler.pkl')
        
        # Save label encoders
        joblib.dump(self.label_encoders, path / 'label_encoders.pkl')
        
        # Save one-hot encoders
        joblib.dump(self.onehot_encoders, path / 'onehot_encoders.pkl')
        
        # Save feature selector
        if self.feature_selector:
            joblib.dump(self.feature_selector, path / 'feature_selector.pkl')
        
        # Save selected features
        with open(path / 'selected_features.json', 'w') as f:
            import json
            json.dump(self.selected_features, f)
        
        # Save config
        with open(path / 'feature_config.json', 'w') as f:
            import json
            json.dump(self.config, f)
        
        logger.info(f"Feature engineering artifacts saved to {path}")
    
    def load_artifacts(self, path: Path):
        """Load feature engineering artifacts"""
        
        try:
            # Load scaler
            if (path / 'scaler.pkl').exists():
                self.scaler = joblib.load(path / 'scaler.pkl')
            
            # Load label encoders
            if (path / 'label_encoders.pkl').exists():
                self.label_encoders = joblib.load(path / 'label_encoders.pkl')
            
            # Load one-hot encoders
            if (path / 'onehot_encoders.pkl').exists():
                self.onehot_encoders = joblib.load(path / 'onehot_encoders.pkl')
            
            # Load feature selector
            if (path / 'feature_selector.pkl').exists():
                self.feature_selector = joblib.load(path / 'feature_selector.pkl')
            
            # Load selected features
            if (path / 'selected_features.json').exists():
                with open(path / 'selected_features.json', 'r') as f:
                    import json
                    self.selected_features = json.load(f)
            
            logger.info(f"Feature engineering artifacts loaded from {path}")
            
        except Exception as e:
            logger.error(f"Failed to load feature engineering artifacts: {e}")


class TeamFeatureEngineering:
    """Feature engineering for team analysis"""
    
    def __init__(self):
        self.scaler = StandardScaler()
        self.team_encoders = {}
    
    def create_team_features(self, team_data: pd.DataFrame) -> pd.DataFrame:
        """Create features for team analysis"""
        
        features_df = team_data.copy()
        
        # 1. Team composition features
        features_df = self._create_composition_features(features_df)
        
        # 2. Team balance features
        features_df = self._create_balance_features(features_df)
        
        # 3. Team experience features
        features_df = self._create_experience_features(features_df)
        
        # 4. Team form features
        features_df = self._create_team_form_features(features_df)
        
        return features_df
    
    def _create_composition_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create team composition features"""
        
        # Role counts
        if 'players' in df.columns:
            # Parse players data
            def count_roles(players):
                if isinstance(players, list):
                    roles = [p.get('role', 'Unknown') for p in players]
                    return {
                        'batsmen_count': sum(1 for r in roles if r in ['Batsman', 'Wicket-keeper']),
                        'bowlers_count': sum(1 for r in roles if r == 'Bowler'),
                        'all_rounders_count': sum(1 for r in roles if r == 'All-rounder'),
                        'wk_count': sum(1 for r in roles if r == 'Wicket-keeper')
                    }
                return {'batsmen_count': 0, 'bowlers_count': 0, 'all_rounders_count': 0, 'wk_count': 0}
            
            role_counts = df['players'].apply(count_roles)
            counts_df = pd.json_normalize(role_counts)
            df = pd.concat([df, counts_df], axis=1)
            
            # Composition ratios
            df['batsmen_ratio'] = df['batsmen_count'] / (df['batsmen_count'] + df['bowlers_count'] + df['all_rounders_count']).replace(0, 1)
            df['bowlers_ratio'] = df['bowlers_count'] / (df['batsmen_count'] + df['bowlers_count'] + df['all_rounders_count']).replace(0, 1)
            df['all_rounder_ratio'] = df['all_rounders_count'] / (df['batsmen_count'] + df['bowlers_count'] + df['all_rounders_count']).replace(0, 1)
        
        return df
    
    def _create_balance_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create team balance features"""
        
        # Balance scores
        if all(col in df.columns for col in ['batsmen_ratio', 'bowlers_ratio', 'all_rounder_ratio']):
            df['balance_score'] = (
                abs(df['batsmen_ratio'] - 0.4) +  # Ideal: 40% batsmen
                abs(df['bowlers_ratio'] - 0.4) +  # Ideal: 40% bowlers
                abs(df['all_rounder_ratio'] - 0.2)  # Ideal: 20% all-rounders
            )
            
            # Lower score is better (closer to ideal)
            df['balance_quality'] = 1 - df['balance_score'] / 3
        
        return df
    
    def _create_experience_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create team experience features"""
        
        if 'players' in df.columns:
            def calculate_experience(players):
                if isinstance(players, list):
                    total_matches = sum(p.get('matches', 0) for p in players)
                    avg_matches = total_matches / len(players) if players else 0
                    max_matches = max((p.get('matches', 0) for p in players), default=0)
                    
                    return {
                        'total_experience': total_matches,
                        'avg_experience': avg_matches,
                        'max_experience': max_matches,
                        'experience_diversity': max_matches / avg_matches if avg_matches > 0 else 0
                    }
                return {'total_experience': 0, 'avg_experience': 0, 'max_experience': 0, 'experience_diversity': 0}
            
            experience = df['players'].apply(calculate_experience)
            exp_df = pd.json_normalize(experience)
            df = pd.concat([df, exp_df], axis=1)
        
        return df
    
    def _create_team_form_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create team form features"""
        
        # This would use recent match results
        # For now, create placeholder features
        
        df['recent_wins'] = 0
        df['recent_losses'] = 0
        df['win_streak'] = 0
        df['form_momentum'] = 0
        
        # Calculate win rate if we have data
        if all(col in df.columns for col in ['recent_wins', 'recent_losses']):
            total_matches = df['recent_wins'] + df['recent_losses']
            df['recent_win_rate'] = df['recent_wins'] / total_matches.replace(0, 1)
        
        return df