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

const $ = (id) => document.getElementById(id);

function fill(config) {
  $("backend").value = config.backend || DEFAULT_CONFIG.backend;
  $("ingestToken").value = config.ingestToken || "";
  $("keywords").value = config.keywords || "";
  $("pages").value = config.pages || 1;
  $("city").value = config.city || DEFAULT_CONFIG.city;
  $("maxDetails").value = config.maxDetails || 20;
  $("delay").value = config.delay || 2500;
  $("withDetail").checked = config.withDetail !== false;
}

function read() {
  return {
    backend: $("backend").value.trim() || DEFAULT_CONFIG.backend,
    ingestToken: $("ingestToken").value.trim(),
    keywords: $("keywords").value.trim(),
    pages: Math.max(1, Number($("pages").value) || 1),
    city: $("city").value.trim() || DEFAULT_CONFIG.city,
    maxDetails: Math.max(1, Number($("maxDetails").value) || 20),
    delay: Math.max(800, Number($("delay").value) || 2500),
    withDetail: $("withDetail").checked,
  };
}

function renderStatus(lastStatus) {
  if (lastStatus && lastStatus.text) {
    $("status").textContent = lastStatus.text;
  }
}

function renderResult(lastResult) {
  if (!lastResult) {
    $("result").textContent = "";
    return;
  }
  $("result").textContent =
    `最近一次：新增 ${lastResult.inserted || 0}，更新 ${lastResult.updated || 0}`;
}

async function load() {
  const stored = await chrome.storage.local.get(["config", "lastStatus", "lastResult"]);
  fill(Object.assign({}, DEFAULT_CONFIG, stored.config || {}));
  renderStatus(stored.lastStatus);
  renderResult(stored.lastResult);
}

$("start").addEventListener("click", async () => {
  const config = read();
  await chrome.storage.local.set({ config });
  $("start").disabled = true;
  $("status").textContent = "正在启动采集…";
  try {
    const result = await chrome.runtime.sendMessage({ type: "startCollect", config });
    if (result && result.ok === false) {
      $("status").textContent = result.error || "启动失败";
    }
  } catch (error) {
    $("status").textContent = "启动失败：" + error.message;
  } finally {
    setTimeout(() => {
      $("start").disabled = false;
    }, 1200);
  }
});

chrome.storage.onChanged.addListener((changes, area) => {
  if (area !== "local") return;
  if (changes.lastStatus) renderStatus(changes.lastStatus.newValue);
  if (changes.lastResult) renderResult(changes.lastResult.newValue);
});

void load();
