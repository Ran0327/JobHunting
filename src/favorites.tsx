import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { api, ApiError } from "./api/client";
import type { Job } from "./data";
import { useAuth } from "./auth";
import { useApp } from "./store";

type FavoritesContextValue = {
  jobIds: string[];
  loading: boolean;
  isFavorite: (jobId: string) => boolean;
  toggleFavorite: (jobId: string) => Promise<void>;
  refresh: () => Promise<void>;
};

const FavoritesContext = createContext<FavoritesContextValue | null>(null);

export function FavoritesProvider({ children }: { children: ReactNode }) {
  const { user } = useAuth();
  const { notify } = useApp();
  const [jobIds, setJobIds] = useState<string[]>([]);
  const [loading, setLoading] = useState(false);
  const idsRef = useRef(jobIds);
  idsRef.current = jobIds;

  const refresh = useCallback(async () => {
    if (!user) {
      setJobIds([]);
      return;
    }
    setLoading(true);
    try {
      const jobs = await api.get<Job[]>("/favorites/jobs");
      setJobIds(jobs.map((job) => job.id));
    } catch (err) {
      if (err instanceof ApiError && err.status !== 401) {
        notify("收藏列表加载失败");
      }
      setJobIds([]);
    } finally {
      setLoading(false);
    }
  }, [user, notify]);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  useEffect(() => {
    const handler = () => { void refresh(); };
    window.addEventListener("backend-data-changed", handler);
    return () => window.removeEventListener("backend-data-changed", handler);
  }, [refresh]);

  const favoriteSet = useMemo(() => new Set(jobIds), [jobIds]);

  const toggleFavorite = useCallback(
    async (jobId: string) => {
      const before = idsRef.current;
      const has = before.includes(jobId);
      const next = has ? before.filter((id) => id !== jobId) : [jobId, ...before];
      setJobIds(next);
      try {
        if (has) {
          await api.delete(`/favorites/jobs/${jobId}`);
          notify("已取消收藏");
        } else {
          await api.put(`/favorites/jobs/${jobId}`);
          notify("已收藏");
        }
      } catch {
        setJobIds(before);
        notify("收藏操作失败，请稍后再试");
      }
    },
    [notify],
  );

  const value = useMemo<FavoritesContextValue>(
    () => ({
      jobIds,
      loading,
      isFavorite: (jobId: string) => favoriteSet.has(jobId),
      toggleFavorite,
      refresh,
    }),
    [jobIds, loading, favoriteSet, toggleFavorite, refresh],
  );

  return <FavoritesContext.Provider value={value}>{children}</FavoritesContext.Provider>;
}

export function useFavorites() {
  const ctx = useContext(FavoritesContext);
  if (!ctx) throw new Error("useFavorites 必须在 FavoritesProvider 内使用");
  return ctx;
}
