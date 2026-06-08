const $ = id => document.getElementById(id);

// ---- Theme ----
function initTheme() {
  const btn = $("theme-btn");
  const stored = localStorage.getItem("pricebot-theme") || "light";
  document.documentElement.dataset.theme = stored;
  btn.textContent = stored === "dark" ? "☀" : "☾";
  btn.addEventListener("click", () => {
    const cur = document.documentElement.dataset.theme;
    const next = cur === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = next;
    localStorage.setItem("pricebot-theme", next);
    btn.textContent = next === "dark" ? "☀" : "☾";
    // notify report iframe of theme change
    const frame = $("report-frame");
    if (frame && frame.contentWindow) {
      frame.contentWindow.postMessage({ type: "set-theme", theme: next }, "*");
    }
  });
}

// ---- Sliders ----
function initSliders() {
  const ids = ["param-limit", "param-jaccard", "param-w-price", "param-w-sales", "param-w-rating"];
  const pv = { "param-limit": "pv-limit", "param-jaccard": "pv-jaccard", "param-w-price": "pv-w-price", "param-w-sales": "pv-w-sales", "param-w-rating": "pv-w-rating" };
  ids.forEach(id => {
    const el = $(id);
    if (!el) return;
    const display = $(pv[id]);
    if (display) display.textContent = el.value;
    el.addEventListener("input", () => {
      if (display) display.textContent = el.value;
    });
  });
}

// ---- Health ----
async function checkHealth() {
  const badge = $("health-badge");
  try {
    const r = await fetch("/api/health");
    const d = await r.json();
    badge.className = d.status === "ok" ? "badge ok" : "badge err";
  } catch { badge.className = "badge err"; }
}

// ---- History ----
async function loadHistory() {
  const list = $("history-list");
  const count = $("history-count");
  try {
    const r = await fetch("/api/runs");
    const runs = await r.json();
    count.textContent = runs.length + "份";
    if (!runs.length) {
      list.innerHTML = '<div class="history-empty">暂无报告</div>';
      return;
    }
    list.innerHTML = runs.map((run, i) =>
      `<div class="history-item" data-url="${run.report_url}" data-idx="${i}">${run.keyword}</div>`
    ).join("");
    list.querySelectorAll(".history-item").forEach(el => {
      el.addEventListener("click", () => {
        list.querySelectorAll(".history-item").forEach(e => e.classList.remove("active"));
        el.classList.add("active");
        showReport(el.dataset.url);
      });
    });
  } catch { count.textContent = ""; }
}

// ---- Report display ----
function showReport(url) {
  $("welcome").classList.add("hidden");
  const frame = $("report-frame");
  frame.classList.remove("hidden");
  const theme = document.documentElement.dataset.theme || "light";
  const sep = url.indexOf("?") === -1 ? "?" : "&";
  frame.src = url + sep + "theme=" + theme;
  // also send theme via postMessage after load
  frame.onload = function() {
    try { frame.contentWindow.postMessage({ type: "set-theme", theme: theme }, "*"); } catch(e) {}
  };
}

// ---- Run job ----
async function runJob(payload) {
  const r = await fetch("/api/run", {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!r.ok) throw new Error(await r.text() || "请求失败");
  return (await r.json()).job_id;
}

async function pollJob(jobId, signal) {
  setProgress(true, "搜索中...");
  while (!signal.aborted) {
    const r = await fetch(`/api/jobs/${encodeURIComponent(jobId)}`);
    const data = await r.json();
    if (data.status === "success") {
      setProgress(false);
      loadHistory();
      setTimeout(() => showReport(data.report_url), 300);
      return;
    }
    if (data.status === "error") {
      setProgress(false, "搜索失败: " + (data.error || "未知错误"));
      setTimeout(() => setProgress(false), 3000);
      return;
    }
    await new Promise(r => setTimeout(r, 800));
  }
}

function setProgress(show, text) {
  const el = $("job-status");
  const txt = $("job-text");
  if (show) {
    el.classList.remove("hidden");
    txt.textContent = text || "搜索中...";
  } else {
    el.classList.add("hidden");
  }
}

function initForm() {
  const form = $("run-form");
  const btn = $("run-btn");
  const hint = $("run-hint");
  const kw = $("keyword");
  const platSel = $("platform-select");
  let controller = null;

  form.addEventListener("submit", async ev => {
    ev.preventDefault();
    hint.textContent = "";
    if (controller) controller.abort();
    controller = new AbortController();

    const keyword = kw.value.trim();
    if (!keyword) { hint.textContent = "请输入关键词"; return; }

    let platforms;
    const sel = platSel.value;
    if (sel === "all") platforms = "taobao,1688";
    else platforms = sel;

    const f = id => parseFloat($(id)?.value) ?? undefined;
    const payload = {
      keyword,
      platforms,
      limit: f("param-limit") || 60,
      jaccard_threshold: f("param-jaccard") ?? 0.55,
    };
    const wp = f("param-w-price"), ws = f("param-w-sales"), wr = f("param-w-rating");
    if (wp !== undefined) payload.w_price = wp;
    if (ws !== undefined) payload.w_sales = ws;
    if (wr !== undefined) payload.w_rating = wr;

    // new search params
    const startPrice = f("param-start-price");
    const endPrice = f("param-end-price");
    if (startPrice) payload.start_price = startPrice;
    if (endPrice) payload.end_price = endPrice;

    const sortVal = $("param-sort")?.value;
    if (sortVal) payload.sort = sortVal;

    const shopType = $("param-shop-type")?.value;
    if (shopType && shopType !== "all") payload.shop_type_filter = shopType;

    const minDiscount = f("param-min-discount");
    if (minDiscount) payload.min_discount = minDiscount;

    const locationFilter = $("param-location-filter")?.value?.trim();
    if (locationFilter) payload.location_filter = locationFilter;

    btn.disabled = true;
    try {
      const jobId = await runJob(payload);
      await pollJob(jobId, controller.signal);
    } catch (e) {
      hint.textContent = String(e?.message || e);
    } finally {
      btn.disabled = false;
    }
  });
}

initTheme();
initSliders();
checkHealth();
loadHistory();
initForm();
