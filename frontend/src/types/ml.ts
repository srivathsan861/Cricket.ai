export interface MLModelMetrics {
  model_name: string;
  accuracy: number;
  precision: number;
  recall: number;
  f1_score: number;
  is_active: boolean;
  trained_at: string;
}

export interface ModelTrainingRequest {
  pipeline: 'player_opponent' | 'team_selection' | 'transfer_recommendation';
  data_source?: string;
  hyperparameters?: Record<string, any>;
}

export interface ModelTrainingResponse {
  status: string;
  pipeline: string;
  run_id: string;
  metrics: Record<string, number>;
  message: string;
}

export interface PredictionHistory {
  id: string;
  prediction_type: string;
  input_data: Record<string, any>;
  output_data: Record<string, any>;
  confidence_score: number;
  created_at: string;
}