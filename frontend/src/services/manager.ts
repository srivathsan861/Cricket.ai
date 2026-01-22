import apiClient from './api';
import {
  TeamSelectionRequest,
  TeamSelectionResponse,
  PlayerRecommendationRequest,
  PlayerRecommendationResponse
} from '../types/manager';

export const managerService = {
  getTeamSelection: async (data: TeamSelectionRequest) => {
    return apiClient.post<TeamSelectionResponse>('/manager/team-selection', data);
  },

  getTransferRecommendations: async (data: PlayerRecommendationRequest) => {
    return apiClient.post<PlayerRecommendationResponse>('/manager/player-recommendations', data);
  },

  getTeamAnalytics: async (teamId: string) => {
    return apiClient.get(`/manager/team-analytics/${teamId}`);
  },

  getPlayerStats: async (playerId: string) => {
    return apiClient.get(`/manager/player-stats/${playerId}`);
  },

  saveTeamComposition: async (teamId: string, players: string[]) => {
    return apiClient.post(`/manager/team/${teamId}/save`, { players });
  },

  getMatchSchedule: async (teamId: string) => {
    return apiClient.get(`/manager/team/${teamId}/schedule`);
  },
};