import { api } from "./client";

export type BrowserCollectInput = {
  keywords: string;
  city?: string;
  pages?: number;
  maxDetails?: number;
  delay?: number;
};

export type BrowserCollectResult = {
  received: number;
  inserted: number;
  updated: number;
};

export function collectFromBrowser(input: BrowserCollectInput) {
  return api.post<BrowserCollectResult>("/browser/collect", input);
}

export type BrowserSession = {
  novncPort: number;
  password: string;
  expiresAt: string;
};

export function getBrowserSession() {
  return api.get<BrowserSession | null>("/browser/sessions");
}

export function createBrowserSession() {
  return api.post<BrowserSession>("/browser/sessions");
}

export function deleteBrowserSession() {
  return api.delete("/browser/sessions");
}
