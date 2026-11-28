import axios from 'axios';
import { useAuthStore } from '../stores/authStore';

const apiBaseUrl = (import.meta.env.VITE_API_URL || '').replace(/\/+$/, '');

const api = axios.create({
  baseURL: apiBaseUrl ? `${apiBaseUrl}/api/v1` : '/api/v1',
  headers: {
    'Content-Type': 'application/json',
  },
});

api.interceptors.request.use((config) => {
  const token = useAuthStore.getState().token;
  const activeBranchId = useAuthStore.getState().activeBranchId;

  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  if (activeBranchId) {
    config.headers['X-Branch-ID'] = activeBranchId;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      useAuthStore.getState().logout();
    }
    return Promise.reject(error);
  }
);

export default api;
