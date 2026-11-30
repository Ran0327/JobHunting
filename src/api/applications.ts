import type { Application, InterviewMode, InterviewRound, InterviewRoundResult, InterviewRoundStatus, Stage } from "../data";
import { api } from "./client";

export type ApiReview = {
  questions: string;
  answers: string;
  problems: string;
  gaps: string;
  feedback: string;
  prepare: string;
};

export type ApiRound = {
  id: string;
  position: number;
  name: string;
  date: string | null;
  time: string | null;
  mode: string | null;
  interviewer: string;
  place: string;
  note: string;
  status: string;
  result: string | null;
  review: ApiReview;
};

export type ApiApplication = {
  id: string;
  jobId: string;
  stage: string;
  viewed: boolean;
  note: string;
  nextAction: string;
  whenText: string;
  nextInterviewAt: string | null;
  nextInterviewTime: string | null;
  position: number;
  resumeId: string | null;
  draftId: string | null;
  nameStyleId: string | null;
  resumeName: string | null;
  draftLabel: string | null;
  fileName: string | null;
  rounds: ApiRound[];
};

export type ApiApplicationList = {
  items: ApiApplication[];
  total: number;
  page: number;
  pageSize: number;
};

export type ApiSummary = {
  total: number;
  active: number;
  offers: number;
  counts: Record<string, number>;
  upcomingInterviews: { applicationId: string; jobId: string | null; company: string | null; title: string | null; roundName: string; date: string | null; time: string | null }[];
};

const STAGE_TO_CN: Record<string, Stage> = {
  applied: "已投递",
  written_test: "笔试",
  interview: "面试",
  offer: "Offer",
  rejected: "未通过",
};
const CN_TO_STAGE: Record<Stage, string> = {
  已投递: "applied",
  笔试: "written_test",
  面试: "interview",
  Offer: "offer",
  未通过: "rejected",
};
const ROUND_STATUS_TO_CN: Record<string, InterviewRoundStatus> = {
  pending: "待安排",
  scheduled: "已安排",
  done: "已完成",
};
const CN_TO_ROUND_STATUS: Record<InterviewRoundStatus, string> = {
  待安排: "pending",
  已安排: "scheduled",
  已完成: "done",
};
const ROUND_RESULT_TO_CN: Record<string, InterviewRoundResult> = {
  pending: "待反馈",
  passed: "通过",
  failed: "未通过",
};
const CN_TO_ROUND_RESULT: Record<InterviewRoundResult, string> = {
  待反馈: "pending",
  通过: "passed",
  未通过: "failed",
};
const MODE_TO_CN: Record<string, InterviewMode> = { online: "线上", offline: "线下" };
const CN_TO_MODE: Record<InterviewMode, string> = { 线上: "online", 线下: "offline" };

export function toApplication(item: ApiApplication): Application {
  return {
    id: item.id,
    jobId: item.jobId,
    stage: STAGE_TO_CN[item.stage] ?? "已投递",
    viewed: item.viewed,
    note: item.note,
    next: item.nextAction,
    when: item.whenText || undefined,
    interviewAt: item.nextInterviewAt ?? undefined,
    interviewTime: item.nextInterviewTime?.slice(0, 5) ?? undefined,
    resumeId: item.resumeId ?? undefined,
    draftId: item.draftId ?? undefined,
    nameStyleId: item.nameStyleId ?? undefined,
    rounds: [...item.rounds]
      .sort((a, b) => a.position - b.position)
      .map((round) => ({
        id: round.id,
        order: round.position + 1,
        name: round.name,
        date: round.date ?? "",
        time: round.time?.slice(0, 5) ?? "",
        mode: MODE_TO_CN[round.mode ?? ""] ?? "",
        interviewer: round.interviewer,
        place: round.place,
        note: round.note,
        status: ROUND_STATUS_TO_CN[round.status] ?? "待安排",
        result: ROUND_RESULT_TO_CN[round.result ?? ""] ?? "",
        review: { ...round.review },
      })),
  };
}

export function toRoundPayload(round: InterviewRound, position?: number) {
  return {
    name: round.name,
    date: round.date || null,
    time: round.time || null,
    mode: round.mode ? CN_TO_MODE[round.mode] : null,
    interviewer: round.interviewer,
    place: round.place,
    note: round.note,
    status: CN_TO_ROUND_STATUS[round.status] ?? "pending",
    result: round.result ? CN_TO_ROUND_RESULT[round.result] : null,
    review: round.review,
    ...(position === undefined ? {} : { position }),
  };
}

export function listApplications() {
  return api.get<ApiApplicationList>("/applications?page=1&pageSize=50");
}

export function applicationSummary() {
  return api.get<ApiSummary>("/applications/summary");
}

export function createApplication(input: {
  jobId: string;
  resumeId?: string;
  draftId?: string;
  nameStyleId?: string;
  note?: string;
}) {
  return api.post<ApiApplication>("/applications", input).then(toApplication);
}

export function updateApplication(id: string, input: Partial<{ note: string; nextAction: string; whenText: string; viewed: boolean }>) {
  return api.patch<ApiApplication>(`/applications/${id}`, input).then(toApplication);
}

export function moveApplication(id: string, stage: Stage, position: number) {
  return api.patch<ApiApplication>(`/applications/${id}/position`, { stage: CN_TO_STAGE[stage], position }).then(toApplication);
}

export function createRound(applicationId: string, round: InterviewRound) {
  return api.post<ApiRound>(`/applications/${applicationId}/rounds`, toRoundPayload(round));
}

export function updateRound(applicationId: string, round: InterviewRound, position?: number) {
  return api.patch<ApiRound>(`/applications/${applicationId}/rounds/${round.id}`, toRoundPayload(round, position));
}

export function deleteRound(applicationId: string, roundId: string) {
  return api.delete(`/applications/${applicationId}/rounds/${roundId}`);
}
