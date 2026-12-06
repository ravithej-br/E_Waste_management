import React, { createContext, useContext, useEffect, useState, useCallback } from 'react';
import { authAPI } from '../services/api';

const AuthContext = createContext(null);

export function normalizeRole(role) {
  const r = (role || '').toLowerCase();
  if (r === 'vendor' || r === 'organization') return 'organization';
  return r;
}

export function getDashboardPathForRole(role) {
  const norm = normalizeRole(role);
  if (norm === 'admin') return '/admin/dashboard';
  if (norm === 'organization') return '/organization/dashboard';
  return '/user/dashboard';
}

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try {
      const saved = localStorage.getItem('ecoscan_user');
      return saved ? JSON.parse(saved) : null;
    } catch {
      return null;
    }
  });
  const [token, setToken] = useState(() => localStorage.getItem('ecoscan_token'));
  const [loading, setLoading] = useState(Boolean(localStorage.getItem('ecoscan_token')));

  const refreshProfile = useCallback(async ({ throwOnError = false } = {}) => {
    const activeToken = localStorage.getItem('ecoscan_token');
    if (!activeToken) {
      setUser(null);
      setLoading(false);
      return null;
    }
    try {
      const { data } = await authAPI.me();
      setUser(data);
      localStorage.setItem('ecoscan_user', JSON.stringify(data));
      return data;
    } catch (error) {
      localStorage.removeItem('ecoscan_token');
      localStorage.removeItem('ecoscan_user');
      setToken(null);
      setUser(null);
      if (throwOnError) throw error;
      return null;
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshProfile();
  }, [refreshProfile]);

  const establishSession = async (data) => {
    localStorage.setItem('ecoscan_token', data.access_token);
    setToken(data.access_token);
    try {
      const profile = await refreshProfile({ throwOnError: true });
      if (!profile) {
        throw new Error('The authenticated profile response was empty.');
      }
      return profile;
    } catch (cause) {
      localStorage.removeItem('ecoscan_token');
      localStorage.removeItem('ecoscan_user');
      setToken(null);
      setUser(null);
      const error = new Error('Authentication succeeded, but the account profile could not be loaded.');
      error.code = 'PROFILE_LOAD_FAILED';
      error.cause = cause;
      throw error;
    }
  };

  const login = async (emailOrUsername, password) => {
    const { data } = await authAPI.login({
      email_or_username: emailOrUsername,
      password,
    });
    return establishSession(data);
  };

  const register = async (payload) => {
    const { data } = await authAPI.register(payload);
    return establishSession(data);
  };

  const logout = () => {
    localStorage.removeItem('ecoscan_token');
    localStorage.removeItem('ecoscan_user');
    setToken(null);
    setUser(null);
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        loading,
        isAuthenticated: Boolean(user && token),
        role: normalizeRole(user?.role),
        login,
        register,
        logout,
        refreshProfile,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
