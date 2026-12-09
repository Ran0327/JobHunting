import { useEffect, useRef, useState, type FormEvent } from "react";
import { createPortal } from "react-dom";
import { Check, ChevronRight, Plus, Sparkles, SquareCheck, Trash2, X } from "lucide-react";
import { useTodos } from "../todos";

function prettyDate(value?: string) {
  if (!value) return "";
  const date = new Date(`${value}T00:00:00`);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleDateString("zh-CN", { month: "long", day: "numeric", weekday: "short" });
}

function progress(todo: { currentCount: number; targetCount: number }) {
  if (todo.targetCount <= 0) return 0;
  return Math.max(0, Math.min(100, Math.round((todo.currentCount / todo.targetCount) * 100)));
}

export function TodayTodoLauncher() {
  const { day, panelOpen, openPanel, closePanel } = useTodos();
  const pending = day?.summary.pending ?? 0;
  const buttonRef = useRef<HTMLButtonElement>(null);
  const [tip, setTip] = useState<{ x: number; y: number } | null>(null);

  function showTip() {
    const rect = buttonRef.current?.getBoundingClientRect();
    if (!rect) return;
    const zoom = Number.parseFloat(getComputedStyle(document.documentElement).zoom) || 1;
    setTip({
      x: (rect.left + rect.width / 2) / zoom,
      y: (rect.bottom + 8) / zoom,
    });
  }

  return (
    <>
      <button
        ref={buttonRef}
        className={`icon-btn todo-launcher${panelOpen ? " on" : ""}`}
        type="button"
        aria-label="打开今日待办事项"
        aria-expanded={panelOpen}
        onClick={() => {
          setTip(null);
          if (panelOpen) closePanel();
          else openPanel();
        }}
        onMouseEnter={showTip}
        onMouseLeave={() => setTip(null)}
        onFocus={showTip}
        onBlur={() => setTip(null)}
      >
        <SquareCheck size={18} />
        {pending > 0 ? <span className="todo-launcher-badge">{pending > 99 ? "99+" : pending}</span> : null}
      </button>
      {tip
        ? createPortal(
            <div className="todo-launcher-tip" role="tooltip" style={{ left: tip.x, top: tip.y }}>
              今日待办事项
            </div>,
            document.body,
          )
        : null}
      {panelOpen ? createPortal(<TodoPanel />, document.body) : null}
    </>
  );
}

function TodoPanel() {
  const {
    day,
    loading,
    closePanel,
    suggestions,
    suggestionsLoading,
    loadSuggestions,
    openTodo,
    addTodo,
  } = useTodos();
  const [draft, setDraft] = useState("");
  const [ignored, setIgnored] = useState<string[]>([]);
  const [adding, setAdding] = useState(false);
  const summary = day?.summary;
  const items = day?.items ?? [];
  const visibleSuggestions = suggestions.filter((item) => !ignored.includes(item.key));

  async function submit(event: FormEvent) {
    event.preventDefault();
    const title = draft.trim();
    if (!title || adding) return;
    setAdding(true);
    try {
      const created = await addTodo({ title });
      if (created) setDraft("");
    } finally {
      setAdding(false);
    }
  }

  async function addSuggestion(key: string, title: string, kind: "manual" | "apply", targetCount: number) {
    const created = await addTodo({ title, kind, targetCount });
    if (created) setIgnored((prev) => [...prev, key]);
  }

  return (
    <div className="todo-layer" onMouseDown={closePanel}>
      <section
        className="todo-pop"
        role="dialog"
        aria-modal="true"
        aria-label="今日待办事项"
        onMouseDown={(event) => event.stopPropagation()}
      >
        <header className="todo-pop-head">
          <div className="todo-pop-title">
            <span className="todo-pop-mark"><SquareCheck size={18} /></span>
            <div>
              <h2>今日待办事项</h2>
              <p>{prettyDate(day?.date)} · 每天独立保存</p>
            </div>
          </div>
          <button className="apply-x" type="button" aria-label="关闭今日待办" onClick={closePanel}>
            <X size={16} />
          </button>
        </header>

        <div className="todo-summary">
          <div className="todo-summary-copy">
            <strong>{summary ? `${summary.pending} 项待完成` : loading ? "正在加载" : "今天还没有待办"}</strong>
            <span>{summary ? `已完成 ${summary.done} / ${summary.total}` : "把今天要做的事写下来"}</span>
          </div>
          <div className="todo-summary-rate">{summary?.rate ?? 0}%</div>
        </div>
        <div className="todo-rate-bar"><i style={{ width: `${summary?.rate ?? 0}%` }} /></div>

        <div className="todo-ai-block">
          <div className="todo-block-head">
            <span><Sparkles size={14} /> 智能建议</span>
            <button type="button" onClick={() => { setIgnored([]); void loadSuggestions(); }} disabled={suggestionsLoading}>
              {suggestionsLoading ? "分析中…" : "换一批"}
            </button>
          </div>
          {suggestionsLoading && visibleSuggestions.length === 0 ? (
            <p className="todo-ai-empty">正在分析投递、面试和简历数据…</p>
          ) : visibleSuggestions.length === 0 ? (
            <p className="todo-ai-empty">暂时没有新的建议，先添加一条自己的待办吧。</p>
          ) : (
            <div className="todo-ai-list">
              {visibleSuggestions.slice(0, 3).map((item) => (
                <div className="todo-ai-card" key={item.key}>
                  <div>
                    <span className={`todo-ai-origin ${item.source}`}>{item.source === "ai" ? "AI 分析" : "规则建议"}</span>
                    <strong>{item.title}</strong>
                    <p>{item.reason}</p>
                  </div>
                  <div className="todo-ai-actions">
                    <button type="button" onClick={() => { void addSuggestion(item.key, item.title, item.kind, item.targetCount); }}>加入待办</button>
                    <button type="button" className="quiet" onClick={() => setIgnored((prev) => [...prev, item.key])}>忽略</button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="todo-list-head">
          <span>今天要做</span>
          <small>{summary ? `本站今日已投 ${summary.siteApplied} 份` : ""}</small>
        </div>
        <div className="todo-list">
          {items.length === 0 ? (
            <div className="todo-empty">
              <SquareCheck size={26} />
              <p>今天还没有待办</p>
              <span>先写一条最想推进的事。</span>
            </div>
          ) : (
            items.map((item) => (
              <button
                className={`todo-item${item.done ? " done" : ""}`}
                type="button"
                key={item.id}
                onClick={() => openTodo(item.id)}
              >
                <span className="todo-check">{item.done ? <Check size={13} /> : null}</span>
                <span className="todo-item-copy">
                  <strong>{item.title}</strong>
                  <small>
                    {item.kind === "apply"
                      ? `本站 ${day?.summary.siteApplied ?? 0} + 外部 ${item.manualCount}，目标 ${item.targetCount}`
                      : item.note || "手动待办"}
                  </small>
                  {item.kind === "apply" ? (
                    <span className="todo-mini-bar"><i style={{ width: `${progress(item)}%` }} /></span>
                  ) : null}
                </span>
                {item.kind === "apply" ? (
                  <span className="todo-item-count">{item.currentCount}/{item.targetCount}</span>
                ) : (
                  <ChevronRight size={15} />
                )}
              </button>
            ))
          )}
        </div>

        <form className="todo-quick-add" onSubmit={submit}>
          <Plus size={16} />
          <input value={draft} onChange={(event) => setDraft(event.target.value)} placeholder="新增一条今天要做的事" aria-label="新增待办标题" />
          <button type="submit" disabled={!draft.trim() || adding}>{adding ? "添加中" : "添加"}</button>
        </form>
        <p className="todo-sync-hint">待办保存在账号里，换设备登录也能看到。</p>

        <TodoDrawer />
      </section>
    </div>
  );
}

function TodoDrawer() {
  const { selected, closeTodo, saveTodo, removeTodo } = useTodos();
  const [title, setTitle] = useState("");
  const [note, setNote] = useState("");
  const [target, setTarget] = useState("1");
  const [manual, setManual] = useState("0");
  const [done, setDone] = useState(false);
  const [saving, setSaving] = useState(false);
  const [deleteReady, setDeleteReady] = useState(false);

  useEffect(() => {
    if (!selected) return;
    setTitle(selected.title);
    setNote(selected.note);
    setTarget(String(selected.targetCount));
    setManual(String(selected.manualCount));
    setDone(selected.done);
    setDeleteReady(false);
  }, [selected?.id]);

  if (!selected) return null;
  const todoId = selected.id;
  const apply = selected.kind === "apply";
  const targetNumber = Math.max(1, Number.parseInt(target, 10) || 1);
  const manualNumber = Math.max(0, Number.parseInt(manual, 10) || 0);
  const siteCount = Math.max(0, selected.currentCount - selected.manualCount);
  const total = apply ? siteCount + manualNumber : done ? 1 : 0;
  const percentage = apply
    ? progress({ currentCount: total, targetCount: targetNumber })
    : done ? 100 : 0;

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (!title.trim() || saving) return;
    setSaving(true);
    try {
      const ok = await saveTodo(todoId, apply
        ? { title: title.trim(), note: note.trim(), targetCount: targetNumber, manualCount: manualNumber }
        : { title: title.trim(), note: note.trim(), done });
      if (ok) closeTodo();
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="todo-drawer-layer" onMouseDown={closeTodo}>
      <aside className="todo-drawer" onMouseDown={(event) => event.stopPropagation()} aria-label="编辑待办">
        <header className="todo-drawer-head">
          <div>
            <span className={`badge ${apply ? "tone-indigo" : "tone-slate"}`}>{apply ? "投递目标" : "手动待办"}</span>
            <h2>{apply ? "今日投递进度" : "编辑待办"}</h2>
            <p>{apply ? "本站确认投递会自动计入，也可以补充外部投递。" : "完成后可以勾选，也可以补充备注。"}</p>
          </div>
          <button className="apply-x" type="button" aria-label="关闭详情" onClick={closeTodo}><X size={16} /></button>
        </header>

        <form className="todo-drawer-body" onSubmit={submit}>
          <label className="todo-field">
            <span>事项名称</span>
            <input value={title} onChange={(event) => setTitle(event.target.value)} maxLength={200} />
          </label>

          {apply ? (
            <>
              <div className="todo-apply-progress">
                <div>
                  <span>当前进度</span>
                  <strong>{total} / {targetNumber}</strong>
                </div>
                <div className="todo-apply-bar"><i style={{ width: `${percentage}%` }} /></div>
                <small>{percentage >= 100 ? "已经达到今天的投递目标" : `还差 ${Math.max(0, targetNumber - total)} 份`}</small>
              </div>
              <div className="todo-number-row">
                <label className="todo-field">
                  <span>今日目标</span>
                  <input type="number" min={1} value={target} onChange={(event) => setTarget(event.target.value)} />
                </label>
                <label className="todo-field">
                  <span>外部已投</span>
                  <input type="number" min={0} value={manual} onChange={(event) => setManual(event.target.value)} />
                </label>
              </div>
              <p className="todo-hint">本站今天确认投递 {siteCount} 份；外部投递只做手动补充。</p>
            </>
          ) : (
            <button className={`todo-done-toggle${done ? " on" : ""}`} type="button" onClick={() => setDone((value) => !value)}>
              <span>{done ? <Check size={14} /> : null}</span>
              {done ? "已完成" : "标记为完成"}
            </button>
          )}

          <label className="todo-field">
            <span>备注</span>
            <textarea value={note} onChange={(event) => setNote(event.target.value)} rows={4} maxLength={2000} placeholder="补充说明、链接或下一步动作" />
          </label>

          <div className="todo-drawer-actions">
            <button
              className={`todo-delete${deleteReady ? " ready" : ""}`}
              type="button"
              onClick={() => {
                if (!deleteReady) {
                  setDeleteReady(true);
                  return;
                }
                void removeTodo(todoId);
              }}
            >
              <Trash2 size={14} /> {deleteReady ? "再点一次删除" : "删除"}
            </button>
            <div className="todo-drawer-main-actions">
              <button className="btn-ghost" type="button" onClick={closeTodo}>取消</button>
              <button className="btn-primary" type="submit" disabled={!title.trim() || saving}>{saving ? "保存中…" : "保存"}</button>
            </div>
          </div>
        </form>
      </aside>
    </div>
  );
}
