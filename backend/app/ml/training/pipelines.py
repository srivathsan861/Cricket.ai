import pandas as pd
import numpy as np
from datetime import datetime
import mlflow
import mlflow.sklearn
import mlflow.xgboost
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, f1_score, classification_report
from xgboost import XGBClassifier
import joblib
import os
from pathlib import Path

from app.core.config import settings


class PlayerOpponentPipeline:
    """Pipeline for training player vs opponent model"""

    def __init__(self):
        self.model = None
        self.features = None
        self.target = None
        self.model_dir = Path("ml_models/player_opponent")
        self.model_dir.mkdir(parents=True, exist_ok=True)

    def create_synthetic_data(self, n_samples=5000):
        """Create synthetic cricket data for training"""
        np.random.seed(42)

        teams = ['MI', 'CSK', 'RCB', 'KKR', 'DC', 'SRH', 'RR', 'PBKS', 'GT', 'LSG']
        players = [f'Player_{i}' for i in range(200)]

        data = {
            'player_id': np.random.choice(players, n_samples),
            'player_role': np.random.choice(['batsman', 'bowler', 'all_rounder'], n_samples),
            'team': np.random.choice(teams, n_samples),
            'opponent_team': np.random.choice(teams, n_samples),
            'venue': np.random.choice(['Wankhede', 'Chepauk', 'Chinnaswamy', 'Eden'], n_samples),

            # Performance metrics
            'batting_avg': np.random.uniform(20, 50, n_samples),
            'strike_rate': np.random.uniform(100, 180, n_samples),
            'bowling_avg': np.random.uniform(20, 40, n_samples),
            'economy': np.random.uniform(6, 10, n_samples),

            # Recent form (last 5 matches average)
            'recent_batting_avg': np.random.uniform(15, 60, n_samples),
            'recent_strike_rate': np.random.uniform(90, 200, n_samples),
            'recent_wickets': np.random.randint(0, 10, n_samples),
            'recent_economy': np.random.uniform(5, 12, n_samples),

            # Match conditions
            'is_home': np.random.choice([0, 1], n_samples),
            'pitch_type': np.random.choice([0, 1, 2], n_samples),  # 0=batting, 1=bowling, 2=neutral
        }

        df = pd.DataFrame(data)

        # Create target variable (performance rating 1-5)
        df['performance_score'] = (
                (df['batting_avg'] / 50) * 0.25 +
                (df['strike_rate'] / 180) * 0.25 +
                (1 - df['bowling_avg'] / 40) * 0.25 +
                (1 - df['economy'] / 10) * 0.25
        )

        df['performance_rating'] = pd.cut(
            df['performance_score'],
            bins=[0, 0.2, 0.4, 0.6, 0.8, 1.0],
            labels=[1, 2, 3, 4, 5]
        ).astype(int)

        return df

    def prepare_features(self, df):
        """Prepare features for training"""
        feature_cols = [
            'player_role', 'opponent_team', 'venue',
            'batting_avg', 'strike_rate', 'bowling_avg', 'economy',
            'recent_batting_avg', 'recent_strike_rate',
            'recent_wickets', 'recent_economy',
            'is_home', 'pitch_type'
        ]

        X = df[feature_cols]
        y = df['performance_rating']

        # Convert categorical to numerical
        X = pd.get_dummies(X, columns=['player_role', 'opponent_team', 'venue'])

        return X, y, feature_cols

    def train(self):
        """Train the model"""
        print("Creating training data...")
        df = self.create_synthetic_data()

        print("Preparing features...")
        X, y, feature_cols = self.prepare_features(df)

        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y
        )

        # Set up MLflow
        mlflow.set_tracking_uri(settings.MLFLOW_TRACKING_URI)
        mlflow.set_experiment("player_opponent_analysis")

        with mlflow.start_run(run_name=f"player_model_{datetime.now().strftime('%Y%m%d_%H%M%S')}"):
            # Define model
            model = XGBClassifier(
                n_estimators=100,
                max_depth=6,
                learning_rate=0.1,
                random_state=42,
                n_jobs=-1
            )

            # Train
            print("Training model...")
            model.fit(X_train, y_train)

            # Evaluate
            y_pred = model.predict(X_test)
            accuracy = accuracy_score(y_test, y_pred)
            f1 = f1_score(y_test, y_pred, average='weighted')

            print(f"Accuracy: {accuracy:.4f}")
            print(f"F1 Score: {f1:.4f}")

            # Log metrics
            mlflow.log_metrics({
                'accuracy': accuracy,
                'f1_score': f1
            })

            # Log model
            mlflow.xgboost.log_model(model, "model")

            # Save model locally
            model_path = self.model_dir / "player_model.pkl"
            joblib.dump(model, model_path)

            # Save feature columns
            feature_path = self.model_dir / "features.pkl"
            joblib.dump(X.columns.tolist(), feature_path)

            print(f"Model saved to {model_path}")

            return {
                'accuracy': accuracy,
                'f1_score': f1,
                'model_path': str(model_path),
                'run_id': mlflow.active_run().info.run_id
            }