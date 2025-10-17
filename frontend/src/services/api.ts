import axios from 'axios';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000/api/v1';

export const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor to add auth token
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Response interceptor to handle errors
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('token');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

// API service functions
export const authAPI = {
  login: (email: string, password: string) =>
    api.post('/auth/login/json', { email, password }),
  register: (userData: any) => api.post('/auth/register', userData),
  me: () => api.get('/users/me'),
};

export const workspaceAPI = {
  list: () => api.get('/workspaces/'),
  create: (data: any) => api.post('/workspaces/', data),
  get: (id: number) => api.get(`/workspaces/${id}`),
  update: (id: number, data: any) => api.put(`/workspaces/${id}`, data),
  members: (id: number) => api.get(`/workspaces/${id}/members`),
  addMember: (id: number, data: any) => api.post(`/workspaces/${id}/members`, data),
};

export const promptAPI = {
  list: (workspaceId: number) => api.get(`/prompts/workspace/${workspaceId}`),
  create: (data: any) => api.post('/prompts/', data),
  get: (id: number) => api.get(`/prompts/${id}`),
  update: (id: number, data: any) => api.put(`/prompts/${id}`, data),
  optimize: (id: number) => api.post(`/prompts/${id}/optimize`),
  variants: (id: number) => api.get(`/prompts/${id}/variants`),
  createVariant: (data: any) => api.post('/prompts/variants', data),
};

export const contentAPI = {
  list: (workspaceId: number, contentType?: string) => {
    const params = contentType ? { content_type: contentType } : {};
    return api.get(`/content/workspace/${workspaceId}`, { params });
  },
  create: (data: any) => api.post('/content/', data),
  get: (id: number) => api.get(`/content/${id}`),
  update: (id: number, data: any) => api.put(`/content/${id}`, data),
  delete: (id: number) => api.delete(`/content/${id}`),
  generate: (data: any) => api.post('/content/generate', data),
  analyzeSEO: (id: number) => api.post(`/content/${id}/analyze-seo`),
};

export const analyticsAPI = {
  dashboard: (workspaceId: number) => api.get(`/analytics/dashboard/${workspaceId}`),
  performance: (workspaceId: number, days: number = 30) =>
    api.get(`/analytics/performance/${workspaceId}`, { params: { days } }),
  aiEngines: (workspaceId: number) => api.get(`/analytics/ai-engines/${workspaceId}`),
  visibilityMetrics: (workspaceId: number, aiEngine?: string) => {
    const params = aiEngine ? { ai_engine: aiEngine } : {};
    return api.get(`/analytics/visibility-metrics/${workspaceId}`, { params });
  },
  trackVisibility: (workspaceId: number, data: any) =>
    api.post(`/analytics/track-visibility/${workspaceId}`, data),
  analyzeCompetitors: (workspaceId: number, data: any) =>
    api.post(`/analytics/competitor-analysis/${workspaceId}`, data),
  generateReport: (workspaceId: number, includeCompetitors: boolean = false) =>
    api.get(`/analytics/reports/${workspaceId}`, { 
      params: { include_competitors: includeCompetitors } 
    }),
};

export default api;