import { useEffect, useState } from "react";
import { Info, Monitor, Play, Power } from "lucide-react";
import {
  collectFromBrowser,
  createBrowserSession,
  deleteBrowserSession,
  getBrowserSession,
  type BrowserSession,
} from "../api/browserCollect";
import { useJobSource } from "../jobSource";
import { useApp } from "../store";

const NOVNC_HOST = "https://zhitu.betterme1024.com";

function novncUrl(session: BrowserSession) {
  const path = encodeURIComponent(`/novnc/${session.novncPort}/websockify`);
  return `${NOVNC_HOST}/novnc/${session.novncPort}/vnc.html?autoconnect=true&resize=scale&path=${path}`;
}

function IntroCard() {
  return (
    <section className="card glass-read">
      <h3 className="with-icon"><Info size={15} /> 云采集是做什么的</h3>
      <ul className="plain mt">
        <li>把 BOSS 上的岗位和职位详情抓取到「职途」，不用再手动复制。</li>
        <li>复用你在云浏览器里的登录状态，不获取、不保存你的账号密码。</li>
        <li>采集后岗位会进入「职位管理」，可以筛选、收藏、看 JD、投递。</li>
        <li>建议一次少量、低频使用，遵守平台规则。</li>
      </ul>
    </section>
  );
}

export function BrowserCollect() {
  const { notify } = useApp();
  const { refresh } = useJobSource();
  const [session, setSession] = useState<BrowserSession | null>(null);
  const [loading, setLoading] = useState(true);
  const [starting, setStarting] = useState(false);
  const [busy, setBusy] = useState(false);
  const [keywords, setKeywords] = useState("大模型算法");
  const [pages, setPages] = useState(1);
  const [maxDetails, setMaxDetails] = useState(20);
  const [city, setCity] = useState("101010100");
  const [message, setMessage] = useState("");

  useEffect(() => {
    let alive = true;
    getBrowserSession()
      .then((data) => {
        if (alive) setSession(data);
      })
      .catch(() => {
        if (alive) setSession(null);
      })
      .finally(() => {
        if (alive) setLoading(false);
      });
    return () => {
      alive = false;
    };
  }, []);

  async function start() {
    setStarting(true);
    setMessage("正在为你启动独立云浏览器，请稍候…");
    try {
      const data = await createBrowserSession();
      setSession(data);
      setMessage("云浏览器已启动，请在左侧登录 BOSS");
    } catch (err) {
      setMessage(err instanceof Error ? err.message : "启动失败，请稍后再试");
    } finally {
      setStarting(false);
    }
  }

  async function stop() {
    setBusy(true);
    try {
      await deleteBrowserSession();
      setSession(null);
      setMessage("会话已结束");
      notify("云浏览器已关闭");
    } catch {
      setMessage("结束会话失败，请稍后重试");
    } finally {
      setBusy(false);
    }
  }

  async function run() {
    if (busy) return;
    setBusy(true);
    setMessage("正在连接你的云浏览器并采集，请稍候…");
    try {
      const result = await collectFromBrowser({
        keywords,
        city,
        pages,
        maxDetails,
        delay: 1500,
      });
      setMessage(
        `采集完成：收到 ${result.received} 条，新增 ${result.inserted}，更新 ${result.updated}`,
      );
      notify("采集完成，岗位列表已刷新");
      await refresh();
    } catch (err) {
      setMessage(err instanceof Error ? err.message : "采集失败，请确认已登录 BOSS");
    } finally {
      setBusy(false);
    }
  }

  if (loading) {
    return (
      <article className="card glass-read">
        <h2 className="with-icon"><Monitor size={16} /> 云浏览器采集</h2>
        <p className="hint mt">正在读取会话…</p>
      </article>
    );
  }

  if (!session) {
    return (
      <div className="stack">
        <IntroCard />
        <article className="card glass-read">
          <h2 className="with-icon"><Monitor size={16} /> 云浏览器采集</h2>
          <p className="hint mt">
            系统会为你单独启动一台云端浏览器，只有你能看到。在里面登录 BOSS 后，回到这里点击采集。
            会话 30 分钟后自动销毁，最多同时 2 人使用。
          </p>
          <button className="btn-primary mt" type="button" disabled={starting} onClick={() => { void start(); }}>
            <Play size={15} /> {starting ? "正在启动…" : "启动我的云浏览器"}
          </button>
          {message ? <p className="hint mt">{message}</p> : null}
        </article>
      </div>
    );
  }

  return (
    <div className="stack">
      <IntroCard />
      <section className="card glass-read">
        <div className="between">
          <h2 className="with-icon"><Monitor size={16} /> 我的云浏览器</h2>
          <div className="text-row">
            <a className="quiet" href={novncUrl(session)} target="_blank" rel="noreferrer">新窗口打开</a>
            <button className="quiet" type="button" disabled={busy} onClick={() => { void stop(); }}>
              <Power size={14} /> 结束会话
            </button>
          </div>
        </div>
        <p className="hint mt">
          会话将在 {new Date(session.expiresAt).toLocaleTimeString("zh-CN")} 过期。左侧登录 BOSS 后，点右侧「采集当前登录会话」。
        </p>
      </section>

      <div className="browser-collect">
        <iframe
          title="我的云浏览器"
          src={novncUrl(session)}
          allow="clipboard-read; clipboard-write; fullscreen"
        />

        <aside className="stack">
          <section className="card glass-read">
            <h3>采集当前会话</h3>
            <label className="field mt">
              <span>关键词（逗号分隔）</span>
              <input
                value={keywords}
                onChange={(event) => setKeywords(event.target.value)}
                placeholder="大模型算法,大模型应用开发"
              />
            </label>
            <div className="text-row mt">
              <label className="field">
                <span>每词页数</span>
                <input
                  type="number"
                  min={1}
                  max={5}
                  value={pages}
                  onChange={(event) => setPages(Number(event.target.value) || 1)}
                />
              </label>
              <label className="field">
                <span>最多详情数</span>
                <input
                  type="number"
                  min={1}
                  max={50}
                  value={maxDetails}
                  onChange={(event) => setMaxDetails(Number(event.target.value) || 20)}
                />
              </label>
            </div>
            <label className="field mt">
              <span>城市码</span>
              <input value={city} onChange={(event) => setCity(event.target.value)} />
            </label>
            <button className="btn-primary mt" type="button" disabled={busy} onClick={() => { void run(); }}>
              <Play size={15} /> {busy ? "采集中…" : "采集当前登录会话"}
            </button>
            {message ? <p className="hint mt">{message}</p> : null}
          </section>

          <section className="card glass-read">
            <h3>使用步骤</h3>
            <ol className="plain mt">
              <li>在左侧云浏览器打开 BOSS 并登录。</li>
              <li>填写关键词和页数。</li>
              <li>点「采集当前登录会话」。</li>
              <li>去「职位管理」查看新增岗位。</li>
            </ol>
          </section>
        </aside>
      </div>
    </div>
  );
}
