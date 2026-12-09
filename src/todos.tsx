import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { useAuth } from "./auth";
import { useApp } from "./store";
import {
  createTodo as createTodoApi,
  deleteTodo as deleteTodoApi,
  listTodoSuggestions,
  listTodayTodos,
  updateTodo as updateTodoApi,
  type ApiTodo,
  type ApiTodoDay,
  type ApiTodoSuggestion,
  type TodoKind,
} from "./api/todos";

type TodoContextValue = {
  day: ApiTodoDay | null;
  loading: boolean;
  panelOpen: boolean;
  selected: ApiTodo | null;
  suggestions: ApiTodoSuggestion[];
  suggestionsLoading: boolean;
  refresh: () => Promise<void>;
  openPanel: () => void;
  closePanel: () => void;
  openTodo: (id: string) => void;
  closeTodo: () => void;
  loadSuggestions: () => Promise<void>;
  addTodo: (input: { title: string; kind?: TodoKind; targetCount?: number; note?: string }) => Promise<ApiTodo | null>;
  saveTodo: (id: string, input: Partial<{ title: string; targetCount: number; manualCount: number; done: boolean; note: string }>) => Promise<boolean>;
  removeTodo: (id: string) => Promise<void>;
  toggleTodo: (todo: ApiTodo) => Promise<void>;
};

const TodoContext = createContext<TodoContextValue | null>(null);

export function TodosProvider({ children }: { children: ReactNode }) {
  const { user } = useAuth();
  const { notify } = useApp();
  const [day, setDay] = useState<ApiTodoDay | null>(null);
  const [loading, setLoading] = useState(false);
  const [panelOpen, setPanelOpen] = useState(false);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [suggestions, setSuggestions] = useState<ApiTodoSuggestion[]>([]);
  const [suggestionsLoading, setSuggestionsLoading] = useState(false);

  const refresh = useCallback(async () => {
    if (!user) {
      setDay(null);
      return;
    }
    setLoading(true);
    try {
      setDay(await listTodayTodos());
    } catch {
      notify("今日待办加载失败");
    } finally {
      setLoading(false);
    }
  }, [user, notify]);

  const loadSuggestions = useCallback(async () => {
    if (!user) {
      setSuggestions([]);
      return;
    }
    setSuggestionsLoading(true);
    try {
      setSuggestions(await listTodoSuggestions());
    } catch {
      setSuggestions([]);
    } finally {
      setSuggestionsLoading(false);
    }
  }, [user]);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  useEffect(() => {
    const handler = () => { void refresh(); };
    window.addEventListener("backend-data-changed", handler);
    window.addEventListener("todo-data-changed", handler);
    return () => {
      window.removeEventListener("backend-data-changed", handler);
      window.removeEventListener("todo-data-changed", handler);
    };
  }, [refresh]);

  const selected = useMemo(
    () => day?.items.find((item) => item.id === selectedId) ?? null,
    [day, selectedId],
  );

  const openPanel = useCallback(() => {
    setPanelOpen(true);
    void refresh();
    void loadSuggestions();
  }, [refresh, loadSuggestions]);

  const closePanel = useCallback(() => {
    setPanelOpen(false);
    setSelectedId(null);
  }, []);

  const openTodo = useCallback((id: string) => {
    setSelectedId(id);
  }, []);

  const closeTodo = useCallback(() => setSelectedId(null), []);

  const addTodo = useCallback(
    async (input: { title: string; kind?: TodoKind; targetCount?: number; note?: string }) => {
      try {
        const created = await createTodoApi({ ...input, targetCount: input.targetCount ?? 1 });
        await refresh();
        notify("已加入今日待办");
        return created;
      } catch {
        notify("待办添加失败");
        return null;
      }
    },
    [notify, refresh],
  );

  const saveTodo = useCallback(
    async (id: string, input: Partial<{ title: string; targetCount: number; manualCount: number; done: boolean; note: string }>) => {
      try {
        await updateTodoApi(id, input);
        await refresh();
        notify("待办已更新");
        return true;
      } catch {
        notify("待办更新失败");
        return false;
      }
    },
    [notify, refresh],
  );

  const removeTodo = useCallback(
    async (id: string) => {
      try {
        await deleteTodoApi(id);
        setSelectedId(null);
        await refresh();
        notify("待办已删除");
      } catch {
        notify("待办删除失败");
      }
    },
    [notify, refresh],
  );

  const toggleTodo = useCallback(
    async (todo: ApiTodo) => {
      if (todo.kind === "apply") return;
      await saveTodo(todo.id, { done: !todo.done });
    },
    [saveTodo],
  );

  const value = useMemo<TodoContextValue>(
    () => ({
      day,
      loading,
      panelOpen,
      selected,
      suggestions,
      suggestionsLoading,
      refresh,
      openPanel,
      closePanel,
      openTodo,
      closeTodo,
      loadSuggestions,
      addTodo,
      saveTodo,
      removeTodo,
      toggleTodo,
    }),
    [
      day,
      loading,
      panelOpen,
      selected,
      suggestions,
      suggestionsLoading,
      refresh,
      openPanel,
      closePanel,
      openTodo,
      closeTodo,
      loadSuggestions,
      addTodo,
      saveTodo,
      removeTodo,
      toggleTodo,
    ],
  );

  return <TodoContext.Provider value={value}>{children}</TodoContext.Provider>;
}

export function useTodos() {
  const ctx = useContext(TodoContext);
  if (!ctx) throw new Error("useTodos 必须在 TodosProvider 内使用");
  return ctx;
}
