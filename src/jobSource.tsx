import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { fetchJobs, planCollection, type ApiJob } from "./api/jobs";
import { jobById, registerCollectedJobs, type Job } from "./data";

const EMPLOYMENT: Record<string, Job["employment"]> = {
  direct: "直招",
  outsourced: "外包",
  agency: "中介",
  internship: "实习",
  training: "培训",
};

const RECRUIT: Record<string, Job["recruit"]> = {
  campus: "校招",
  social: "社招",
  internship: "实习",
};

const RISK: Record<string, Job["risk"]> = {
  low: "低",
  medium: "中",
  high: "高",
};

function toJob(row: ApiJob): Job {
  return {
    id: row.id,
    title: row.title,
    aliases: row.aliases ?? [],
    company: row.company,
    size: row.size || "规模未知",
    commute: row.commute || "",
    family: "",
    salary: row.salary || "面议",
    parts: row.parts ?? [],
    conditions: row.conditions ?? [],
    negotiate: row.negotiate ?? [],
    employment: EMPLOYMENT[row.employment] ?? "直招",
    recruit: RECRUIT[row.recruit] ?? "社招",
    tags: row.tags ?? [],
    reasons: row.reasons ?? [],
    gaps: row.gaps ?? [],
    duties: row.duties ?? [],
    rest: row.rest || "",
    atmosphere: row.atmosphere || "",
    insider: row.insider || "",
    channel: row.channel || row.sourceUrl || "",
    channelOk: row.channelOk ?? true,
    risk: RISK[row.risk] ?? "低",
    riskText: row.riskText || "",
    extra: row.extra || "",
    recommend: false,
    source: "BOSS直聘",
    sourceUrl: row.sourceUrl,
    jd: row.jd,
    externalId: row.externalId,
    firstSeenAt: row.firstSeenAt ?? undefined,
    lastSeenAt: row.lastSeenAt ?? undefined,
    experience: row.experience || "",
    degree: row.degree || "",
    industry: row.industry || "",
    welfare: row.welfare ?? [],
    bossName: row.bossName || "",
    bossTitle: row.bossTitle || "",
  };
}

type CollectInput = { query: string; direction: string; city?: string };

type JobSourceValue = {
  collected: Job[];
  loading: boolean;
  error: string;
  refresh: () => Promise<Job[]>;
  collect: (input: CollectInput) => Promise<{ keywords: string[] }>;
  byId: (id: string) => Job | undefined;
  todayNew: number;
};

const JobSourceContext = createContext<JobSourceValue | null>(null);

const sleep = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));

function isToday(value?: string) {
  if (!value) return false;
  const date = new Date(value);
  const now = new Date();
  return date.getFullYear() === now.getFullYear() && date.getMonth() === now.getMonth() && date.getDate() === now.getDate();
}

export function JobSourceProvider({ children }: { children: ReactNode }) {
  const [collected, setCollected] = useState<Job[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const mountedRef = useRef(true);
  const collectedRef = useRef<Job[]>([]);
  collectedRef.current = collected;

  useEffect(() => () => {
    mountedRef.current = false;
  }, []);

  const refresh = useCallback(async (silent = false) => {
    if (!silent) setLoading(true);
    try {
      const rows = await fetchJobs();
      const list = rows
        .filter((row) => row.source === "boss")
        .map(toJob)
        .sort((a, b) => (b.firstSeenAt ?? "").localeCompare(a.firstSeenAt ?? ""));
      registerCollectedJobs(list);
      if (mountedRef.current) {
        setCollected(list);
        setError("");
      }
      return list;
    } catch (err) {
      if (mountedRef.current) {
        setError(err instanceof Error ? err.message : "岗位数据加载失败");
      }
      return [];
    } finally {
      if (!silent && mountedRef.current) setLoading(false);
    }
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  useEffect(() => {
    const onFocus = () => { void refresh(true); };
    window.addEventListener("focus", onFocus);
    const timer = window.setInterval(() => { void refresh(true); }, 60000);
    return () => {
      window.removeEventListener("focus", onFocus);
      window.clearInterval(timer);
    };
  }, [refresh]);

  const collect = useCallback(async (input: CollectInput) => {
    const win = window.open("", "_blank");
    if (!win) {
      throw new Error("浏览器拦截了采集窗口，请允许本站弹出窗口后重试");
    }
    try {
      const doc = win.document;
      doc.open();
      doc.write(
        '<title>正在准备采集</title>' +
          '<body style="margin:0;display:flex;align-items:center;justify-content:center;' +
          'height:100vh;font:15px/1.6 sans-serif;color:#475569;background:#f8fafc">' +
          "正在分析相关岗位关键词，请稍候…</body>",
      );
      doc.close();
    } catch {
      // 提示页写入失败不影响后续跳转。
    }

    let plan: { keywords: string[] } | null = null;
    try {
      plan = await Promise.race([
        planCollection(input).catch(() => null),
        new Promise<null>((resolve) => setTimeout(() => resolve(null), 15000)),
      ]);
    } catch {
      plan = null;
    }
    const keywords = plan?.keywords?.length ? plan.keywords : ["大模型算法"];
    const city = input.city?.includes("上海") ? "020000" : "101010100";
    const url = new URL("https://www.zhipin.com/web/geek/job");
    url.searchParams.set("query", keywords[0]);
    url.searchParams.set("city", city);
    url.searchParams.set("autoboss", "1");
    url.searchParams.set("abkw", keywords.join("|"));
    url.searchParams.set("abpages", "1");
    url.searchParams.set("abcity", city);
    win.location.replace(url.toString());

    void (async () => {
      let before = collectedRef.current.length;
      for (let index = 0; index < 20; index++) {
        await sleep(5000);
        const list = await refresh();
        if (list.length > before) break;
        before = list.length;
      }
    })();

    return { keywords };
  }, [refresh]);

  const byId = useCallback(
    (id: string) => collected.find((job) => job.id === id) ?? jobById(id),
    [collected],
  );

  const todayNew = useMemo(
    () => collected.filter((job) => isToday(job.firstSeenAt)).length,
    [collected],
  );

  const value = useMemo<JobSourceValue>(
    () => ({ collected, loading, error, refresh, collect, byId, todayNew }),
    [collected, loading, error, refresh, collect, byId, todayNew],
  );

  return <JobSourceContext.Provider value={value}>{children}</JobSourceContext.Provider>;
}

export function useJobSource() {
  const ctx = useContext(JobSourceContext);
  if (!ctx) throw new Error("useJobSource 必须在 JobSourceProvider 内使用");
  return ctx;
}
