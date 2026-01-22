export interface PlayerSelection {
  player_name: string;
  role: 'Batsman' | 'Bowler' | 'All-rounder' | 'Wicket-keeper';
  selection_score: number;
  batting_score: number;
  bowling_score: number;
  form_score: number;
  reason: string;
}

export interface TeamSelectionRequest {
  team_name: string;
  opponent_team: string;
  available_players: string[];
  match_type: 'T20' | 'ODI';
}

export interface TeamSelectionResponse {
  selected_xi: PlayerSelection[];
  bench_players: PlayerSelection[];
  team_balance: Record<string, number>;
  confidence_score: number;
  model_used: string;
}

export interface TransferRecommendation {
  player_name: string;
  current_team: string;
  role: string;
  batting_avg: number;
  bowling_avg: number;
  strike_rate: number;
  economy: number;
  recommendation_score: number;
  fit_reason: string;
}

export interface PlayerRecommendationRequest {
  team_name: string;
  strength_type: 'batting' | 'bowling' | 'neutral';
  budget?: number;
}

export interface PlayerRecommendationResponse {
  recommendations: TransferRecommendation[];
  strength_type: string;
  confidence_score: number;
  model_used: string;
}