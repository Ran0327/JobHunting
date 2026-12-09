// ==UserScript==
// @name         BOSS直聘 岗位采集（列表+JD，上传后端/导出）
// @namespace    local.jobhunting
// @version      0.2.0
// @description  在BOSS直聘搜索结果页抓取岗位列表与职位详情，支持多关键词、自动上传到本地后端、导出JSON/CSV
// @match        https://www.zhipin.com/*
// @run-at       document-idle
// @grant        GM_xmlhttpRequest
// @connect      localhost
// @connect      127.0.0.1
// ==/UserScript==

(function () {
  'use strict';

  const CONFIG_KEY = 'bossCollectorConfig';
  const DEFAULT_CONFIG = {
    backend: 'http://localhost:8000',
    token: 'dev-ingest-token',
    keywords: '大模型算法',
    pages: 1,
    city: '101010100',
    maxDetails: 20,
    delay: 2500,
    withDetail: true,
  };

  const STATE = { records: [], lastAt: '', logEl: null, logLines: [] };
  const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

  function loadConfig() {
    try {
      const raw = localStorage.getItem(CONFIG_KEY);
      return Object.assign({}, DEFAULT_CONFIG, raw ? JSON.parse(raw) : {});
    } catch (e) {
      return Object.assign({}, DEFAULT_CONFIG);
    }
  }

  function saveConfig(config) {
    try {
      localStorage.setItem(CONFIG_KEY, JSON.stringify(config));
    } catch (e) {
      // 本地存储不可用时忽略，配置只在本次使用。
    }
  }

  function log(msg) {
    STATE.logLines.push(msg);
    if (STATE.logLines.length > 200) STATE.logLines.shift();
    const el = STATE.logEl;
    if (!el) return;
    const line = document.createElement('div');
    line.textContent = msg;
    el.appendChild(line);
    el.scrollTop = el.scrollHeight;
  }

  function textOf(root, selectors) {
    for (const sel of selectors) {
      const el = root.querySelector(sel);
      if (el && el.textContent.trim()) {
        return el.textContent.trim().replace(/\s+/g, ' ');
      }
    }
    return '';
  }

  function parseSecurityId(href) {
    if (!href) return '';
    try {
      return new URL(href, location.origin).searchParams.get('securityId') || '';
    } catch (e) {
      return '';
    }
  }

  function listFromDom() {
    const cards = document.querySelectorAll('li.job-card-wrapper, .job-card-wrapper');
    const out = [];
    cards.forEach((card) => {
      const a = card.querySelector('a[href*="/job_detail/"]') || card.querySelector('a.job-card-left');
      const href = a ? a.getAttribute('href') || '' : '';
      const tags = Array.from(card.querySelectorAll('.tag-list li'))
        .map((e) => e.textContent.trim())
        .filter(Boolean);
      const jobId = (href.match(/job_detail\/([^/.?]+)\.html/) || [])[1] || '';
      out.push({
        jobId,
        securityId: parseSecurityId(href),
        title: textOf(card, ['.job-name', '.job-title .job-name', '.job-title']),
        salary: textOf(card, ['.salary', '.red']),
        area: textOf(card, ['.job-area', '.job-area-wrapper']),
        company: textOf(card, ['.company-name', '.company-info .company-name']),
        industry: '',
        scale: '',
        stage: '',
        experience: tags[0] || '',
        degree: tags[1] || '',
        tags,
        welfare: [],
        bossName: '',
        bossTitle: '',
        href,
        rawText: (card.innerText || '').replace(/\s+/g, ' ').trim(),
      });
    });
    return out.filter((job) => job.title);
  }

  function mapApiJob(j) {
    return {
      jobId: j.encryptJobId || '',
      securityId: j.securityId || '',
      lid: j.lid || '',
      title: j.jobName || '',
      salary: j.salaryDesc || '',
      area: [j.cityName, j.areaDistrict, j.businessDistrict].filter(Boolean).join(' '),
      company: j.brandName || '',
      industry: j.brandIndustry || '',
      scale: j.brandScaleName || '',
      stage: j.brandStageName || '',
      experience: j.jobExperience || '',
      degree: j.jobDegree || '',
      tags: [...(j.jobLabels || []), ...(j.skills || [])],
      welfare: j.welfareList || [],
      bossName: j.bossName || '',
      bossTitle: j.bossTitle || '',
      href: j.encryptJobId ? '/job_detail/' + j.encryptJobId + '.html' : '',
    };
  }

  async function listFromApi(config) {
    const params = new URLSearchParams(location.search);
    params.set('scene', '1');
    if (!params.get('page')) params.set('page', '1');
    if (!params.get('pageSize')) params.set('pageSize', '30');
    if (!params.get('city')) params.set('city', config.city);
    params.set('_', String(Date.now()));
    const res = await fetch('/wapi/zpgeek/search/joblist.json?' + params.toString(), {
      credentials: 'include',
      headers: { Accept: 'application/json' },
    });
    if (!res.ok) throw new Error('列表接口 HTTP ' + res.status);
    const json = await res.json();
    const list = json && json.zpData && json.zpData.jobList;
    if (json.code !== 0 || !Array.isArray(list)) {
      throw new Error('列表接口返回异常: ' + (json.message || json.code));
    }
    return list.map(mapApiJob);
  }

  async function listByKeyword(keyword, city, page) {
    const params = new URLSearchParams({
      query: keyword,
      city: city,
      page: String(page),
      pageSize: '30',
      scene: '1',
      _: String(Date.now()),
    });
    const res = await fetch('/wapi/zpgeek/search/joblist.json?' + params.toString(), {
      credentials: 'include',
      headers: { Accept: 'application/json' },
    });
    if (!res.ok) throw new Error('列表接口 HTTP ' + res.status);
    const json = await res.json();
    const list = json && json.zpData && json.zpData.jobList;
    if (json.code !== 0 || !Array.isArray(list)) {
      throw new Error('列表接口返回异常: ' + (json.message || json.code));
    }
    return list.map(mapApiJob);
  }

  async function fetchDetail(securityId, lid) {
    const params = new URLSearchParams({ securityId: securityId });
    if (lid) params.set('lid', lid);
    const res = await fetch('/wapi/zpgeek/job/detail.json?' + params.toString(), {
      credentials: 'include',
      headers: { Accept: 'application/json' },
    });
    if (!res.ok) throw new Error('详情接口 HTTP ' + res.status);
    const json = await res.json();
    const info = json && json.zpData && json.zpData.jobInfo;
    if (json.code !== 0 || !info) {
      throw new Error('详情接口返回异常: ' + (json.message || json.code));
    }
    return info;
  }

  async function fetchDetailFromPage(jobId) {
    if (!jobId) return '';
    const res = await fetch('/job_detail/' + encodeURIComponent(jobId) + '.html', {
      credentials: 'include',
      headers: { Accept: 'text/html' },
    });
    if (!res.ok) throw new Error('详情页 HTTP ' + res.status);
    const html = await res.text();
    const doc = new DOMParser().parseFromString(html, 'text/html');
    const node =
      doc.querySelector('.job-sec-text') ||
      doc.querySelector('.job-detail-section .text') ||
      doc.querySelector('.job-sec');
    if (!node) return '';
    const clone = node.cloneNode(true);
    clone.querySelectorAll('br').forEach((el) => el.replaceWith('\n'));
    clone.querySelectorAll('p, div, li, h3, h4').forEach((el) => el.append('\n'));
    return (clone.textContent || '')
      .replace(/[ \t]+\n/g, '\n')
      .replace(/\n{3,}/g, '\n\n')
      .trim();
  }

  function withDetailFields(rec, info) {
    const description = [info.postDescription, info.jobDescription, info.description]
      .find((value) => typeof value === 'string' && value.trim());
    rec.jd = description || '';
    rec.company = rec.company || info.brandName || '';
    rec.industry = rec.industry || info.brandIndustry || '';
    rec.scale = rec.scale || info.brandScaleName || '';
    rec.stage = rec.stage || info.brandStageName || '';
    rec.area = rec.area || [info.cityName, info.areaDistrict, info.businessDistrict].filter(Boolean).join(' ');
    rec.experience = rec.experience || info.jobExperience || '';
    rec.degree = rec.degree || info.jobDegree || '';
    rec.bossName = rec.bossName || info.bossName || '';
    rec.bossTitle = rec.bossTitle || info.bossTitle || '';
    if (!rec.welfare || !rec.welfare.length) rec.welfare = info.welfareList || [];
    return rec;
  }

  function normalizeRecruit(job) {
    const text = `${job.experience || ''} ${job.degree || ''}`;
    if (text.includes('实习')) return 'internship';
    if (text.includes('应届') || text.includes('在校')) return 'campus';
    return 'social';
  }

  function toIngestItem(job) {
    return {
      externalId: job.jobId,
      title: job.title || '',
      company: job.company || '',
      salary: job.salary || '',
      area: job.area || '',
      experience: job.experience || '',
      degree: job.degree || '',
      scale: job.scale || '',
      stage: job.stage || '',
      industry: job.industry || '',
      tags: job.tags || [],
      welfare: job.welfare || [],
      bossName: job.bossName || '',
      bossTitle: job.bossTitle || '',
      jd: job.jd || '',
      url: job.jobId ? 'https://www.zhipin.com/job_detail/' + job.jobId + '.html' : '',
      recruit: normalizeRecruit(job),
      raw: job,
    };
  }

  function textFrom(selectors) {
    for (const selector of selectors) {
      const node = document.querySelector(selector);
      if (node && node.textContent.trim()) {
        return node.textContent.trim().replace(/\s+/g, ' ');
      }
    }
    return '';
  }

  function currentDetailFromPage() {
    const jobId = (location.pathname.match(/job_detail\/([^/.?]+)\.html/) || [])[1] || '';
    const node =
      document.querySelector('.job-sec-text') ||
      document.querySelector('.job-detail-section .text');
    const jd = node ? (node.innerText || node.textContent || '').trim() : '';
    return {
      jobId,
      securityId: '',
      lid: '',
      title: textFrom(['.job-banner .name h1', '.job-banner .name', '.job-primary .name h1', 'h1']),
      salary: textFrom(['.job-banner .salary', '.job-primary .salary', '.salary']),
      company: textFrom(['.company-info .company-name', '.sider-company .company-name', '.company-name']),
      area: textFrom(['.job-banner .text', '.job-location', '.location-address']),
      experience: '',
      degree: '',
      tags: Array.from(
        document.querySelectorAll('.job-keyword-list li, .job-tags span, .tag-list li')
      )
        .map((el) => el.textContent.trim())
        .filter(Boolean),
      jd,
      href: location.pathname,
    };
  }

  function upload(config, records) {
    const items = records.filter((job) => job.jobId).map(toIngestItem);
    if (!items.length) return Promise.resolve({ received: 0, inserted: 0, updated: 0 });
    return new Promise((resolve, reject) => {
      GM_xmlhttpRequest({
        method: 'POST',
        url: config.backend.replace(/\/+$/, '') + '/api/v1/jobs/ingest',
        headers: {
          'Content-Type': 'application/json',
          'X-Ingest-Token': config.token,
        },
        data: JSON.stringify({ source: 'boss', items: items }),
        timeout: 60000,
        onload: (res) => {
          if (res.status >= 200 && res.status < 300) {
            try {
              resolve(JSON.parse(res.responseText || '{}'));
            } catch (e) {
              resolve({});
            }
          } else {
            reject(new Error('上传失败 HTTP ' + res.status + '：' + (res.responseText || '').slice(0, 120)));
          }
        },
        onerror: () => reject(new Error('无法连接后端，请确认地址和 Docker 服务')),
        ontimeout: () => reject(new Error('上传超时')),
      });
    });
  }

  async function collectJobs(config, keywords) {
    const queued = [];
    const seen = new Set();

    if (keywords && keywords.length) {
      for (const keyword of keywords) {
        for (let page = 1; page <= config.pages; page++) {
          let jobs = [];
          try {
            jobs = await listByKeyword(keyword, config.city, page);
            log(`「${keyword}」第 ${page} 页：${jobs.length} 条`);
          } catch (e) {
            log(`「${keyword}」第 ${page} 页失败：${e.message}`);
          }
          for (const job of jobs) {
            const key = job.jobId || job.securityId || job.title + '|' + job.company;
            if (seen.has(key)) continue;
            seen.add(key);
            queued.push(job);
          }
          if (page < config.pages) await sleep(config.delay);
        }
      }
    } else {
      let jobs;
      try {
        jobs = await listFromApi(config);
        log('列表来源：当前页面接口，共 ' + jobs.length + ' 条');
      } catch (e) {
        log('列表接口失败，改用页面DOM解析：' + e.message);
        jobs = listFromDom();
      }
      for (const job of jobs) {
        const key = job.jobId || job.securityId || job.title + '|' + job.company;
        if (seen.has(key)) continue;
        seen.add(key);
        queued.push(job);
      }
    }

    const limit = Math.max(1, Math.min(config.maxDetails || 30, queued.length));
    const result = [];
    for (let index = 0; index < limit; index++) {
      const job = queued[index];
      const rec = Object.assign({}, job, {
        jd: '',
        detailError: '',
        sourceUrl: location.href,
        collectedAt: new Date().toISOString(),
      });
      if (config.withDetail && job.securityId) {
        try {
          const info = await fetchDetail(job.securityId, job.lid);
          withDetailFields(rec, info);
          if (!rec.jd) throw new Error('详情接口未返回描述');
        } catch (firstError) {
          rec.detailError = firstError.message;
          await sleep(3500);
          try {
            const info = await fetchDetail(job.securityId, job.lid);
            withDetailFields(rec, info);
            if (!rec.jd) throw new Error('详情接口未返回描述');
            rec.detailError = '';
          } catch (retryError) {
            rec.detailError = retryError.message;
            try {
              const pageJd = await fetchDetailFromPage(job.jobId);
              if (pageJd) {
                rec.jd = pageJd;
                rec.detailError = '';
              }
            } catch (pageError) {
              rec.detailError += ' / 详情页兜底失败: ' + pageError.message;
            }
          }
        }
        if (index < limit - 1) {
          await sleep(config.delay + Math.floor(Math.random() * 800));
        }
      } else if (config.withDetail && !job.securityId) {
        rec.detailError = '缺少 securityId，无法抓取详情';
      }
      result.push(rec);
      log('进度 ' + (index + 1) + '/' + limit + '：' + (job.title || '(无标题)'));
    }
    return result;
  }

  function stamp() {
    const d = new Date();
    const p = (n) => String(n).padStart(2, '0');
    return (
      d.getFullYear() + p(d.getMonth() + 1) + p(d.getDate()) + '_' + p(d.getHours()) + p(d.getMinutes())
    );
  }

  function download(filename, content, mime) {
    const blob = new Blob([content], { type: mime });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  function toCsv(records) {
    const cols = [
      'collectedAt', 'title', 'salary', 'company', 'industry', 'scale', 'stage',
      'area', 'experience', 'degree', 'tags', 'welfare', 'bossName', 'bossTitle',
      'jobId', 'securityId', 'href', 'jd', 'detailError',
    ];
    const esc = (v) => {
      if (v === null || v === undefined) v = '';
      if (Array.isArray(v)) v = v.join('|');
      const s = String(v).replace(/"/g, '""');
      return /[",\n\r]/.test(s) ? '"' + s + '"' : s;
    };
    const lines = [cols.join(',')];
    for (const r of records) lines.push(cols.map((c) => esc(r[c])).join(','));
    return '\uFEFF' + lines.join('\r\n');
  }

  function exportFiles() {
    if (!STATE.records.length) {
      log('还没有数据，请先抓取');
      return;
    }
    const base = 'boss_jobs_' + stamp();
    download(base + '.json', JSON.stringify(STATE.records, null, 2), 'application/json');
    download(base + '.csv', toCsv(STATE.records), 'text/csv');
    log('已导出 ' + STATE.records.length + ' 条：' + base + '.json / .csv');
  }

  function buildUi() {
    const config = loadConfig();
    const box = document.createElement('div');
    box.id = 'boss-collector';
    box.innerHTML = [
      '<style>',
      '#boss-collector{position:fixed;right:16px;bottom:16px;z-index:999999;width:280px;font:13px/1.5 -apple-system,"Segoe UI",sans-serif;background:#fff;border:1px solid #e3e6eb;border-radius:10px;box-shadow:0 8px 24px rgba(0,0,0,.12);color:#222}',
      '#boss-collector header{display:flex;justify-content:space-between;align-items:center;padding:10px 12px;border-bottom:1px solid #eef0f3;font-weight:600}',
      '#boss-collector .body{padding:10px 12px}',
      '#boss-collector label{display:flex;align-items:center;gap:6px;margin:6px 0}',
      '#boss-collector label.col{display:block}',
      '#boss-collector label.col span{display:block;color:#666;margin-bottom:2px}',
      '#boss-collector input[type=text],#boss-collector input[type=number],#boss-collector input[type=password]{width:100%;box-sizing:border-box;padding:4px 6px;border:1px solid #dfe3e8;border-radius:6px}',
      '#boss-collector .row{display:flex;gap:8px;margin-top:8px}',
      '#boss-collector button{flex:1;padding:7px 10px;border:0;border-radius:7px;background:#00a6a7;color:#fff;cursor:pointer}',
      '#boss-collector button.secondary{background:#eef2f5;color:#333}',
      '#boss-collector button:disabled{opacity:.6;cursor:default}',
      '#boss-collector .log{margin-top:8px;max-height:110px;overflow:auto;background:#f7f9fb;border-radius:6px;padding:6px;font-size:12px;color:#555;white-space:pre-wrap}',
      '#boss-collector .min{cursor:pointer;color:#888;font-weight:400}',
      '</style>',
      '<header><span>BOSS 岗位采集</span><span class="min" title="收起/展开">—</span></header>',
      '<div class="body">',
      '<label class="col"><span>后端地址</span><input type="text" id="bc-backend"></label>',
      '<label class="col"><span>采集令牌</span><input type="password" id="bc-token"></label>',
      '<label class="col"><span>关键词（逗号分隔，留空抓当前页）</span><input type="text" id="bc-keywords"></label>',
      '<div class="row"><label class="col" style="flex:1"><span>每词页数</span><input type="number" id="bc-pages" min="1" step="1"></label>',
      '<label class="col" style="flex:1"><span>城市码</span><input type="text" id="bc-city"></label></div>',
      '<div class="row"><label class="col" style="flex:1"><span>最多详情数</span><input type="number" id="bc-max" min="1" step="1"></label>',
      '<label class="col" style="flex:1"><span>间隔(ms)</span><input type="number" id="bc-delay" min="300" step="100"></label></div>',
      '<label><input type="checkbox" id="bc-detail"> 抓取职位详情 JD</label>',
      '<div class="row"><button id="bc-run">抓取并上传</button><button id="bc-export" class="secondary">导出</button></div>',
      '<div class="row"><button id="bc-current" class="secondary">抓当前详情页 JD</button></div>',
      '<div class="log" id="bc-log"></div>',
      '</div>',
    ].join('');
    document.body.appendChild(box);

    const $ = (id) => box.querySelector(id);
    STATE.logEl = $('#bc-log');
    $('#bc-backend').value = config.backend;
    $('#bc-token').value = config.token;
    $('#bc-keywords').value = config.keywords || '';
    $('#bc-pages').value = config.pages;
    $('#bc-city').value = config.city;
    $('#bc-max').value = config.maxDetails;
    $('#bc-delay').value = config.delay;
    $('#bc-detail').checked = config.withDetail;

    const body = box.querySelector('.body');
    box.querySelector('.min').addEventListener('click', () => {
      body.style.display = body.style.display === 'none' ? '' : 'none';
    });

    function readForm() {
      return {
        backend: $('#bc-backend').value.trim() || DEFAULT_CONFIG.backend,
        token: $('#bc-token').value.trim() || DEFAULT_CONFIG.token,
        keywords: $('#bc-keywords').value.trim(),
        pages: Math.max(1, Number($('#bc-pages').value) || 1),
        city: $('#bc-city').value.trim() || DEFAULT_CONFIG.city,
        maxDetails: Math.max(1, Number($('#bc-max').value) || 30),
        delay: Math.max(300, Number($('#bc-delay').value) || 1200),
        withDetail: $('#bc-detail').checked,
      };
    }

    const runBtn = $('#bc-run');
    runBtn.addEventListener('click', async () => {
      runBtn.disabled = true;
      STATE.logEl.textContent = '';
      STATE.logLines = [];
      const form = readForm();
      saveConfig(form);
      const keywords = form.keywords.split(/[,，\n]/).map((item) => item.trim()).filter(Boolean);
      try {
        STATE.records = await collectJobs(form, keywords);
        STATE.lastAt = new Date().toISOString();
        const res = await upload(form, STATE.records);
        log(`已上传：收到 ${res.received || 0}，新增 ${res.inserted || 0}，更新 ${res.updated || 0}`);
      } catch (e) {
        log('采集失败：' + e.message);
      } finally {
        runBtn.disabled = false;
      }
    });

    $('#bc-current').addEventListener('click', async () => {
      const form = readForm();
      const item = currentDetailFromPage();
      if (!item.jobId) {
        log('请先打开 BOSS 职位详情页，再点这个按钮');
        return;
      }
      if (!item.jd) {
        log('当前页面没读到职位描述，请等页面加载完再试');
        return;
      }
      try {
        const res = await upload(form, [item]);
        log(`已上传当前 JD：新增 ${res.inserted || 0}，更新 ${res.updated || 0}`);
      } catch (e) {
        log('上传失败：' + e.message);
      }
    });

    $('#bc-export').addEventListener('click', exportFiles);
    log('就绪。登录后点「抓取并上传」，或带 autoboss=1 打开页面自动执行');
  }

  async function autoRun() {
    const params = new URLSearchParams(location.search);
    if (params.get('autoboss') !== '1') return;
    const config = loadConfig();
    const keywords = (params.get('abkw') || config.keywords || '')
      .split('|')
      .map((item) => item.trim())
      .filter(Boolean);
    const pages = Math.max(1, Number(params.get('abpages') || config.pages) || 1);
    const city = params.get('abcity') || config.city;
    const form = Object.assign({}, config, { keywords: keywords.join('|'), pages, city });
    try {
      STATE.records = await collectJobs(form, keywords);
      STATE.lastAt = new Date().toISOString();
      const res = await upload(form, STATE.records);
      console.log('[BOSS采集] 上传完成', res);
      document.title = `采集完成 新增${res.inserted || 0} 更新${res.updated || 0}`;
      setTimeout(() => window.close(), 1500);
    } catch (e) {
      console.error('[BOSS采集] 失败', e);
      log('自动采集失败：' + e.message);
      document.title = '采集失败，请查看脚本面板';
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => {
      buildUi();
      void autoRun();
    });
  } else {
    buildUi();
    void autoRun();
  }
})();
