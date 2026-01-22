import mlflow
from mlflow.tracking import MlflowClient
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import pandas as pd

from app.core.config import settings
from app.db.models import MLModel

class ModelRegistry:
    """ML model registry manager"""
    
    def __init__(self, db_session = None):
        self.db = db_session
        self.client = MlflowClient(settings.MLFLOW_TRACKING_URI)
        
        # Set tracking URI
        mlflow.set_tracking_uri(settings.MLFLOW_TRACKING_URI)
    
    async def register_model(
        self,
        name: str,
        run_id: str,
        task_type: str,
        metrics: Dict[str, float],
        hyperparameters: Dict[str, Any],
        features: List[str]
    ) -> str:
        """Register a model in MLflow registry"""
        
        try:
            # Register in MLflow
            model_uri = f"runs:/{run_id}/model"
            
            # Create or get registered model
            try:
                registered_model = self.client.create_registered_model(name)
            except mlflow.exceptions.RestException:
                # Model already exists
                registered_model = self.client.get_registered_model(name)
            
            # Create model version
            model_version = self.client.create_model_version(
                name=name,
                source=model_uri,
                run_id=run_id
            )
            
            # Add description
            self.client.update_model_version(
                name=name,
                version=model_version.version,
                description=f"{task_type} model trained on {datetime.now().date()}"
            )
            
            # Log to database
            if self.db:
                model = MLModel(
                    name=name,
                    version=model_version.version,
                    task_type=task_type,
                    model_type="mlflow",
                    mlflow_run_id=run_id,
                    mlflow_model_uri=model_uri,
                    metrics=metrics,
                    hyperparameters=hyperparameters,
                    features_used=features,
                    trained_at=datetime.utcnow()
                )
                self.db.add(model)
                await self.db.commit()
            
            return model_version.version
            
        except Exception as e:
            print(f"Model registration failed: {e}")
            raise
    
    async def get_latest_model(self, name: str, stage: str = "Production") -> Optional[Any]:
        """Get latest model from registry"""
        
        try:
            # Get model from MLflow
            model = mlflow.pyfunc.load_model(
                model_uri=f"models:/{name}/{stage}"
            )
            return model
            
        except Exception as e:
            print(f"Failed to load model {name}: {e}")
            return None
    
    async def get_all_models(self) -> List[MLModel]:
        """Get all registered models from database"""
        
        if not self.db:
            return []
        
        # Query database for models
        from sqlalchemy import select
        result = await self.db.execute(
            select(MLModel).order_by(MLModel.trained_at.desc())
        )
        return result.scalars().all()
    
    async def set_active_model(self, model_id: str) -> bool:
        """Set a model as active"""
        
        if not self.db:
            return False
        
        try:
            # Get model
            from sqlalchemy import select
            result = await self.db.execute(
                select(MLModel).where(MLModel.id == model_id)
            )
            model = result.scalar_one_or_none()
            
            if not model:
                return False
            
            # Deactivate all models of same task type
            from sqlalchemy import update
            await self.db.execute(
                update(MLModel)
                .where(MLModel.task_type == model.task_type)
                .values(is_active=False)
            )
            
            # Activate selected model
            model.is_active = True
            model.deployed_at = datetime.utcnow()
            
            await self.db.commit()
            return True
            
        except Exception as e:
            print(f"Failed to set active model: {e}")
            await self.db.rollback()
            return False
    
    async def get_model_metrics(self, model_name: str, days: int = 30) -> Dict[str, Any]:
        """Get model performance metrics"""
        
        try:
            # Get experiment
            experiment = mlflow.get_experiment_by_name(model_name)
            if not experiment:
                return {}
            
            # Get runs
            runs = mlflow.search_runs(
                experiment_ids=[experiment.experiment_id],
                filter_string=f"start_time >= '{datetime.now() - timedelta(days=days)}'"
            )
            
            if runs.empty:
                return {}
            
            # Calculate metrics
            metrics_summary = {
                'total_runs': len(runs),
                'best_accuracy': runs['metrics.accuracy'].max(),
                'avg_accuracy': runs['metrics.accuracy'].mean(),
                'best_f1_score': runs['metrics.f1_score'].max(),
                'avg_f1_score': runs['metrics.f1_score'].mean(),
                'recent_runs': runs.head(5).to_dict('records')
            }
            
            return metrics_summary
            
        except Exception as e:
            print(f"Failed to get model metrics: {e}")
            return {}