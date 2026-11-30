import { useState, type FormEvent } from "react";
import { ArrowRight, LockKeyhole, Mail, Sparkles, UserRound } from "lucide-react";
import { Navigate, useLocation, useNavigate } from "react-router-dom";
import { ApiError } from "../api/client";
import { useAuth } from "../auth";

type Mode = "login" | "register";

export function Login() {
  const { user, login, register, error: bootstrapError } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [mode, setMode] = useState<Mode>("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [name, setName] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const from = (location.state as { from?: string } | null)?.from || "/";

  if (user) {
    return <Navigate to={from} replace />;
  }

  function switchMode(next: Mode) {
    setMode(next);
    setError("");
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    setBusy(true);
    setError("");
    try {
      if (mode === "register") {
        await register(email, password, name.trim());
      } else {
        await login(email, password);
      }
      navigate(from, { replace: true });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "请求失败，请稍后再试");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="auth-page">
      <div className="auth-orb auth-orb-a" aria-hidden="true" />
      <div className="auth-orb auth-orb-b" aria-hidden="true" />
      <section className="auth-card card glass-read">
        <div className="auth-brand">
          <span className="auth-mark"><Sparkles size={20} /></span>
          <div>
            <strong>职途</strong>
            <p>求职进度、简历版本和 AI 助手集中管理</p>
          </div>
        </div>

        <div className="auth-tabs" role="tablist" aria-label="登录注册">
          <button className={mode === "login" ? "on" : ""} type="button" role="tab" aria-selected={mode === "login"} onClick={() => switchMode("login")}>
            登录
          </button>
          <button className={mode === "register" ? "on" : ""} type="button" role="tab" aria-selected={mode === "register"} onClick={() => switchMode("register")}>
            注册
          </button>
        </div>

        <form className="auth-form" onSubmit={submit}>
          {mode === "register" ? (
            <label className="field auth-field">
              <span>姓名</span>
              <div className="auth-input">
                <UserRound size={16} />
                <input
                  value={name}
                  onChange={(event) => setName(event.target.value)}
                  placeholder="你的姓名"
                  autoComplete="name"
                  required
                  maxLength={80}
                />
              </div>
            </label>
          ) : null}

          <label className="field auth-field">
            <span>邮箱</span>
            <div className="auth-input">
              <Mail size={16} />
              <input
                type="email"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                placeholder="you@example.com"
                autoComplete="email"
                required
              />
            </div>
          </label>

          <label className="field auth-field">
            <span>密码</span>
            <div className="auth-input">
              <LockKeyhole size={16} />
              <input
                type="password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                placeholder={mode === "register" ? "至少 8 位" : "输入密码"}
                autoComplete={mode === "register" ? "new-password" : "current-password"}
                required
                minLength={mode === "register" ? 8 : 1}
                maxLength={128}
              />
            </div>
          </label>

          {error || bootstrapError ? <p className="auth-error">{error || bootstrapError}</p> : null}

          <button className="btn-primary auth-submit" type="submit" disabled={busy}>
            {busy ? "请稍等…" : mode === "register" ? "创建账号" : "登录"}
            {!busy ? <ArrowRight size={16} /> : null}
          </button>
        </form>

        <p className="auth-switch">
          {mode === "login" ? "还没有账号？" : "已经有账号？"}
          <button type="button" onClick={() => switchMode(mode === "login" ? "register" : "login")}>
            {mode === "login" ? "立即注册" : "返回登录"}
          </button>
        </p>
        <p className="auth-note">登录状态保存在 HttpOnly Cookie 中，不会写入浏览器本地存储。</p>
      </section>
    </div>
  );
}
