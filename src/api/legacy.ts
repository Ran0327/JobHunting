import { loadDraftDoc } from "../resumeDocs";
import { api, ApiError } from "./client";

const STATE_KEY = "tujian-state-v1";
const MIGRATION_PREFIX = "tujian-backend-migrated:";

type LegacyDraft = {
  id: string;
  label?: string;
  documentFileId?: string;
};

type LegacyResume = {
  id: string;
  name?: string;
  drafts?: LegacyDraft[];
};

type LegacyState = Record<string, unknown> & {
  profile?: Record<string, unknown> & { avatar?: string; avatarFileId?: string };
  resumes?: LegacyResume[];
  favorites?: unknown[];
  applications?: unknown[];
  shares?: unknown[];
  posts?: unknown[];
  chats?: unknown[];
};

type FileUpload = {
  fileId: string;
};

export type MigrationResult = {
  imported: boolean;
  message: string;
};

function readLegacyState(): LegacyState | null {
  try {
    const raw = localStorage.getItem(STATE_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as LegacyState;
    return parsed && typeof parsed === "object" ? parsed : null;
  } catch {
    return null;
  }
}

function hasLocalData(state: LegacyState) {
  return Boolean(
    (state.favorites?.length ?? 0) ||
      (state.applications?.length ?? 0) ||
      (state.resumes?.length ?? 0) ||
      (state.shares?.length ?? 0) ||
      (state.posts?.length ?? 0) ||
      (state.chats?.length ?? 0),
  );
}

async function uploadBlob(blob: Blob, filename: string, purpose: string) {
  const form = new FormData();
  form.append("file", blob, filename);
  form.append("purpose", purpose);
  return api.upload<FileUpload>("/files", form);
}

async function uploadAvatar(dataUrl: string) {
  const response = await fetch(dataUrl);
  const blob = await response.blob();
  const extension = blob.type.includes("png") ? "png" : blob.type.includes("webp") ? "webp" : "jpg";
  return uploadBlob(blob, `avatar.${extension}`, "avatar");
}

async function uploadDraftDoc(resumeId: string, draft: LegacyDraft, index: number) {
  const blob = await loadDraftDoc(resumeId, draft.id);
  if (!blob) return null;
  const label = (draft.label || `版本${index + 1}`).replace(/[\\/:*?"<>|]/g, " ").trim();
  return uploadBlob(blob, `${label || "resume"}.docx`, "resume_docx");
}

export async function migrateLocalState(userId: string): Promise<MigrationResult> {
  const marker = `${MIGRATION_PREFIX}${userId}`;
  if (localStorage.getItem(marker)) {
    return { imported: false, message: "本地数据已经同步过了" };
  }

  const state = readLegacyState();
  if (!state || !hasLocalData(state)) {
    return { imported: false, message: "没有检测到可同步的本地数据" };
  }

  const [resumes, applications, community, threads, favorites] = await Promise.all([
    api.get<unknown[]>("/resumes"),
    api.get<{ total: number }>("/applications?page=1&pageSize=1"),
    api.get<{ total: number }>("/community/items?page=1&pageSize=1"),
    api.get<unknown[]>("/ai/threads"),
    api.get<unknown[]>("/favorites/jobs"),
  ]);

  if (resumes.length || applications.total || community.total || threads.length || favorites.length) {
    return { imported: false, message: "云端已有数据，未重复导入本地数据" };
  }

  const profile = { ...(state.profile ?? {}) };
  if (typeof profile.avatar === "string" && profile.avatar.startsWith("data:image/")) {
    const uploaded = await uploadAvatar(profile.avatar);
    profile.avatarFileId = uploaded.fileId;
  }

  const resumesWithDocs: LegacyResume[] = [];
  for (const resume of state.resumes ?? []) {
    if (!resume || typeof resume.id !== "string") continue;
    const drafts: LegacyDraft[] = [];
    const sourceDrafts = Array.isArray(resume.drafts) ? resume.drafts : [];
    for (const [index, draft] of sourceDrafts.entries()) {
      if (!draft || typeof draft.id !== "string") continue;
      const uploaded = await uploadDraftDoc(resume.id, draft, index);
      drafts.push(uploaded ? { ...draft, documentFileId: uploaded.fileId } : draft);
    }
    resumesWithDocs.push({ ...resume, drafts });
  }

  const payload = {
    ...state,
    profile,
    resumes: resumesWithDocs,
    clientRequestId: `legacy-${userId}-v1`,
  };

  try {
    await api.post("/imports/legacy-state", payload);
    localStorage.setItem(marker, new Date().toISOString());
    return { imported: true, message: "本地数据已同步到云端" };
  } catch (err) {
    if (err instanceof ApiError && err.status === 409) {
      localStorage.setItem(marker, new Date().toISOString());
      return { imported: false, message: "云端已经存在这批数据" };
    }
    throw err;
  }
}
