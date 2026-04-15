// src/context/AuthContext.jsx — v3 (Fixed + Login Tracking Aware)
import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import axios from 'axios';

const AuthContext = createContext(null);

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

// ── Unified token key (single source of truth) ────────────────
const TOKEN_KEY = 'voxmind_token';
const USER_KEY  = 'voxmind_user';

// ── Map HTTP status/detail → human-readable message ──────────
function friendlyError(err) {
  // Network error (backend not running)
  if (!err.response) {
    return 'Cannot reach server. Please ensure the backend is running on port 8000.';
  }

  const status = err.response?.status;
  const detail = err.response?.data?.detail;

  // Use backend's specific message when available
  if (detail && typeof detail === 'string') return detail;
  if (detail && Array.isArray(detail)) return detail.map(d => d.msg).join('. ');

  // Fallback by status code
  const MAP = {
    400: 'Invalid request. Please check your input.',
    401: 'Incorrect password. Please try again.',
    403: 'Access denied.',
    404: 'No account found with this email address.',
    409: 'An account with this email already exists. Please sign in.',
    422: 'Invalid data format. Please check your input.',
    429: 'Too many attempts. Please wait a moment.',
    500: 'Server error. Please try again shortly.',
    503: 'Database unavailable. Please try again in a moment.',
  };
  return MAP[status] || `Unexpected error (${status}). Please try again.`;
}

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try { return JSON.parse(localStorage.getItem(USER_KEY) || 'null'); } catch { return null; }
  });
  const [token, setToken] = useState(() => localStorage.getItem(TOKEN_KEY) || null);
  const [loading, setLoading] = useState(true);

  // ── Sync token → axios headers + localStorage ─────────────
  useEffect(() => {
    if (token) {
      axios.defaults.headers.common['Authorization'] = `Bearer ${token}`;
      localStorage.setItem(TOKEN_KEY, token);
    } else {
      delete axios.defaults.headers.common['Authorization'];
      localStorage.removeItem(TOKEN_KEY);
      localStorage.removeItem(USER_KEY);
    }
  }, [token]);

  // ── Restore session from stored token on load ─────────────
  useEffect(() => {
    const restore = async () => {
      const stored = localStorage.getItem(TOKEN_KEY);
      if (stored) {
        // Set header immediately before making the request
        axios.defaults.headers.common['Authorization'] = `Bearer ${stored}`;
        try {
          const res = await axios.get(`${API_URL}/api/auth/me`);
          const me = res.data;
          const userObj = {
            user_id: me.user_id,
            email:   me.email,
            name:    me.name,
            is_demo: me.is_demo,
          };
          setUser(userObj);
          setToken(stored);
          localStorage.setItem(USER_KEY, JSON.stringify(userObj));
        } catch (err) {
          console.warn('[AuthContext] Token restore failed:', err.response?.status);
          // Only clear if token is explicitly invalid (401/403), not network errors
          if (err.response?.status === 401 || err.response?.status === 403) {
            setToken(null);
            setUser(null);
          }
        }
      }
      setLoading(false);
    };
    restore();
  }, []); // eslint-disable-line

  // ── Helpers ───────────────────────────────────────────────
  const _handleAuthResponse = useCallback((data) => {
    const userObj = {
      user_id: data.user_id,
      email:   data.email,
      name:    data.name || data.email?.split('@')[0] || 'User',
      is_demo: data.is_demo || false,
    };
    setToken(data.access_token);
    setUser(userObj);
    localStorage.setItem(USER_KEY, JSON.stringify(userObj));
    console.info('[AuthContext] Logged in:', userObj.email);
    return userObj;
  }, []);

  // ── Signup ─────────────────────────────────────────────────
  const signup = useCallback(async (email, password, name) => {
    console.info('[Auth] Signing up:', email);
    try {
      const res = await axios.post(
        `${API_URL}/api/auth/signup`,
        { email, password, name },
        { headers: { 'Content-Type': 'application/json' } }
      );
      return _handleAuthResponse(res.data);
    } catch (err) {
      console.error('[Auth] Signup error:', err.response?.status, err.response?.data);
      throw new Error(friendlyError(err));
    }
  }, [_handleAuthResponse]);

  // ── Login ──────────────────────────────────────────────────
  const login = useCallback(async (email, password) => {
    console.info('[Auth] Logging in:', email);
    try {
      const res = await axios.post(
        `${API_URL}/api/auth/login`,
        { email, password },
        { headers: { 'Content-Type': 'application/json' } }
      );
      return _handleAuthResponse(res.data);
    } catch (err) {
      console.error('[Auth] Login error:', err.response?.status, err.response?.data);
      throw new Error(friendlyError(err));
    }
  }, [_handleAuthResponse]);

  // ── Demo login shortcut ────────────────────────────────────
  const loginDemo = useCallback(async () => {
    return login('demo@voxmind.ai', 'Demo@12345');
  }, [login]);

  // ── Logout ─────────────────────────────────────────────────
  const logout = useCallback(() => {
    setToken(null);
    setUser(null);
    delete axios.defaults.headers.common['Authorization'];
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(USER_KEY);
    console.info('[Auth] Logged out');
  }, []);

  return (
    <AuthContext.Provider value={{ user, token, loading, signup, login, loginDemo, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within AuthProvider');
  return ctx;
};
