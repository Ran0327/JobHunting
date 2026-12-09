const DEFAULT_CONFIG = {
  backend: "http://zhitu.betterme1024.com",
  ingestToken: "",
  keywords: "大模型算法",
  pages: 1,
  city: "101010100",
  maxDetails: 20,
  delay: 2500,
  withDetail: true,
};

async function getConfig() {
  const stored = await chrome.storage.local.get("config");
  return Object.assign({}, DEFAULT_CONFIG, stored.config || {});
}

async function setBadge(text, color) {
  await chrome.action.setBadgeText({ text: text || "" });
  if (color) {
    await chrome.action.setBadgeBackgroundColor({ color });
  }
}

async function startCollect(config) {
  const merged = Object.assign({}, DEFAULT_CONFIG, config || {});
  await chrome.storage.local.set({ config: merged });
  await setBadge("…", "#3f7e9b");
  await chrome.storage.local.set({ lastStatus: { at: Date.now(), text: "正在查找 BOSS 页面…" } });

  const tabs = await chrome.tabs.query({ url: "https://www.zhipin.com/*" });
  let tab = tabs[0];
  if (!tab) {
    tab = await chrome.tabs.create({ url: "https://www.zhipin.com/web/geek/job" });
    await new Promise((resolve) => setTimeout(resolve, 3000));
  }
  await chrome.tabs.update(tab.id, { active: true });
  await chrome.storage.local.set({ lastStatus: { at: Date.now(), text: "已通知页面开始采集…" } });

  try {
    const result = await chrome.tabs.sendMessage(tab.id, {
      type: "runCollect",
      config: merged,
    });
    return result || { ok: true };
  } catch (error) {
    const message =
      "无法连接 BOSS 页面，请先打开并登录 www.zhipin.com 后重试";
    await chrome.storage.local.set({ lastStatus: { at: Date.now(), text: message } });
    await setBadge("!", "#be123c");
    return { ok: false, error: message };
  }
}

async function uploadRecords(records, config) {
  const merged = Object.assign({}, DEFAULT_CONFIG, config || {});
  const items = (records || []).filter((item) => item && item.externalId);
  if (!items.length) {
    await setBadge("0", "#94a3b8");
    await chrome.storage.local.set({ lastStatus: { at: Date.now(), text: "没有可上传的岗位" } });
    return { received: 0, inserted: 0, updated: 0 };
  }

  const url = merged.backend.replace(/\/+$/, "") + "/api/v1/jobs/ingest";
  let response;
  try {
    response = await fetch(url, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-Ingest-Token": merged.ingestToken || "",
      },
      body: JSON.stringify({ source: "boss", items }),
    });
  } catch (error) {
    const text = "无法连接职途后端：" + error.message;
    await chrome.storage.local.set({ lastStatus: { at: Date.now(), text } });
    await setBadge("!", "#be123c");
    throw new Error(text);
  }

  if (!response.ok) {
    const detail = (await response.text()).slice(0, 160);
    const text = "上传失败 HTTP " + response.status + "：" + detail;
    await chrome.storage.local.set({ lastStatus: { at: Date.now(), text } });
    await setBadge("!", "#be123c");
    throw new Error(text);
  }

  const data = await response.json();
  const result = {
    received: data.received || items.length,
    inserted: data.inserted || 0,
    updated: data.updated || 0,
  };
  await chrome.storage.local.set({
    lastResult: Object.assign({ at: Date.now() }, result),
    lastStatus: {
      at: Date.now(),
      text: `上传完成：新增 ${result.inserted}，更新 ${result.updated}`,
    },
  });
  await setBadge(String(result.inserted + result.updated), "#3f7e9b");
  return result;
}

chrome.runtime.onInstalled.addListener(async () => {
  const stored = await chrome.storage.local.get("config");
  if (!stored.config) {
    await chrome.storage.local.set({ config: DEFAULT_CONFIG });
  }
  await setBadge("", "#3f7e9b");
});

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message.type === "startCollect") {
    startCollect(message.config)
      .then((result) => sendResponse(result))
      .catch((error) => sendResponse({ ok: false, error: error.message }));
    return true;
  }
  if (message.type === "upload") {
    uploadRecords(message.records, message.config)
      .then((result) => sendResponse({ ok: true, ...result }))
      .catch((error) => sendResponse({ ok: false, error: error.message }));
    return true;
  }
  if (message.type === "status") {
    chrome.storage.local.set({ lastStatus: { at: Date.now(), text: message.text } });
  }
  return false;
});
