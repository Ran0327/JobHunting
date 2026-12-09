import { api } from "./client";

export type ApiJobPart = { label: string; value: string };

export type ApiJob = {
  id: string;
  title: string;
  aliases: string[];
  company: string;
  size: string;
  commute: string;
  family: string;
  salary: string;
  parts: ApiJobPart[];
  conditions: string[];
  negotiate: string[];
  employment: string;
  recruit: string;
  tags: string[];
  reasons: string[];
  gaps: string[];
  duties: string[];
  rest: string;
  atmosphere: string;
  insider: string;
  channel: string;
  channelOk: boolean;
  risk: string;
  riskText: string;
  extra: string;
  recommend: boolean;
  source: string;
  externalId: string;
  sourceUrl: string;
  jd: string;
  firstSeenAt: string | null;
  lastSeenAt: string | null;
  experience: string;
  degree: string;
  industry: string;
  welfare: string[];
  bossName: string;
  bossTitle: string;
};

export type CollectPlanInput = {
  query: string;
  direction: string;
  city?: string;
  keywords?: string[];
};

export type CollectPlanResult = { keywords: string[] };

export function fetchJobs() {
  return api.get<ApiJob[]>("/jobs");
}

export function planCollection(input: CollectPlanInput) {
  return api.post<CollectPlanResult>("/jobs/collect/plan", input);
}
