import { Link } from "react-router-dom";
import { BadgeCheck, Briefcase, CalendarClock, Eye, ListChecks, Sparkles } from "lucide-react";
import { Highlight } from "../components/RichText";
import { TodayTodoLauncher } from "../components/TodayTodos";
import { jobs, matchScore, stages, type Stage } from "../data";
import { useApplications } from "../applications";
import { useApp } from "../store";
import { useTodos } from "../todos";

function Ring({ value }: { value: number }) {
  return (
    <div className="ring" style={{ background: `conic-gradient(#6fb3d0 ${value * 3.6}deg, rgba(111,179,208,.16) 0)` }}>
      <span className="num">{value}</span>
    </div>
  );
}

export function Dashboard() {
  const { applications } = useApplications();
  const { profile, reopenChecklist } = useApp();
  const { day, openTodo } = useTodos();
  const summary = day?.summary ?? { total: 0, done: 0, pending: 0, rate: 0, siteApplied: 0 };
  const pendingTodos = (day?.items ?? []).filter((item) => !item.done);
  const nextTodos = pendingTodos.slice(0, 4);
  const counts = Object.fromEntries(stages.map((stage) => [stage, applications.filter((item) => item.stage === stage).length])) as Record<Stage, number>;
  const active = applications.filter((item) => item.stage !== "未通过").length;
  const offers = counts.Offer;
  const appliedIds = new Set(applications.map((item) => item.jobId));
  const recommended = jobs
    .filter((job) => job.recommend && !appliedIds.has(job.id))
    .sort((a, b) => matchScore(b) - matchScore(a))
    .slice(0, 3);

  return (
    <div className="stack">
      <section className="card glass hero hero-welcome">
        <div className="hero-main">
          <div className="eyebrow">
            {profile.cohort ? (profile.cohort.includes("校招") ? profile.cohort : `${profile.cohort.replace("届", " 届")}校招`) : "校招"}
            {profile.city ? ` · ${profile.city}` : ""}
          </div>
          <h2>早上好，{profile.name}</h2>
          <p className="hero-lead">今天有 {counts.面试} 个面试跟进，{summary.pending} 项任务待完成。把注意力放在最值得推进的岗位上。</p>
          <div className="hero-actions">
            <Link className="btn-primary" to="/progress">查看进度 →</Link>
            <Link className="btn-ghost" to="/interview">开始模拟面试</Link>
          </div>
        </div>
        <aside className="hero-progress">
          <div className="hero-progress-head">
            <div className="hero-progress-copy">
              <span>今日待办</span>
              <strong>{summary.pending} 项待完成</strong>
            </div>
            <div className="hero-progress-actions">
              <TodayTodoLauncher />
              <Ring value={summary.rate} />
            </div>
          </div>
          <div className="hero-task-list">
            {pendingTodos.length === 0 ? (
              <div className="hero-task empty">今天的待办都完成了</div>
            ) : (
              pendingTodos.map((todo) => (
                <button key={todo.id} className="hero-task" type="button" onClick={() => openTodo(todo.id)}>
                  <span>{todo.title}</span>
                </button>
              ))
            )}
          </div>
        </aside>
      </section>

      <section className="kpi-row">
        {([
          { label: "在跟进", value: active, hint: "不含已关闭", icon: Briefcase },
          { label: "已查看", value: applications.filter((item) => item.viewed && item.stage === "已投递").length, hint: "只计你勾过已查看、且还在已投递", icon: Eye },
          { label: "笔试 / 面试", value: counts.笔试 + counts.面试, hint: "按你勾选的进度", icon: CalendarClock },
          { label: "Offer", value: offers, hint: "按你勾选的 Offer", icon: BadgeCheck },
        ] as const).map((item) => (
          <article key={item.label} className="card glass kpi">
            <span className="with-icon"><item.icon size={14} /> {item.label}</span>
            <strong className="num">{item.value}</strong>
            <span>{item.hint}</span>
          </article>
        ))}
      </section>

      <section className="grid-2">
        <article className="card glass-read progress-panel">
          <div className="section-title">
            <h2 className="with-icon"><ListChecks size={16} /> 接下来推进</h2>
            <button className="check-progress" type="button" onClick={reopenChecklist}>核对进度</button>
          </div>
          <div className="next-list">
            {nextTodos.length === 0 ? (
              <p className="hint">今天还没有待办，点右上角的待办图标添加一条。</p>
            ) : (
              nextTodos.map((todo) => (
                <button key={todo.id} className="next-item" type="button" onClick={() => openTodo(todo.id)}>
                  <div>
                    <strong>{todo.title}</strong>
                    <p>
                      {todo.kind === "apply"
                        ? `今日投递 ${todo.currentCount} / ${todo.targetCount}，还差 ${Math.max(0, todo.targetCount - todo.currentCount)} 份`
                        : todo.note || "手动待办"}
                    </p>
                  </div>
                  <span className="next-action">查看</span>
                </button>
              ))
            )}
          </div>
        </article>

        <article className="card glass-read">
          <div className="section-title">
            <h2 className="with-icon"><Sparkles size={16} /> AI 推荐</h2>
            <Link to="/jobs" className="hint">全部职位</Link>
          </div>
          <div className="rec-list mt">
            {recommended.map((job) => (
              <Link key={job.id} to={`/jobs/${job.id}`} className="rec">
                <div>
                  <h3>{job.title}</h3>
                  <p className="job-meta">{job.company} · {job.salary}</p>
                  <div className="mt"><Highlight text={job.reasons[0] ?? ""} /></div>
                  <div className="tags">
                    <span className="badge tone-indigo">{job.employment}</span>
                    <span className="badge tone-slate">缺口：{job.gaps[0]}</span>
                  </div>
                </div>
                <Ring value={matchScore(job)} />
              </Link>
            ))}
          </div>
        </article>
      </section>
    </div>
  );
}
