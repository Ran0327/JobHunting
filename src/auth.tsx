import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { Navigate, useLocation } from "react-router-dom";
import { api, ApiError } from "./api/client";
import type { MeResponse } from "./api/types";

type AuthContextValue = {
  user: MeResponse["user"] | null;
  profile: MeResponse["profile"] | null;
  preferences: MeResponse["preferences"] | null;
  loading: boolean;
  error: string;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string, name: string) => Promise<void>;
  logout: () => Promise<void>;
  refresh: () => Promise<void>;
};

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [account, setAccount] = useState<MeResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const refresh = useCallback(async () => {
    try {
      const next = await api.get<MeResponse>("/auth/me");
      setAccount(next);
      setError("");
    } catch (err) {
      setAccount(null);
      if (err instanceof ApiError && err.status !== 401) {
        setError(err.message);
      }
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  const login = useCallback(async (email: string, password: string) => {
    const next = await api.post<MeResponse>("/auth/login", { email, password });
    setAccount(next);
    setError("");
    setLoading(false);
  }, []);

  const register = useCallback(async (email: string, password: string, name: string) => {
    const next = await api.post<MeResponse>("/auth/register", { email, password, name });
    setAccount(next);
    setError("");
    setLoading(false);
  }, []);

  const logout = useCallback(async () => {
    try {
      await api.post("/auth/logout");
    } finally {
      setAccount(null);
      setError("");
    }
  }, []);

  const value = useMemo<AuthContextValue>(
    () => ({
      user: account?.user ?? null,
      profile: account?.profile ?? null,
      preferences: account?.preferences ?? null,
      loading,
      error,
      login,
      register,
      logout,
      refresh,
    }),
    [account, loading, error, login, register, logout, refresh],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth 必须在 AuthProvider 内使用");
  return ctx;
}

export function RequireAuth({ children }: { children: ReactNode }) {
  const { user, loading } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <div className="auth-gate">
        <div className="auth-card card glass-read">
          <span className="auth-mark">职</span>
          <strong>正在验证登录状态</strong>
          <p className="hint">请稍等，正在连接后端服务。</p>
        </div>
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  }

  return <>{children}</>;
}
