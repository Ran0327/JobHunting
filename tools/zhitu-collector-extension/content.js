(function () {
  "use strict";

  const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

  function status(text) {
    try {
      chrome.runtime.sendMessage({ type: "status", text });
    } catch (error) {
      console.log("[职途采集]", text);
    }
  }

  function textOf(root, selectors) {
    for (const selector of selectors) {
      const node = root.querySelector(selector);
      if (node && node.textContent.trim()) {
        return node.textContent.trim().replace(/\s+/g, " ");
      }
    }
    return "";
  }

  function mapApiJob(job) {
    return {
      jobId: job.encryptJobId || "",
      securityId: job.securityId || "",
      lid: job.lid || "",
      title: job.jobName || "",
      salary: job.salaryDesc || "",
      area: [job.cityName, job.areaDistrict, job.businessDistrict].filter(Boolean).join(" "),
      company: job.brandName || "",
      industry: job.brandIndustry || "",
      scale: job.brandScaleName || "",
      stage: job.brandStageName || "",
      experience: job.jobExperience || "",
      degree: job.jobDegree || "",
      tags: [...(job.jobLabels || []), ...(job.skills || [])],
      welfare: job.welfareList || [],
      bossName: job.bossName || "",
      bossTitle: job.bossTitle || "",
      href: job.encryptJobId ? "/job_detail/" + job.encryptJobId + ".html" : "",
    };
  }

  async function listByKeyword(keyword, city, page) {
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
    if (!response.ok) throw new Error("列表接口 HTTP " + response.status);
    const json = await response.json();
    const list = json && json.zpData && json.zpData.jobList;
    if (json.code !== 0 || !Array.isArray(list)) {
      throw new Error("列表接口异常：" + (json.message || json.code));
    }
    return list.map(mapApiJob);
  }

  async function listFromCurrentPage(city) {
    const params = new URLSearchParams(location.search);
    params.set("scene", "1");
    if (!params.get("page")) params.set("page", "1");
    if (!params.get("pageSize")) params.set("pageSize", "30");
    if (!params.get("city")) params.set("city", city);
    params.set("_", String(Date.now()));
    const response = await fetch("/wapi/zpgeek/search/joblist.json?" + params.toString(), {
      credentials: "include",
      headers: { Accept: "application/json" },
    });
    if (!response.ok) throw new Error("列表接口 HTTP " + response.status);
    const json = await response.json();
    const list = json && json.zpData && json.zpData.jobList;
    if (json.code !== 0 || !Array.isArray(list)) {
      throw new Error("列表接口异常：" + (json.message || json.code));
    }
    return list.map(mapApiJob);
  }

  async function fetchDetail(securityId, lid) {
    const params = new URLSearchParams({ securityId: securityId });
    if (lid) params.set("lid", lid);
    const response = await fetch("/wapi/zpgeek/job/detail.json?" + params.toString(), {
      credentials: "include",
      headers: { Accept: "application/json" },
    });
    if (!response.ok) throw new Error("详情接口 HTTP " + response.status);
    const json = await response.json();
    const info = json && json.zpData && json.zpData.jobInfo;
    if (json.code !== 0 || !info) {
      throw new Error("详情接口异常：" + (json.message || json.code));
    }
    return info;
  }

  async function fetchDetailFromPage(jobId) {
    if (!jobId) return "";
    const response = await fetch("/job_detail/" + encodeURIComponent(jobId) + ".html", {
      credentials: "include",
      headers: { Accept: "text/html" },
    });
    if (!response.ok) throw new Error("详情页 HTTP " + response.status);
    const html = await response.text();
    const doc = new DOMParser().parseFromString(html, "text/html");
    const node =
      doc.querySelector(".job-sec-text") ||
      doc.querySelector(".job-detail-section .text") ||
      doc.querySelector(".job-sec");
    if (!node) return "";
    const clone = node.cloneNode(true);
    clone.querySelectorAll("br").forEach((el) => el.replaceWith("\n"));
    clone.querySelectorAll("p, div, li, h3, h4").forEach((el) => el.append("\n"));
    return (clone.textContent || "")
      .replace(/[ \t]+\n/g, "\n")
      .replace(/\n{3,}/g, "\n\n")
      .trim();
  }

  function withDetailFields(job, info) {
    const description = [info.postDescription, info.jobDescription, info.description].find(
      (value) => typeof value === "string" && value.trim(),
    );
    job.jd = description || "";
    job.company = job.company || info.brandName || "";
    job.industry = job.industry || info.brandIndustry || "";
    job.scale = job.scale || info.brandScaleName || "";
    job.stage = job.stage || info.brandStageName || "";
    job.area =
      job.area ||
      [info.cityName, info.areaDistrict, info.businessDistrict].filter(Boolean).join(" ");
    job.experience = job.experience || info.jobExperience || "";
    job.degree = job.degree || info.jobDegree || "";
    job.bossName = job.bossName || info.bossName || "";
    job.bossTitle = job.bossTitle || info.bossTitle || "";
    if (!job.welfare || !job.welfare.length) job.welfare = info.welfareList || [];
    return job;
  }

  function normalizeRecruit(job) {
    const text = (job.experience || "") + " " + (job.degree || "");
    if (text.includes("实习")) return "internship";
    if (text.includes("应届") || text.includes("在校")) return "campus";
    return "social";
  }

  function toIngestItem(job) {
    return {
      externalId: job.jobId,
      title: job.title || "",
      company: job.company || "",
      salary: job.salary || "",
      area: job.area || "",
      experience: job.experience || "",
      degree: job.degree || "",
      scale: job.scale || "",
      stage: job.stage || "",
      industry: job.industry || "",
      tags: job.tags || [],
      welfare: job.welfare || [],
      bossName: job.bossName || "",
      bossTitle: job.bossTitle || "",
      jd: job.jd || "",
      url: job.jobId ? "https://www.zhipin.com/job_detail/" + job.jobId + ".html" : "",
      recruit: normalizeRecruit(job),
      raw: job,
    };
  }

  function splitKeywords(value) {
    return String(value || "")
      .split(/[,，\n|]/)
      .map((item) => item.trim())
      .filter(Boolean);
  }

  async function collect(config) {
    const keywords = splitKeywords(config.keywords);
    const city = config.city || "101010100";
    const pages = Math.max(1, Number(config.pages) || 1);
    const delay = Math.max(800, Number(config.delay) || 2500);
    const maxDetails = Math.max(1, Number(config.maxDetails) || 20);
    const seen = new Set();
    const queued = [];

    if (keywords.length) {
      for (const keyword of keywords) {
        for (let page = 1; page <= pages; page++) {
          status(`正在抓取「${keyword}」第 ${page} 页…`);
          let jobs = [];
          try {
            jobs = await listByKeyword(keyword, city, page);
          } catch (error) {
            status(`「${keyword}」第 ${page} 页失败：${error.message}`);
          }
          for (const job of jobs) {
            const key = job.jobId || job.securityId || job.title + "|" + job.company;
            if (seen.has(key)) continue;
            seen.add(key);
            queued.push(job);
          }
          if (page < pages) await sleep(delay);
        }
      }
    } else {
      status("正在抓取当前页面…");
      const jobs = await listFromCurrentPage(city);
      for (const job of jobs) {
        const key = job.jobId || job.securityId || job.title + "|" + job.company;
        if (seen.has(key)) continue;
        seen.add(key);
        queued.push(job);
      }
    }

    const limit = Math.min(maxDetails, queued.length);
    const records = [];
    for (let index = 0; index < limit; index++) {
      const job = queued[index];
      status(`抓取详情 ${index + 1}/${limit}：${job.title || "(无标题)"}`);
      if (!config.withDetail || !job.securityId) {
        records.push(toIngestItem(job));
        continue;
      }
      try {
        const info = await fetchDetail(job.securityId, job.lid);
        withDetailFields(job, info);
        if (!job.jd) throw new Error("详情接口未返回描述");
      } catch (firstError) {
        await sleep(3500);
        try {
          const info = await fetchDetail(job.securityId, job.lid);
          withDetailFields(job, info);
          if (!job.jd) throw new Error("详情接口未返回描述");
        } catch (retryError) {
          try {
            const pageJd = await fetchDetailFromPage(job.jobId);
            if (pageJd) job.jd = pageJd;
          } catch (pageError) {
            job.detailError = retryError.message + " / 详情页兜底失败：" + pageError.message;
          }
        }
      }
      records.push(toIngestItem(job));
      if (index < limit - 1) {
        await sleep(delay + Math.floor(Math.random() * 800));
      }
    }
    return records;
  }

  async function runAndUpload(config) {
    try {
      const records = await collect(config);
      status(`抓取完成，共 ${records.length} 条，正在上传…`);
      chrome.runtime.sendMessage({ type: "upload", records, config });
    } catch (error) {
      status("采集失败：" + error.message);
    }
  }

  chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
    if (message.type === "runCollect") {
      sendResponse({ ok: true, started: true });
      void runAndUpload(message.config);
      return false;
    }
    return false;
  });

  const params = new URLSearchParams(location.search);
  if (params.get("autoboss") === "1") {
    const autoKeywords = String(params.get("abkw") || "").split("|").filter(Boolean).join(",");
    const autoConfig = {
      keywords: autoKeywords,
      city: params.get("abcity") || "101010100",
      pages: Number(params.get("abpages") || 1),
      maxDetails: 20,
      delay: 2500,
      withDetail: true,
    };
    setTimeout(() => {
      void runAndUpload(autoConfig);
    }, 1200);
  }
})();
