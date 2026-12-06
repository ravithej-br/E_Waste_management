import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || '';

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('ecoscan_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      const currentPath = window.location.pathname;
      if (!['/login', '/register', '/', '/about', '/how-it-works', '/categories'].includes(currentPath)) {
        localStorage.removeItem('ecoscan_token');
        localStorage.removeItem('ecoscan_user');
      }
    }
    return Promise.reject(error);
  }
);

export const authAPI = {
  login: (payload) => api.post('/api/auth/login', payload),
  register: (payload) => api.post('/api/auth/register', payload),
  me: () => api.get('/api/auth/me'),
  updateMe: (payload) => api.put('/api/auth/me', payload),
};

export const aiAPI = {
  predict: (formData, params = {}) =>
    api.post('/api/ai/predict', formData, {
      params,
      headers: { 'Content-Type': 'multipart/form-data' },
    }),
  myScans: () => api.get('/api/ai/scans/my'),
  correctScan: (scanId, payload) => api.patch(`/api/ai/scans/${scanId}/correct`, payload),
};

export const categoriesAPI = {
  list: () => api.get('/api/categories'),
};

export const organizationsAPI = {
  register: (payload) => api.post('/api/organizations/register', payload),
  nearby: (params = {}) => api.get('/api/organizations/nearby', { params }),
  list: (params = {}) => api.get('/api/organizations', { params }),
  me: () => api.get('/api/organizations/me'),
  updateMe: (payload) => api.put('/api/organizations/me', payload),
  getById: (id) => api.get(`/api/organizations/${id}`),
};

export const geoAPI = {
  geocode: (q) => api.get('/api/geo/geocode', { params: { q } }),
};

export const pickupsAPI = {
  create: (payload) => api.post('/api/pickups', payload),
  uploadPhoto: (formData) =>
    api.post('/api/pickups/upload-photo', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    }),
  my: (params = {}) => api.get('/api/pickups/my', { params }),
  mySummary: () => api.get('/api/pickups/my/summary'),
  organizationPickups: (scope = 'all') =>
    api.get('/api/pickups/organization', { params: { scope } }),
  getById: (id) => api.get(`/api/pickups/${id}`),
  getPhotoBlob: (id) => api.get(`/api/pickups/${id}/photo`, { responseType: 'blob' }),
  accept: (id) => api.post(`/api/pickups/${id}/accept`),
  reject: (id, payload) => api.post(`/api/pickups/${id}/reject`, payload),
  schedule: (id, payload) => api.post(`/api/pickups/${id}/schedule`, payload),
  markPickedUp: (id, payload = {}) => api.post(`/api/pickups/${id}/mark-picked-up`, payload),
  complete: (id, payload = {}) => api.post(`/api/pickups/${id}/complete`, payload),
  updateStatus: (id, payload) => api.patch(`/api/pickups/${id}/status`, payload),
  cancel: (id, payload = {}) => api.patch(`/api/pickups/${id}/cancel`, payload),
};

export const adminAPI = {
  dashboard: () => api.get('/api/admin/dashboard'),
  analytics: () => api.get('/api/admin/analytics'),
  users: (params = {}) => api.get('/api/admin/users', { params }),
  updateUserStatus: (id, is_active) => api.patch(`/api/admin/users/${id}`, { is_active }),
  organizations: (params = {}) => api.get('/api/admin/organizations', { params }),
  verifyOrganization: (id, payload) =>
    api.patch(`/api/admin/organizations/${id}/verification`, payload),
  pickups: (params = {}) => api.get('/api/admin/pickups', { params }),
  categories: () => api.get('/api/admin/categories'),
  createCategory: (payload) => api.post('/api/admin/categories', payload),
  updateCategory: (id, payload) => api.put(`/api/admin/categories/${id}`, payload),
  deleteCategory: (id) => api.delete(`/api/admin/categories/${id}`),
};

export const notificationsAPI = {
  list: (params = {}) => api.get('/api/notifications', { params }),
  markRead: (id) => api.patch(`/api/notifications/${id}/read`),
  markAllRead: () => api.patch('/api/notifications/read-all'),
};

export default api;
