import asyncio
import json
import socket
import urllib.request

import websockets

COLLECT_JS = r"""
async (config) => {
  const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
  const city = config.city || "101010100";
  const pages = Math.max(1, Number(config.pages) || 1);
  const delay = Math.max(800, Number(config.delay) || 1500);
  const maxDetails = Math.max(1, Number(config.maxDetails) || 20);
  const keywords = String(config.keywords || "")
    .split(/[,，\n|]/)
    .map((item) => item.trim())
    .filter(Boolean);
  const seen = new Set();
  const queued = [];

  async function fetchList(keyword, page) {
    const params = new URLSearchParams({
      query: keyword,
      city: city,
      page: String(page),
      pageSize: "30",
      scene: "1",
      _: String(Date.now()),
    });
    const response = await fetch("/wapi/zpgeek/search/joblist.json?" + params.toString(), {
      credentials: "include",
      headers: { Accept: "application/json" },
    });
    if (!response.ok) throw new Error("list HTTP " + response.status);
    const json = await response.json();
    const rows = json && json.zpData && json.zpData.jobList;
    if (json.code !== 0 || !Array.isArray(rows)) {
      throw new Error("list " + (json.message || json.code));
    }
    return rows;
  }

  async function fetchDetail(securityId, lid) {
    const params = new URLSearchParams({ securityId: securityId });
    if (lid) params.set("lid", lid);
    const response = await fetch("/wapi/zpgeek/job/detail.json?" + params.toString(), {
      credentials: "include",
      headers: { Accept: "application/json" },
    });
    const json = await response.json();
    const info = json && json.zpData && json.zpData.jobInfo;
    if (json.code !== 0 || !info) throw new Error("detail " + (json.message || json.code));
    return info;
  }

  for (const keyword of keywords) {
    for (let page = 1; page <= pages; page++) {
      try {
        const rows = await fetchList(keyword, page);
        for (const row of rows) {
          const key = row.encryptJobId || row.securityId || row.jobName + "|" + row.brandName;
          if (seen.has(key)) continue;
          seen.add(key);
          queued.push(row);
        }
      } catch (error) {
        console.warn("[collect]", keyword, page, error.message);
      }
      if (page < pages) await sleep(delay);
    }
  }

  const limit = Math.min(maxDetails, queued.length);
  const records = [];
  for (let index = 0; index < limit; index++) {
    const row = queued[index];
    const record = {
      externalId: row.encryptJobId || "",
      title: row.jobName || "",
      company: row.brandName || "",
      salary: row.salaryDesc || "",
      area: [row.cityName, row.areaDistrict, row.businessDistrict].filter(Boolean).join(" "),
      experience: row.jobExperience || "",
      degree: row.jobDegree || "",
      scale: row.brandScaleName || "",
      stage: row.brandStageName || "",
      industry: row.brandIndustry || "",
      tags: [...(row.jobLabels || []), ...(row.skills || [])],
      welfare: row.welfareList || [],
      bossName: row.bossName || "",
      bossTitle: row.bossTitle || "",
      jd: "",
      url: row.encryptJobId
        ? "https://www.zhipin.com/job_detail/" + row.encryptJobId + ".html"
        : "",
      recruit: "social",
      raw: row,
    };
    if (row.securityId) {
      try {
        const info = await fetchDetail(row.securityId, row.lid);
        const description = [info.postDescription, info.jobDescription, info.description].find(
          (value) => typeof value === "string" && value.trim(),
        );
        record.jd = description || "";
        record.company = record.company || info.brandName || "";
        record.industry = record.industry || info.brandIndustry || "";
        record.scale = record.scale || info.brandScaleName || "";
        record.experience = record.experience || info.jobExperience || "";
        record.degree = record.degree || info.jobDegree || "";
        record.bossName = record.bossName || info.bossName || "";
        record.bossTitle = record.bossTitle || info.bossTitle || "";
        if (!record.welfare.length) record.welfare = info.welfareList || [];
        if (!record.area) {
          record.area = [info.cityName, info.areaDistrict, info.businessDistrict]
            .filter(Boolean)
            .join(" ");
        }
      } catch (error) {
        console.warn("[collect] detail", error.message);
      }
      await sleep(delay + Math.floor(Math.random() * 500));
    }
    records.push(record);
  }
  return records;
}
"""


def _browser_host() -> str:
    return socket.gethostbyname("browser")


def _pick_page(host: str) -> dict:
    with urllib.request.urlopen(f"http://{host}:9222/json/list", timeout=5) as response:
        targets = json.loads(response.read())
    for target in targets:
        if target.get("type") == "page":
            return target
    request = urllib.request.Request(
        f"http://{host}:9222/json/new?about:blank", method="PUT"
    )
    with urllib.request.urlopen(request, timeout=5) as response:
        return json.loads(response.read())


async def _cdp_call(ws, method: str, params: dict | None, msg_id: int) -> dict:
    await ws.send(json.dumps({"id": msg_id, "method": method, "params": params or {}}))
    while True:
        raw = await ws.recv()
        data = json.loads(raw)
        if data.get("id") == msg_id:
            return data.get("result", {})


async def collect_boss(config: dict, host: str | None = None) -> list[dict]:
    """通过 CDP 连接云浏览器，在用户已登录的 BOSS 会话里抓取岗位。"""
    host = host or _browser_host()
    page = _pick_page(host)
    ws_url = str(page["webSocketDebuggerUrl"]).replace("127.0.0.1", host)
    expression = f"({COLLECT_JS})({json.dumps(config, ensure_ascii=False)})"

    async with websockets.connect(
        ws_url,
        max_size=None,
        origin=f"http://{host}:9222",
        open_timeout=10,
    ) as ws:
        await _cdp_call(ws, "Page.enable", None, 1)
        await _cdp_call(
            ws,
            "Page.navigate",
            {"url": "https://www.zhipin.com/web/geek/job"},
            2,
        )
        await asyncio.sleep(4)
        result = await _cdp_call(
            ws,
            "Runtime.evaluate",
            {
                "expression": expression,
                "awaitPromise": True,
                "returnByValue": True,
                "timeout": 180000,
            },
            3,
        )
    value = result.get("result", {}).get("value")
    return value or []
