import { api } from "./client";

export type TodoKind = "manual" | "apply";

export type ApiTodo = {
  id: string;
  date: string;
  title: string;
  kind: TodoKind;
  targetCount: number;
  manualCount: number;
  currentCount: number;
  done: boolean;
  note: string;
  position: number;
  createdAt: string | null;
  updatedAt: string | null;
};

export type ApiTodoSummary = {
  total: number;
  done: number;
  pending: number;
  rate: number;
  siteApplied: number;
};

export type ApiTodoDay = {
  date: string;
  items: ApiTodo[];
  summary: ApiTodoSummary;
};

export type ApiTodoSuggestion = {
  key: string;
  title: string;
  reason: string;
  kind: TodoKind;
  targetCount: number;
  source: string;
};

export function listTodayTodos() {
  return api.get<ApiTodoDay>("/todos/today");
}

export function createTodo(input: {
  title: string;
  kind?: TodoKind;
  targetCount?: number;
  manualCount?: number;
  note?: string;
  date?: string;
}) {
  return api.post<ApiTodo>("/todos", input);
}

export function updateTodo(
  id: string,
  input: Partial<{ title: string; targetCount: number; manualCount: number; done: boolean; note: string }>,
) {
  return api.patch<ApiTodo>(`/todos/${id}`, input);
}

export function deleteTodo(id: string) {
  return api.delete(`/todos/${id}`);
}

export function listTodoSuggestions() {
  return api.get<ApiTodoSuggestion[]>("/todos/suggestions");
}
