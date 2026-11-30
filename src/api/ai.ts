import { api, ApiError } from "./client";

export type AiAttachment = {
  fileId: string;
  kind: string;
};

export type AiMessage = {
  id: string;
  role: "user" | "assistant" | "system";
  content: string;
  status: string;
  createdAt: string | null;
  completedAt: string | null;
  attachments: AiAttachment[];
};

export type AiThread = {
  id: string;
  title: string;
  lastMessageAt: string | null;
  createdAt: string | null;
  updatedAt: string | null;
};

export type StreamEvent =
  | { event: "meta"; data: { threadId: string; userMessageId: string; assistantMessageId: string } }
  | { event: "delta"; data: { text: string } }
  | { event: "done"; data: { messageId: string; finishReason: string } }
  | { event: "error"; data: { code: string; message: string } };

export function listThreads() {
  return api.get<AiThread[]>("/ai/threads");
}

export function createThread(title?: string) {
  return api.post<AiThread>("/ai/threads", title ? { title } : {});
}

export function listMessages(threadId: string) {
  return api.get<AiMessage[]>(`/ai/threads/${threadId}/messages`);
}

export function uploadAttachment(file: File, kind: "image" | "document") {
  const form = new FormData();
  form.append("file", file, file.name || (kind === "image" ? "image" : "document"));
  form.append("purpose", kind === "image" ? "ai_image" : "ai_document");
  return api.upload<{ fileId: string }>("/files", form);
}

export async function streamChat(
  threadId: string,
  payload: { content: string; fileIds: string[]; clientMessageId: string },
  onEvent: (event: StreamEvent) => void,
  signal?: AbortSignal,
) {
  let response: Response;
  try {
    response = await fetch(`/api/v1/ai/threads/${threadId}/messages/stream`, {
      method: "POST",
      credentials: "include",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
      signal,
    });
  } catch {
    throw new ApiError(0, null, "无法连接 AI 服务");
  }

  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new ApiError(response.status, body, "AI 请求失败");
  }
  if (!response.body) {
    throw new ApiError(0, null, "AI 服务没有返回流式内容");
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    let index = buffer.indexOf("\n\n");
    while (index >= 0) {
      const block = buffer.slice(0, index);
      buffer = buffer.slice(index + 2);
      parseBlock(block, onEvent);
      index = buffer.indexOf("\n\n");
    }
  }
  if (buffer.trim()) parseBlock(buffer, onEvent);
}

function parseBlock(block: string, onEvent: (event: StreamEvent) => void) {
  let event = "message";
  const data: string[] = [];
  for (const rawLine of block.split("\n")) {
    const line = rawLine.replace(/\r$/, "");
    if (line.startsWith("event:")) event = line.slice(6).trim();
    else if (line.startsWith("data:")) data.push(line.slice(5).trimStart());
  }
  if (!data.length) return;
  try {
    const payload = JSON.parse(data.join("\n"));
    onEvent({ event, data: payload } as StreamEvent);
  } catch {
    return;
  }
}
