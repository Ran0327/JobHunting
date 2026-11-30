import { useEffect, useMemo, useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { FileText, ImagePlus, Mic, Paperclip, Send, X } from "lucide-react";
import { RichText } from "../components/RichText";
import { readUpload } from "../readFile";
import { promptGroups, prompts } from "../replies";
import { jobById } from "../data";
import { useApp } from "../store";
import {
  createThread,
  listMessages,
  listThreads,
  streamChat,
  uploadAttachment,
  type AiAttachment,
  type AiMessage,
  type AiThread,
} from "../api/ai";

const MAX_IMAGE_BYTES = 1024 * 1024;
const MAX_FILE_BYTES = 15 * 1024 * 1024;
const WELCOME =
  "我可以沿你的求职顺序往下拆：经历怎么写、方向能不能转、岗位是不是直招、值不值得投、投了之后卡在哪。\n直接点左侧的一个问题，或从职位详情把岗位带过来再问。";

type PendingImage = { file: File; name: string; preview: string };
type PendingFile = { file: File; name: string; text: string };
type UiMessage = {
  id: string;
  role: "user" | "assistant";
  text: string;
  attachments: AiAttachment[];
};

type SpeechRec = {
  lang: string;
  onresult: ((event: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void) | null;
  onerror: (() => void) | null;
  start: () => void;
};

function newId() {
  return typeof crypto !== "undefined" && "randomUUID" in crypto
    ? crypto.randomUUID()
    : `${Date.now()}-${Math.random().toString(36).slice(2)}`;
}

function toUiMessage(message: AiMessage): UiMessage | null {
  if (message.role === "system") return null;
  return {
    id: message.id,
    role: message.role,
    text: message.content,
    attachments: message.attachments,
  };
}

export function Assistant() {
  const [params] = useSearchParams();
  const { resumes, currentResumeId, notify } = useApp();
  const [threads, setThreads] = useState<AiThread[]>([]);
  const [threadId, setThreadId] = useState<string | null>(null);
  const [messages, setMessages] = useState<UiMessage[]>([]);
  const [draft, setDraft] = useState("");
  const [pendingImage, setPendingImage] = useState<PendingImage | null>(null);
  const [pendingFile, setPendingFile] = useState<PendingFile | null>(null);
  const [readingDoc, setReadingDoc] = useState(false);
  const [streaming, setStreaming] = useState(false);
  const endRef = useRef<HTMLDivElement | null>(null);
  const imageRef = useRef<HTMLInputElement>(null);
  const fileRef = useRef<HTMLInputElement>(null);
  const jobId = params.get("job");
  const job = jobId ? jobById(jobId) : undefined;
  const resume = resumes.find((item) => item.id === currentResumeId) ?? resumes[0];
  const grouped = useMemo(() => promptGroups.map((group) => ({ group, items: prompts.filter((item) => item.group === group) })), []);

  useEffect(() => {
    let cancelled = false;
    void (async () => {
      try {
        const items = await listThreads();
        if (cancelled) return;
        setThreads(items);
        if (items[0]) {
          setThreadId(items[0].id);
          const loaded = await listMessages(items[0].id);
          if (!cancelled) setMessages(loaded.map(toUiMessage).filter((item): item is UiMessage => Boolean(item)));
        }
      } catch {
        if (!cancelled) notify("AI 会话加载失败");
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [notify]);

  useEffect(() => {
    endRef.current?.scrollIntoView({ block: "end" });
  }, [messages, threadId]);

  async function refreshThreads() {
    try {
      setThreads(await listThreads());
    } catch {
      // 会话标题刷新失败不影响当前对话。
    }
  }

  async function refreshMessages(id: string) {
    try {
      const loaded = await listMessages(id);
      setMessages(loaded.map(toUiMessage).filter((item): item is UiMessage => Boolean(item)));
    } catch {
      // 保留本地流式结果。
    }
  }

  async function startChat() {
    if (streaming) return;
    setThreadId(null);
    setMessages([]);
    setDraft("");
    setPendingImage(null);
    setPendingFile(null);
  }

  async function selectChat(id: string) {
    if (streaming || id === threadId) return;
    setThreadId(id);
    try {
      const loaded = await listMessages(id);
      setMessages(loaded.map(toUiMessage).filter((item): item is UiMessage => Boolean(item)));
    } catch {
      notify("会话消息加载失败");
    }
  }

  async function sendMessage(input: string) {
    const text = input.trim();
    const hasAttachments = Boolean(pendingImage || pendingFile);
    if ((!text && !hasAttachments) || streaming) {
      if (!text && !hasAttachments) notify("请输入文字，或先添加图片、文档");
      return;
    }

    setStreaming(true);
    setDraft("");
    const image = pendingImage;
    const file = pendingFile;
    setPendingImage(null);
    setPendingFile(null);

    try {
      const fileIds: string[] = [];
      const localAttachments: AiAttachment[] = [];
      if (image) {
        const uploaded = await uploadAttachment(image.file, "image");
        fileIds.push(uploaded.fileId);
        localAttachments.push({ fileId: uploaded.fileId, kind: "image" });
      }
      if (file) {
        const uploaded = await uploadAttachment(file.file, "document");
        fileIds.push(uploaded.fileId);
        localAttachments.push({ fileId: uploaded.fileId, kind: "document" });
      }

      const fileBlock = file ? `【文档 ${file.name}】\n${file.text.slice(0, 1500)}` : "";
      const base = [text, fileBlock].filter(Boolean).join("\n\n") || (image ? "（发来一张图片）" : "（发来一个文档）");
      const content = job ? `【目标岗位】${job.company} · ${job.title}\n${base}` : base;

      let activeThreadId = threadId;
      if (!activeThreadId) {
        const created = await createThread(content.replace(/\s+/g, " ").slice(0, 20));
        activeThreadId = created.id;
        setThreadId(created.id);
        setThreads((prev) => [created, ...prev.filter((item) => item.id !== created.id)]);
      }

      const userMessage: UiMessage = {
        id: `u-${newId()}`,
        role: "user",
        text: content,
        attachments: localAttachments,
      };
      const assistantId = `a-${newId()}`;
      setMessages((prev) => [
        ...prev,
        userMessage,
        { id: assistantId, role: "assistant", text: "", attachments: [] },
      ]);

      await streamChat(
        activeThreadId,
        { content, fileIds, clientMessageId: newId() },
        (event) => {
          if (event.event === "delta") {
            const text = event.data.text;
            setMessages((prev) =>
              prev.map((item) =>
                item.role === "assistant" && item.id === assistantId
                  ? { ...item, text: `${item.text}${text}` }
                  : item,
              ),
            );
          } else if (event.event === "error") {
            notify(event.data.message || "AI 回复失败");
            setMessages((prev) =>
              prev.map((item) =>
                item.id === assistantId && !item.text
                  ? { ...item, text: event.data.message || "AI 回复失败，请稍后再试。" }
                  : item,
              ),
            );
          }
        },
      );

      await refreshMessages(activeThreadId);
      await refreshThreads();
    } catch {
      notify("发送失败，请稍后再试");
    } finally {
      setStreaming(false);
    }
  }

  function sendPending() {
    void sendMessage(draft);
  }

  function listen() {
    const host = window as unknown as { SpeechRecognition?: new () => SpeechRec; webkitSpeechRecognition?: new () => SpeechRec };
    const Ctor = host.SpeechRecognition || host.webkitSpeechRecognition;
    if (!Ctor) {
      notify("这台浏览器没有语音转文字");
      return;
    }
    const rec = new Ctor();
    rec.lang = "zh-CN";
    rec.onresult = (event) => {
      const said = event.results[0]?.[0]?.transcript ?? "";
      if (said) setDraft((prev) => (prev ? `${prev}${said}` : said));
    };
    rec.onerror = () => notify("没有听清，可以再试一次或直接打字");
    rec.start();
  }

  async function onDoc(file: File) {
    if (file.size > MAX_FILE_BYTES) {
      notify("文档不能超过 15MB");
      return;
    }
    if (readingDoc) {
      notify("正在读取上一份文档，请稍等");
      return;
    }
    setReadingDoc(true);
    try {
      const text = await readUpload(file);
      if (!text.trim()) {
        notify("没有读出这份文件的正文");
        return;
      }
      setPendingFile({ file, name: file.name, text });
      notify("文档已添加，可补充文字后手动发送");
    } catch {
      notify("这份文档没能读取");
    } finally {
      setReadingDoc(false);
    }
  }

  function onImage(file: File) {
    if (!file.type.startsWith("image/")) {
      notify("请选择图片");
      return;
    }
    if (file.size > MAX_IMAGE_BYTES) {
      notify("图片不能超过 1MB");
      return;
    }
    const reader = new FileReader();
    reader.onload = () => {
      const preview = typeof reader.result === "string" ? reader.result : "";
      if (!preview) {
        notify("这张图片没能读取");
        return;
      }
      setPendingImage({ file, name: file.name, preview });
      notify("图片已添加，可补充文字后手动发送");
    };
    reader.onerror = () => notify("这张图片没能读取");
    reader.readAsDataURL(file);
  }

  return (
    <div className="assist-page">
      <div className="assist-layout">
        <aside className="card glass prompt-scroll">
          <div className="text-row">
            <button className="quiet" type="button" onClick={() => { void startChat(); }}>新对话</button>
          </div>
          <div className="prompt-list">
            {threads.map((chat) => (
              <button key={chat.id} className={`quiet${chat.id === threadId ? " on" : ""}`} type="button" onClick={() => { void selectChat(chat.id); }}>{chat.title}</button>
            ))}
          </div>
          {grouped.map((group) => (
            <div key={group.group}>
              <span className="group-label">{group.group}</span>
              <div className="prompt-list">
                {group.items.map((item) => (
                  <button key={item.id} className="prompt-btn" type="button" onClick={() => { void sendMessage(item.label); }}>{item.label}</button>
                ))}
              </div>
            </div>
          ))}
        </aside>
        <section className="card glass-read assist-main">
          <div className="text-row">
            <button className="quiet" type="button" onClick={() => { void sendMessage(`请读取我的当前简历「${resume.name}」。\n${resume.sections.map((section) => section.title).join("、")}`); }}>
              <FileText size={14} /> 读取简历
            </button>
          </div>
          <div className="thread">
            {messages.length === 0 ? (
              <div className="bubble assistant">
                <RichText text={WELCOME} />
              </div>
            ) : null}
            {messages.map((item) => (
              <div key={item.id} className={`bubble ${item.role}`}>
                {item.attachments.filter((attachment) => attachment.kind === "image").map((attachment) => (
                  <img key={attachment.fileId} className="chat-image" src={`/api/v1/files/${attachment.fileId}/content`} alt="" />
                ))}
                {item.attachments.some((attachment) => attachment.kind === "document") ? (
                  <span className="badge tone-slate">文档附件</span>
                ) : null}
                {item.text ? <RichText text={item.text} /> : item.role === "assistant" && streaming ? <span className="hint">正在回复…</span> : null}
              </div>
            ))}
            <div ref={endRef} />
          </div>
          <form className="chat-form chat-form-rich" onSubmit={(event) => { event.preventDefault(); sendPending(); }}>
            {pendingImage || pendingFile || readingDoc ? (
              <div className="chat-attachments" aria-label="待发送附件">
                {readingDoc ? <span className="chat-reading">正在读取文档…</span> : null}
                {pendingImage ? (
                  <div className="chat-attach image">
                    <img src={pendingImage.preview} alt="" />
                    <div className="chat-attach-copy">
                      <strong>{pendingImage.name}</strong>
                      <span>图片 · 待发送</span>
                    </div>
                    <button className="chat-attach-x" type="button" aria-label="移除图片" onClick={() => setPendingImage(null)}><X size={13} /></button>
                  </div>
                ) : null}
                {pendingFile ? (
                  <div className="chat-attach file">
                    <span className="chat-attach-icon" aria-hidden="true"><FileText size={16} /></span>
                    <div className="chat-attach-copy">
                      <strong>{pendingFile.name}</strong>
                      <span>文档 · {pendingFile.text.length.toLocaleString()} 字 · 待发送</span>
                      <p className="chat-attach-snippet">{pendingFile.text.replace(/\s+/g, " ").slice(0, 120)}{pendingFile.text.length > 120 ? "…" : ""}</p>
                    </div>
                    <button className="chat-attach-x" type="button" aria-label="移除文档" onClick={() => setPendingFile(null)}><X size={13} /></button>
                  </div>
                ) : null}
              </div>
            ) : null}
            <div className="chat-input-row">
              <button className="quiet" type="button" aria-label="发图片" onClick={() => imageRef.current?.click()}><ImagePlus size={16} /></button>
              <button className="quiet" type="button" aria-label="发文档" onClick={() => fileRef.current?.click()}><Paperclip size={16} /></button>
              <button className="quiet" type="button" aria-label="语音转文字" onClick={listen}><Mic size={16} /></button>
              <input
                value={draft}
                onChange={(event) => setDraft(event.target.value)}
                onKeyDown={(event) => {
                  if (event.key === "Enter" && !event.nativeEvent.isComposing) {
                    event.preventDefault();
                    sendPending();
                  }
                }}
                placeholder={streaming ? "AI 正在回复…" : "先添加图片或文档，可补充文字后按 Enter 发送"}
                aria-label="提问"
                disabled={streaming}
              />
              <button className="plane-mark tip" type="submit" data-tip="发送" aria-label="发送" disabled={streaming}><Send size={16} /></button>
            </div>
            <input ref={imageRef} hidden type="file" accept="image/*" onChange={(event) => { const file = event.target.files?.[0]; event.target.value = ""; if (file) onImage(file); }} />
            <input ref={fileRef} hidden type="file" accept=".txt,.md,.pdf,.docx,.doc" onChange={(event) => { const file = event.target.files?.[0]; event.target.value = ""; if (file) void onDoc(file); }} />
          </form>
        </section>
      </div>
    </div>
  );
}
