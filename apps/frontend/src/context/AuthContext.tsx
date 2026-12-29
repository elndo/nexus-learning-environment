import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from 'react';
import { ApiError, apiRequest } from '../lib/api';
import { clearAllOfflineCaches } from '../lib/offlinePacks';
import type { RoleName } from '../types/nexus';

export interface AuthUser {
  id: number;
  username: string;
  email: string;
  display_name: string;
  roles: RoleName[];
  is_active: boolean;
}

interface AuthContextValue {
  user: AuthUser | null;
  loading: boolean;
  backendOnline: boolean;
  needsSetup: boolean;
  refresh: () => Promise<void>;
  login: (username: string, password: string) => Promise<void>;
  register: (payload: {
    username: string;
    email: string;
    display_name: string;
    password: string;
  }) => Promise<void>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [loading, setLoading] = useState(true);
  const [backendOnline, setBackendOnline] = useState(false);
  const [needsSetup, setNeedsSetup] = useState(false);

  const refresh = useCallback(async () => {
    setLoading(true);
    try {
      await apiRequest('/api/health');
      setBackendOnline(true);
      const bootstrap = await apiRequest<{ needs_setup: boolean }>('/api/auth/bootstrap-status');
      setNeedsSetup(bootstrap.needs_setup);
      try {
        const me = await apiRequest<AuthUser>('/api/auth/me');
        setUser(me);
      } catch (err) {
        if (err instanceof ApiError && err.status === 401) {
          setUser(null);
        }
      }
    } catch {
      setBackendOnline(false);
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  const login = useCallback(async (username: string, password: string) => {
    const res = await apiRequest<{ user: AuthUser }>('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ username, password }),
    });
    setUser(res.user);
    setNeedsSetup(false);
  }, []);

  const register = useCallback(
    async (payload: { username: string; email: string; display_name: string; password: string }) => {
      const res = await apiRequest<{ user: AuthUser }>('/api/auth/register', {
        method: 'POST',
        body: JSON.stringify(payload),
      });
      setUser(res.user);
      setNeedsSetup(false);
    },
    [],
  );

  const logout = useCallback(async () => {
    try {
      await apiRequest('/api/auth/logout', { method: 'POST' });
    } finally {
      await clearAllOfflineCaches().catch(() => {});
      setUser(null);
      window.location.href = '/login';
    }
  }, []);

  return (
    <AuthContext.Provider
      value={{ user, loading, backendOnline, needsSetup, refresh, login, register, logout }}
    >
      {children}
    </AuthContext.Provider>
  );
}

// eslint-disable-next-line react-refresh/only-export-components
export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    return {
      user: null,
      loading: false,
      backendOnline: false,
      needsSetup: false,
      refresh: async () => {},
      login: async () => {},
      register: async () => {},
      logout: async () => {},
    };
  }
  return ctx;
}
