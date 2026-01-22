import apiClient from './api';
import { 
  OpponentAnalysisRequest, 
  OpponentAnalysisResponse,
  PerformanceHistory 
} from '../types/player';
import { PaginatedResponse } from '../types';

export const playerService = {
  analyzeOpponent: async (data: OpponentAnalysisRequest) => {
    return apiClient.post<OpponentAnalysisResponse>('/player/opponent-analysis', data);
  },

  getPerformanceHistory: async (playerId: string, page = 1, limit = 20) => {
    return apiClient.get<PaginatedResponse<PerformanceHistory>>(
      `/player/performance/${playerId}`,
      { params: { page, limit } }
    );
  },

  getImprovementPlan: async (playerId: string) => {
    return apiClient.get(`/player/improvement-plan/${playerId}`);
  },

  getPlayerMatchups: async (playerId: string, opponentTeam?: string) => {
    return apiClient.get(`/player/matchups/${playerId}`, {
      params: { opponent_team: opponentTeam }
    });
  },

  uploadPerformanceData: async (file: File) => {
    return apiClient.uploadFile('/player/upload-performance', file);
  },

  getRecentAnalyses: async (limit = 10) => {
    return apiClient.get('/player/analyses/recent', { params: { limit } });
  },
};