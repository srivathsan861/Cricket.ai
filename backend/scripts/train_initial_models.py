#!/usr/bin/env python3
"""
Script to train initial ML models for Cricket.ai
"""

import asyncio
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.ml.training.pipelines import MLTrainingOrchestrator
from app.core.logging import setup_logging
import logging

logger = setup_logging()

async def train_all_models():
    """Train all ML models"""
    
    print("🚀 Starting ML model training for Cricket.ai")
    print("=" * 50)
    
    orchestrator = MLTrainingOrchestrator()
    
    try:
        # Train player opponent analysis model
        print("\n🎯 Training Player Opponent Analysis Model...")
        result1 = await orchestrator.run_training("player_opponent")
        print(f"✅ Player model trained: {result1.get('status')}")
        print(f"   Run ID: {result1.get('run_id')}")
        print(f"   Accuracy: {result1.get('metrics', {}).get('accuracy', 0):.4f}")
        
        # Train team selection model
        print("\n🏏 Training Team Selection Model...")
        result2 = await orchestrator.run_training("team_selection")
        print(f"✅ Team selection model trained: {result2.get('status')}")
        print(f"   Run ID: {result2.get('run_id')}")
        print(f"   F1 Score: {result2.get('metrics', {}).get('f1_score', 0):.4f}")
        
        # Train transfer recommendation model
        print("\n🔄 Training Transfer Recommendation Model...")
        result3 = await orchestrator.run_training("transfer_recommendation")
        print(f"✅ Transfer model trained: {result3.get('status')}")
        print(f"   Run ID: {result3.get('run_id')}")
        print(f"   Precision: {result3.get('metrics', {}).get('precision', 0):.4f}")
        
        print("\n" + "=" * 50)
        print("🎉 All models trained successfully!")
        
        # Summary
        print("\n📊 Training Summary:")
        print(f"   • Player Opponent Model: {result1.get('run_id')}")
        print(f"   • Team Selection Model: {result2.get('run_id')}")
        print(f"   • Transfer Recommendation Model: {result3.get('run_id')}")
        
        # Save summary to file
        summary = {
            'player_model': result1,
            'team_model': result2,
            'transfer_model': result3,
            'timestamp': asyncio.get_event_loop().time()
        }
        
        import json
        with open('training_summary.json', 'w') as f:
            json.dump(summary, f, indent=2)
        
        print("\n📝 Summary saved to 'training_summary.json'")
        
    except Exception as e:
        print(f"\n❌ Training failed: {str(e)}")
        logger.error(f"Training failed: {e}", exc_info=True)
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(train_all_models())