import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { stages, type Application, type InterviewRound, type Stage } from "./data";
import { reindex, withStage } from "./interview";
import { useAuth } from "./auth";
import { useApp } from "./store";
import {
  applicationSummary,
  createApplication as createApplicationApi,
  createRound as createRoundApi,
  deleteRound as deleteRoundApi,
  listApplications,
  moveApplication,
  updateApplication as updateApplicationApi,
  updateRound as updateRoundApi,
  type ApiApplication,
  type ApiSummary,
} from "./api/applications";

type ProgressPatch = { viewed: boolean; stage: Stage; interviewAt?: string; interviewTime?: string };

type ApplicationsContextValue = {
  applications: Application[];
  summary: ApiSummary | null;
  loading: boolean;
  refresh: () => Promise<void>;
  findByJob: (jobId: string) => Application | undefined;
  createApplication: (input: { jobId: string; resumeId?: string; draftId?: string; nameStyleId?: string; note?: string }) => Promise<Application | null>;
  updateApplication: (id: string, input: { note?: string; nextAction?: string; whenText?: string; viewed?: boolean }) => Promise<void>;
  setStage: (id: string, stage: Stage) => void;
  markViewed: (id: string) => void;
  placeApplication: (id: string, stage: Stage, index: number) => boolean;
  syncProgress: (id: string, patch: ProgressPatch) => void;
  saveInterviewRound: (applicationId: string, round: InterviewRound) => boolean;
  removeInterviewRound: (applicationId: string, roundId: string) => void;
  moveInterviewRound: (applicationId: string, roundId: string, direction: -1 | 1) => void;
};

const ApplicationsContext = createContext<ApplicationsContextValue | null>(null);
const CODE_RANK: Record<string, number> = {
  applied: 0,
  written_test: 1,
  interview: 2,
  offer: 3,
  rejected: 4,
};

function sortApiApplications(items: ApiApplication[]) {
  return [...items].sort((a, b) => {
    const stage = (CODE_RANK[a.stage] ?? 99) - (CODE_RANK[b.stage] ?? 99);
    return stage !== 0 ? stage : a.position - b.position;
  });
}

export function ApplicationsProvider({ children }: { children: ReactNode }) {
  const { user } = useAuth();
  const { notify } = useApp();
  const [applications, setApplications] = useState<Application[]>([]);
  const [summary, setSummary] = useState<ApiSummary | null>(null);
  const [loading, setLoading] = useState(false);

  const refresh = useCallback(async () => {
    if (!user) {
      setApplications([]);
      setSummary(null);
      return;
    }
    setLoading(true);
    try {
      const [list, nextSummary] = await Promise.all([listApplications(), applicationSummary()]);
      setApplications(sortApiApplications(list.items).map((item) => {
        const app = {
          id: item.id,
          jobId: item.jobId,
          stage: item.stage,
          viewed: item.viewed,
          note: item.note,
          nextAction: item.nextAction,
          whenText: item.whenText,
          nextInterviewAt: item.nextInterviewAt,
          nextInterviewTime: item.nextInterviewTime,
          position: item.position,
          resumeId: item.resumeId,
          draftId: item.draftId,
          nameStyleId: item.nameStyleId,
          rounds: item.rounds,
        };
        return toFrontend(app);
      }));
      setSummary(nextSummary);
    } catch {
      notify("投递数据加载失败");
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

  const findByJob = useCallback((jobId: string) => applications.find((item) => item.jobId === jobId), [applications]);

  const createApplication = useCallback(
    async (input: { jobId: string; resumeId?: string; draftId?: string; nameStyleId?: string; note?: string }) => {
      try {
        const created = await createApplicationApi(input);
        await refresh();
        window.dispatchEvent(new Event("todo-data-changed"));
        notify("已记入投递");
        return created;
      } catch {
        notify("没能记入投递");
        return null;
      }
    },
    [notify, refresh],
  );

  const updateApplication = useCallback(
    async (id: string, input: { note?: string; nextAction?: string; whenText?: string; viewed?: boolean }) => {
      const before = applications;
      setApplications((prev) => prev.map((item) => (item.id === id ? { ...item, ...(input.note !== undefined ? { note: input.note } : {}), ...(input.nextAction !== undefined ? { next: input.nextAction } : {}), ...(input.whenText !== undefined ? { when: input.whenText } : {}), ...(input.viewed !== undefined ? { viewed: input.viewed } : {}) } : item)));
      try {
        await updateApplicationApi(id, input);
        await refresh();
      } catch {
        setApplications(before);
        notify("投递更新失败");
      }
    },
    [applications, notify, refresh],
  );

  const setStage = useCallback((id: string, stage: Stage) => {
    const before = applications;
    const item = before.find((row) => row.id === id);
    if (!item || item.stage === stage) return;
    setApplications((prev) => prev.map((row) => (row.id === id ? withStage(row, stage) : row)));
    void moveApplication(id, stage, 0)
      .then(refresh)
      .catch(() => {
        setApplications(before);
        notify("阶段更新失败");
      });
  }, [applications, notify, refresh]);

  const markViewed = useCallback((id: string) => {
    updateApplication(id, { viewed: true }).catch(() => undefined);
  }, [updateApplication]);

  const placeApplication = useCallback((id: string, stage: Stage, index: number) => {
    const item = applications.find((row) => row.id === id);
    if (!item) return false;
    const before = applications;
    const moved = withStage(item, stage);
    const rest = applications.filter((row) => row.id !== id);
    const grouped = Object.fromEntries(stages.map((name) => [name, rest.filter((row) => row.stage === name)])) as Record<Stage, Application[]>;
    grouped[stage].splice(Math.max(0, Math.min(index, grouped[stage].length)), 0, moved);
    setApplications(stages.flatMap((name) => grouped[name]));
    void moveApplication(id, stage, index)
      .then(refresh)
      .catch(() => {
        setApplications(before);
        notify("排序保存失败");
      });
    return true;
  }, [applications, notify, refresh]);

  const syncProgress = useCallback((id: string, patch: ProgressPatch) => {
    const item = applications.find((row) => row.id === id);
    if (!item) return;
    const previous = applications;
    let optimistic = patch.stage === item.stage ? item : withStage(item, patch.stage);
    optimistic = { ...optimistic, viewed: patch.viewed };
    if (patch.interviewAt) {
      const first = optimistic.rounds?.[0] ?? {
        id: "pending-round",
        order: 1,
        name: "第一轮面试",
        date: "",
        time: "",
        mode: "",
        interviewer: "",
        place: "",
        note: "",
        status: "待安排",
        result: "",
        review: { questions: "", answers: "", problems: "", gaps: "", feedback: "", prepare: "" },
      } as InterviewRound;
      optimistic = { ...optimistic, interviewAt: patch.interviewAt, interviewTime: patch.interviewTime || "09:00", rounds: [{ ...first, date: patch.interviewAt, time: patch.interviewTime || first.time || "09:00", status: "已安排" }, ...(optimistic.rounds?.slice(1) ?? [])] };
    }
    setApplications((prev) => prev.map((row) => (row.id === id ? optimistic : row)));

    void (async () => {
      try {
        let latest = item;
        if (patch.stage !== item.stage) {
          latest = await moveApplication(id, patch.stage, 0);
        }
        if (patch.viewed !== latest.viewed) {
          latest = await updateApplicationApi(id, { viewed: patch.viewed });
        }
        if (patch.stage === "面试" && patch.interviewAt) {
          const first = latest.rounds?.[0];
          if (!first) {
            await createRoundApi(id, {
              id: "pending",
              order: 1,
              name: "第一轮面试",
              date: patch.interviewAt,
              time: patch.interviewTime || "09:00",
              mode: "",
              interviewer: "",
              place: "",
              note: "",
              status: "已安排",
              result: "",
              review: { questions: "", answers: "", problems: "", gaps: "", feedback: "", prepare: "" },
            });
          } else {
            await updateRoundApi(id, { ...first, date: patch.interviewAt, time: patch.interviewTime || first.time || "09:00", status: "已安排" }, first.order - 1);
          }
        }
        await refresh();
      } catch {
        setApplications(previous);
        notify("进度写入失败");
      }
    })();
  }, [applications, notify, refresh]);

  const saveInterviewRound = useCallback((applicationId: string, round: InterviewRound) => {
    const item = applications.find((row) => row.id === applicationId);
    if (!item) return false;
    const before = applications;
    const rounds = [...(item.rounds ?? [])];
    const index = rounds.findIndex((row) => row.id === round.id);
    if (index >= 0) rounds[index] = round;
    else rounds.push(round);
    setApplications((prev) => prev.map((row) => (row.id === applicationId ? { ...row, rounds: reindex(rounds) } : row)));
    const existing = index >= 0;
    void (existing ? updateRoundApi(applicationId, round, round.order - 1) : createRoundApi(applicationId, round))
      .then(refresh)
      .catch(() => {
        setApplications(before);
        notify("面试轮次保存失败");
      });
    return true;
  }, [applications, notify, refresh]);

  const removeInterviewRound = useCallback((applicationId: string, roundId: string) => {
    const item = applications.find((row) => row.id === applicationId);
    if (!item) return;
    const before = applications;
    setApplications((prev) => prev.map((row) => (row.id === applicationId ? { ...row, rounds: reindex((row.rounds ?? []).filter((round) => round.id !== roundId)) } : row)));
    void deleteRoundApi(applicationId, roundId)
      .then(refresh)
      .catch(() => {
        setApplications(before);
        notify("面试轮次删除失败");
      });
  }, [applications, notify, refresh]);

  const moveInterviewRound = useCallback((applicationId: string, roundId: string, direction: -1 | 1) => {
    const item = applications.find((row) => row.id === applicationId);
    if (!item) return;
    const rounds = reindex(item.rounds ?? []);
    const index = rounds.findIndex((round) => round.id === roundId);
    const target = index + direction;
    if (index < 0 || target < 0 || target >= rounds.length) return;
    const before = applications;
    const copy = [...rounds];
    const [row] = copy.splice(index, 1);
    copy.splice(target, 0, row);
    const next = reindex(copy);
    setApplications((prev) => prev.map((app) => (app.id === applicationId ? { ...app, rounds: next } : app)));
    void Promise.all(next.map((round) => updateRoundApi(applicationId, round, round.order - 1)))
      .then(refresh)
      .catch(() => {
        setApplications(before);
        notify("面试轮次排序失败");
      });
  }, [applications, notify, refresh]);

  const value = useMemo<ApplicationsContextValue>(() => ({
    applications,
    summary,
    loading,
    refresh,
    findByJob,
    createApplication,
    updateApplication,
    setStage,
    markViewed,
    placeApplication,
    syncProgress,
    saveInterviewRound,
    removeInterviewRound,
    moveInterviewRound,
  }), [applications, summary, loading, refresh, findByJob, createApplication, updateApplication, setStage, markViewed, placeApplication, syncProgress, saveInterviewRound, removeInterviewRound, moveInterviewRound]);

  return <ApplicationsContext.Provider value={value}>{children}</ApplicationsContext.Provider>;
}

export function useApplications() {
  const ctx = useContext(ApplicationsContext);
  if (!ctx) throw new Error("useApplications 必须在 ApplicationsProvider 内使用");
  return ctx;
}

function toFrontend(item: {
  id: string;
  jobId: string;
  stage: string;
  viewed: boolean;
  note: string;
  nextAction: string;
  whenText: string;
  nextInterviewAt: string | null;
  nextInterviewTime: string | null;
  resumeId: string | null;
  draftId: string | null;
  nameStyleId: string | null;
  rounds: ApiApplication["rounds"];
}): Application {
  return {
    id: item.id,
    jobId: item.jobId,
    stage: ({ applied: "已投递", written_test: "笔试", interview: "面试", offer: "Offer", rejected: "未通过" } as Record<string, Stage>)[item.stage] ?? "已投递",
    viewed: item.viewed,
    note: item.note,
    next: item.nextAction,
    when: item.whenText || undefined,
    interviewAt: item.nextInterviewAt ?? undefined,
    interviewTime: item.nextInterviewTime?.slice(0, 5) ?? undefined,
    resumeId: item.resumeId ?? undefined,
    draftId: item.draftId ?? undefined,
    nameStyleId: item.nameStyleId ?? undefined,
    rounds: item.rounds.map((round) => ({
      id: round.id,
      order: round.position + 1,
      name: round.name,
      date: round.date ?? "",
      time: round.time?.slice(0, 5) ?? "",
      mode: ({ online: "线上", offline: "线下" } as Record<string, "线上" | "线下" | "">)[round.mode ?? ""] ?? "",
      interviewer: round.interviewer,
      place: round.place,
      note: round.note,
      status: ({ pending: "待安排", scheduled: "已安排", done: "已完成" } as Record<string, "待安排" | "已安排" | "已完成">)[round.status] ?? "待安排",
      result: ({ pending: "待反馈", passed: "通过", failed: "未通过" } as Record<string, "待反馈" | "通过" | "未通过" | "">)[round.result ?? ""] ?? "",
      review: { ...round.review },
    })),
  };
}
