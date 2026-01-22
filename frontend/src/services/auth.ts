import apiClient from './api';
import { AuthResponse, RegisterData, LoginCredentials, User } from '../types';

export const authService = {
  login: async (email: string, password: string) => {
    return apiClient.post<AuthResponse>('/auth/login', { email, password });
  },

  register: async (
    name: string, 
    email: string, 
    password: string, 
    role: 'player' | 'manager', 
    team?: string
  ) => {
    const data: RegisterData = { name, email, password, role, team };
    return apiClient.post<AuthResponse>('/auth/register', data);
  },

  logout: async () => {
    try {
      await apiClient.post('/auth/logout');
    } catch (error) {
      console.error('Logout error:', error);
    } finally {
      apiClient.clearTokens();
    }
  },

  refreshToken: async (refreshToken: string) => {
    return apiClient.post<{ access_token: string }>('/auth/refresh', { refresh_token: refreshToken });
  },

  getCurrentUser: async () => {
    return apiClient.get<User>('/auth/me');
  },

  updateProfile: async (userData: Partial<User>) => {
    return apiClient.put<User>('/auth/profile', userData);
  },

  changePassword: async (currentPassword: string, newPassword: string) => {
    return apiClient.post('/auth/change-password', { current_password: currentPassword, new_password: newPassword });
  },
};