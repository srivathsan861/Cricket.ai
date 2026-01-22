from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Dict, Any
from datetime import datetime

from app.db.database import get_db
from app.core.security import get_current_user, require_role
from app.schemas.ml import MLModelMetrics, TrainingRequest, TrainingResponse
from app.ml.training.pipelines import MLTrainingOrchestrator
from app.ml.registry import ModelRegistry
from app.core.cache import get_cache

router = APIRouter()

@router.get("/models", response_model=List[MLModelMetrics])
async def get_ml_models(
    current_user: dict = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db)
):
    """Get all trained ML models"""
    
    try:
        registry = ModelRegistry(db)
        models = await registry.get_all_models()
        
        return [
            MLModelMetrics(
                model_name=model.name,
                accuracy=model.metrics.get('accuracy', 0),
                precision=model.metrics.get('precision', 0),
                recall=model.metrics.get('recall', 0),
                f1_score=model.metrics.get('f1_score', 0),
                is_active=model.is_active,
                trained_at=model.trained_at
            )
            for model in models
        ]
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch models: {str(e)}"
        )

@router.post("/train", response_model=TrainingResponse)
async def train_models(
    request: TrainingRequest,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db)
):
    """Train ML models"""
    
    try:
        orchestrator = MLTrainingOrchestrator()
        
        # Run training in background
        background_tasks.add_task(
            orchestrator.run_training,
            request.pipeline,
            request.data_source,
            request.hyperparameters
        )
        
        return TrainingResponse(
            status="started",
            pipeline=request.pipeline,
            run_id="pending",
            metrics={},
            message=f"Training started for {request.pipeline} pipeline"
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Training failed: {str(e)}"
        )

@router.post("/models/{model_id}/deploy")
async def deploy_model(
    model_id: str,
    current_user: dict = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db)
):
    """Deploy a model as active"""
    
    try:
        registry = ModelRegistry(db)
        success = await registry.set_active_model(model_id)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Model not found"
            )
        
        # Clear cache to ensure new model is loaded
        cache = await get_cache()
        await cache.clear_pattern("model:*")
        
        return {"message": f"Model {model_id} deployed successfully"}
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Deployment failed: {str(e)}"
        )

@router.get("/metrics")
async def get_model_metrics(
    model_name: str = None,
    days: int = 30,
    current_user: dict = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db)
):
    """Get model performance metrics"""
    
    try:
        registry = ModelRegistry(db)
        
        if model_name:
            metrics = await registry.get_model_metrics(model_name, days)
        else:
            metrics = await registry.get_all_metrics(days)
        
        return {"metrics": metrics}
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch metrics: {str(e)}"
        )

@router.delete("/models/{model_id}")
async def delete_model(
    model_id: str,
    current_user: dict = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db)
):
    """Delete a trained model"""
    
    try:
        registry = ModelRegistry(db)
        success = await registry.delete_model(model_id)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Model not found"
            )
        
        return {"message": f"Model {model_id} deleted successfully"}
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Deletion failed: {str(e)}"
        )