import type { MaterialTask, ResumeDraft, ResumeSection, ResumeVersion } from "../data";
import { api } from "./client";

export type ApiSection = {
  title: string;
  beforeText: string;
  afterText: string;
};

export type ApiDraft = {
  id: string;
  label: string;
  summary: string;
  source: string;
  createdAt: string | null;
  updatedAt: string | null;
  wordCount: number;
  bodyText: string | null;
  documentFileId: string | null;
  documentUpdatedAt: string | null;
  sections: ApiSection[];
};

export type ApiTask = {
  taskKey: string;
  title: string;
  detail: string;
  done: boolean;
};

export type ApiResume = {
  id: string;
  name: string;
  target: string;
  blurb: string;
  summary: string;
  status: string;
  drafts: ApiDraft[];
  tasks: ApiTask[];
};

export type ApiResumeSummary = Omit<ApiResume, "drafts"> & {
  drafts: { id: string; label: string; summary: string; source: string; updatedAt: string | null }[];
};

function savedAt(value: string | null) {
  if (!value) return "编辑记录";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "编辑记录";
  return `${date.getMonth() + 1} 月 ${date.getDate()} 日`;
}

function toSection(section: ApiSection): ResumeSection {
  return {
    title: section.title,
    before: section.beforeText,
    after: section.afterText,
  };
}

export function toDraft(draft: ApiDraft): ResumeDraft {
  return {
    id: draft.id,
    label: draft.label,
    savedAt: savedAt(draft.updatedAt),
    summary: draft.summary,
    sections: draft.sections.map(toSection),
    body: draft.bodyText ?? undefined,
    documentFileId: draft.documentFileId ?? undefined,
  };
}

export function toResume(resume: ApiResume): ResumeVersion {
  const drafts = resume.drafts.map(toDraft);
  return {
    id: resume.id,
    name: resume.name,
    target: resume.target,
    blurb: resume.blurb,
    summary: resume.summary,
    sections: drafts[0]?.sections ?? [],
    tasks: resume.tasks.map((task): MaterialTask => ({
      id: task.taskKey,
      title: task.title,
      detail: task.detail,
      done: task.done,
    })),
    drafts,
  };
}

export async function fetchResumes(): Promise<ResumeVersion[]> {
  const summaries = await api.get<ApiResumeSummary[]>("/resumes");
  const details = await Promise.all(
    summaries.map((item) => api.get<ApiResume>(`/resumes/${item.id}`)),
  );
  return details.map(toResume);
}

export async function createResume(name: string, target?: string): Promise<ResumeVersion> {
  const resume = await api.post<ApiResume>("/resumes", { name, target });
  return toResume(resume);
}

export async function updateResume(
  id: string,
  input: Partial<Pick<ResumeVersion, "name" | "target" | "blurb" | "summary">>,
): Promise<ResumeVersion> {
  const resume = await api.patch<ApiResume>(`/resumes/${id}`, input);
  return toResume(resume);
}

export async function createDraft(
  resumeId: string,
  input: {
    label?: string;
    fromDraftId?: string;
    documentFileId?: string;
    bodyText?: string;
    summary?: string;
    sections?: ResumeSection[];
  },
): Promise<ResumeDraft> {
  const draft = await api.post<ApiDraft>(`/resumes/${resumeId}/drafts`, {
    ...input,
    sections: input.sections?.map((section) => ({
      title: section.title,
      beforeText: section.before,
      afterText: section.after,
    })),
  });
  return toDraft(draft);
}

export async function updateDraft(
  resumeId: string,
  draftId: string,
  input: {
    label?: string;
    summary?: string;
    bodyText?: string;
    documentFileId?: string;
    sections?: ResumeSection[];
  },
): Promise<ResumeDraft> {
  const draft = await api.patch<ApiDraft>(`/resumes/${resumeId}/drafts/${draftId}`, {
    ...input,
    sections: input.sections?.map((section) => ({
      title: section.title,
      beforeText: section.before,
      afterText: section.after,
    })),
  });
  return toDraft(draft);
}

export async function deleteDraft(resumeId: string, draftId: string) {
  await api.delete(`/resumes/${resumeId}/drafts/${draftId}`);
}

export async function uploadDocx(blob: Blob, filename: string) {
  const form = new FormData();
  form.append("file", blob, filename);
  form.append("purpose", "resume_docx");
  return api.upload<{ fileId: string }>("/files", form);
}

export async function downloadDocx(fileId: string) {
  const response = await fetch(`/api/v1/files/${fileId}/download`, { credentials: "include" });
  if (!response.ok) throw new Error("简历文件读取失败");
  return response.blob();
}

export async function shareResume(resumeId: string, draftId: string, excerpt: string) {
  return api.post("/community/shares", {
    resumeId,
    draftId,
    excerpt,
    clientRequestId: crypto.randomUUID(),
  });
}
