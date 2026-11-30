import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import type { ResumeVersion } from "./data";
import { api } from "./api/client";
import {
  createDraft,
  createResume as createResumeApi,
  deleteDraft as deleteDraftApi,
  fetchResumes,
  shareResume as shareResumeApi,
  updateDraft,
  updateResume as updateResumeApi,
  uploadDocx,
} from "./api/resumes";
import { useAuth } from "./auth";
import { useApp } from "./store";

type ResumeInput = Partial<Pick<ResumeVersion, "name" | "target" | "blurb" | "summary">>;

type ResumesContextValue = {
  resumes: ResumeVersion[];
  currentResumeId: string;
  currentDraftId: string;
  loading: boolean;
  refresh: () => Promise<void>;
  setResume: (id: string) => void;
  setDraft: (id: string) => void;
  updateResume: (id: string, patch: ResumeInput) => void;
  createResume: (name: string, target?: string) => Promise<ResumeVersion | null>;
  deleteDraft: (draftId: string) => Promise<boolean>;
  addDraft: (options?: { fileId?: string; body?: string; label?: string }) => Promise<string | null>;
  importDraft: (fileId: string, body: string) => Promise<string | null>;
  saveDraft: (bodyText: string, fileId?: string) => Promise<boolean>;
  shareResume: (excerpt: string, draftId: string) => Promise<boolean>;
};

const ResumesContext = createContext<ResumesContextValue | null>(null);

export function ResumesProvider({ children }: { children: ReactNode }) {
  const { user, preferences } = useAuth();
  const { notify } = useApp();
  const [resumes, setResumes] = useState<ResumeVersion[]>([]);
  const [currentResumeId, setCurrentResumeId] = useState("");
  const [currentDraftId, setCurrentDraftId] = useState("");
  const [loading, setLoading] = useState(false);
  const draftByResume = useRef<Record<string, string>>({});
  const patchTimers = useRef<Record<string, number>>({});
  const currentResumeRef = useRef(currentResumeId);
  const currentDraftRef = useRef(currentDraftId);
  currentResumeRef.current = currentResumeId;
  currentDraftRef.current = currentDraftId;

  const choose = useCallback((items: ResumeVersion[], preferredResume?: string, preferredDraft?: string) => {
    const resume = items.find((item) => item.id === preferredResume) ?? items[0];
    if (!resume) {
      setCurrentResumeId("");
      setCurrentDraftId("");
      return;
    }
    const draft = resume.drafts?.find((item) => item.id === preferredDraft)
      ?? resume.drafts?.find((item) => item.id === draftByResume.current[resume.id])
      ?? resume.drafts?.[0];
    setCurrentResumeId(resume.id);
    setCurrentDraftId(draft?.id ?? "");
    if (draft) draftByResume.current[resume.id] = draft.id;
  }, []);

  const refresh = useCallback(async () => {
    if (!user) {
      setResumes([]);
      choose([]);
      return;
    }
    setLoading(true);
    try {
      const items = await fetchResumes();
      setResumes(items);
      choose(
        items,
        currentResumeRef.current || preferences?.currentResumeId || undefined,
        currentDraftRef.current || preferences?.currentDraftId || undefined,
      );
    } catch {
      notify("简历数据加载失败");
    } finally {
      setLoading(false);
    }
  }, [user, preferences, choose, notify]);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  useEffect(() => {
    const handler = () => { void refresh(); };
    window.addEventListener("backend-data-changed", handler);
    return () => window.removeEventListener("backend-data-changed", handler);
  }, [refresh]);

  useEffect(() => () => {
    for (const timer of Object.values(patchTimers.current)) window.clearTimeout(timer);
  }, []);

  const persistSelection = useCallback((resumeId: string, draftId: string) => {
    void api.patch("/me/preferences", {
      currentResumeId: resumeId || null,
      currentDraftId: draftId || null,
    }).catch(() => undefined);
  }, []);

  const setResume = useCallback((id: string) => {
    const resume = resumes.find((item) => item.id === id);
    if (!resume) return;
    const draft = resume.drafts?.find((item) => item.id === draftByResume.current[id]) ?? resume.drafts?.[0];
    setCurrentResumeId(id);
    setCurrentDraftId(draft?.id ?? "");
    if (draft) draftByResume.current[id] = draft.id;
    persistSelection(id, draft?.id ?? "");
  }, [resumes, persistSelection]);

  const setDraft = useCallback((id: string) => {
    setCurrentDraftId(id);
    if (currentResumeId) draftByResume.current[currentResumeId] = id;
    persistSelection(currentResumeId, id);
  }, [currentResumeId, persistSelection]);

  const updateResume = useCallback((id: string, patch: ResumeInput) => {
    setResumes((prev) => prev.map((item) => (item.id === id ? { ...item, ...patch } : item)));
    if (patchTimers.current[id]) window.clearTimeout(patchTimers.current[id]);
    patchTimers.current[id] = window.setTimeout(() => {
      void updateResumeApi(id, patch)
        .then((updated) => {
          setResumes((prev) => prev.map((item) => (item.id === id ? { ...item, ...updated } : item)));
        })
        .catch(() => notify("简历信息保存失败"));
    }, 500);
  }, [notify]);

  const createResume = useCallback(async (name: string, target?: string) => {
    try {
      const created = await createResumeApi(name, target);
      await refresh();
      setCurrentResumeId(created.id);
      const draftId = created.drafts?.[0]?.id ?? "";
      setCurrentDraftId(draftId);
      if (draftId) draftByResume.current[created.id] = draftId;
      persistSelection(created.id, draftId);
      notify(`已创建「${name}」`);
      return created;
    } catch {
      notify("创建简历失败");
      return null;
    }
  }, [refresh, notify, persistSelection]);

  const deleteDraft = useCallback(async (draftId: string) => {
    if (!currentResumeId) return false;
    try {
      await deleteDraftApi(currentResumeId, draftId);
      await refresh();
      notify("已删除这个版本");
      return true;
    } catch {
      notify("至少保留一个简历版本");
      return false;
    }
  }, [currentResumeId, refresh, notify]);

  const addDraft = useCallback(async (options?: { fileId?: string; body?: string; label?: string }) => {
    if (!currentResumeId) return null;
    try {
      const draft = await createDraft(currentResumeId, {
        label: options?.label,
        fromDraftId: currentDraftId || undefined,
        documentFileId: options?.fileId,
        bodyText: options?.body,
      });
      await refresh();
      setCurrentDraftId(draft.id);
      draftByResume.current[currentResumeId] = draft.id;
      persistSelection(currentResumeId, draft.id);
      return draft.id;
    } catch {
      notify("没能复制当前版本");
      return null;
    }
  }, [currentResumeId, currentDraftId, refresh, notify, persistSelection]);

  const importDraft = useCallback(async (fileId: string, body: string) => {
    if (!currentResumeId) return null;
    try {
      const draft = await createDraft(currentResumeId, {
        label: "导入 Word",
        documentFileId: fileId,
        bodyText: body,
        sections: [],
      });
      await refresh();
      setCurrentDraftId(draft.id);
      draftByResume.current[currentResumeId] = draft.id;
      persistSelection(currentResumeId, draft.id);
      notify("已导入为新的简历版本，原版本未改动");
      return draft.id;
    } catch {
      notify("这份 Word 没能导入，请检查文件是否完整");
      return null;
    }
  }, [currentResumeId, refresh, notify, persistSelection]);

  const saveDraft = useCallback(async (bodyText: string, fileId?: string) => {
    if (!currentResumeId || !currentDraftId) return false;
    try {
      await updateDraft(currentResumeId, currentDraftId, {
        bodyText,
        documentFileId: fileId,
      });
      await refresh();
      return true;
    } catch {
      notify("没能保存这份简历，请重试");
      return false;
    }
  }, [currentResumeId, currentDraftId, refresh, notify]);

  const shareResume = useCallback(async (excerpt: string, draftId: string) => {
    if (!currentResumeId) return false;
    try {
      await shareResumeApi(currentResumeId, draftId, excerpt);
      window.dispatchEvent(new Event("backend-data-changed"));
      notify("已分享到社区");
      return true;
    } catch {
      notify("分享失败，请稍后再试");
      return false;
    }
  }, [currentResumeId, notify]);

  const value = useMemo<ResumesContextValue>(() => ({
    resumes,
    currentResumeId,
    currentDraftId,
    loading,
    refresh,
    setResume,
    setDraft,
    updateResume,
    createResume,
    deleteDraft,
    addDraft,
    importDraft,
    saveDraft,
    shareResume,
  }), [resumes, currentResumeId, currentDraftId, loading, refresh, setResume, setDraft, updateResume, createResume, deleteDraft, addDraft, importDraft, saveDraft, shareResume]);

  return <ResumesContext.Provider value={value}>{children}</ResumesContext.Provider>;
}

export function useResumes() {
  const ctx = useContext(ResumesContext);
  if (!ctx) throw new Error("useResumes 必须在 ResumesProvider 内使用");
  return ctx;
}

export { uploadDocx };
