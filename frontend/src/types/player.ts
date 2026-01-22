export interface ImprovementArea {
  aspect: string;
  current_level: string;
  improvement_suggestion: string;
  priority: 'High' | 'Medium' | 'Low';
}

export interface PlayerRecommendation {
  player_name: string;
  threat_level: 'High' | 'Medium' | 'Low';
  batting_avg: number;
  strike_rate: number;
  wickets: number;
  economy: number;
  reason: string;
}

export interface OpponentAnalysisRequest {
  player_name: string;
  player_team: string;
  opponent_team: string;
  opponent_players: string[];
  match_type: 'T20' | 'ODI';
}

export interface OpponentAnalysisResponse {
  player_name: string;
  improvement_areas: ImprovementArea[];
  players_to_watch: PlayerRecommendation[];
  confidence_score: number;
  model_used: string;
  generated_at: string;
}

export interface PerformanceHistory {
  match_id: string;
  date: string;
  opponent: string;
  runs: number;
  wickets: number;
  economy: number;
  strike_rate: number;
  result: 'win' | 'loss' | 'draw';
  performance_score: number;
}