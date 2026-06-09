const $ = id => document.getElementById(id);

// ---- Theme ----
function initTheme() {
  const btn = $("theme-btn");
  const stored = localStorage.getItem("shoplens-theme") || "light";
  document.documentElement.dataset.theme = stored;
  _syncThemeIcon(stored);
  btn.addEventListener("click", () => {
    const cur = document.documentElement.dataset.theme;
    const next = cur === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = next;
    localStorage.setItem("shoplens-theme", next);
    _syncThemeIcon(next);
    const frame = $("report-frame");
    if (frame?.contentWindow) {
      frame.contentWindow.postMessage({ type: "set-theme", theme: next }, "*");
    }
  });
}
function _syncThemeIcon(theme) {
  const dark = $("theme-icon-dark");
  const light = $("theme-icon-light");
  if (dark) dark.style.display = theme === "dark" ? "none" : "";
  if (light) light.style.display = theme === "dark" ? "" : "none";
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
    el.addEventListener("input", () => { if (display) display.textContent = el.value; });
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
function _formatTime(iso) {
  if (!iso) return "";
  const d = new Date(iso);
  if (isNaN(d)) return "";
  const pad = n => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth()+1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

async function loadHistory() {
  const list = $("history-list");
  const count = $("history-count");
  try {
    const r = await fetch("/api/runs");
    const runs = await r.json();
    count.textContent = runs.length + " 份";
    if (!runs.length) {
      list.innerHTML = '<div class="history-empty">暂无报告</div>';
      return;
    }
    list.innerHTML = runs.map((run, i) => {
      const time = _formatTime(run.created_at);
      return `<div class="history-item" data-url="${run.report_url}" data-idx="${i}">
        <div class="history-kw">${run.keyword}</div>
        ${time ? `<div class="history-time">${time}</div>` : ""}
      </div>`;
    }).join("");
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
  localStorage.setItem("shoplens-pending", jobId);
  setProgress(true, "搜索中...");
  let notFound = 0;
  while (!signal.aborted) {
    try {
      const r = await fetch(`/api/jobs/${encodeURIComponent(jobId)}`);
      if (r.status === 404) {
        notFound++;
        if (notFound >= 3) { localStorage.removeItem("shoplens-pending"); setProgress(false); return; }
        await new Promise(res => setTimeout(res, 1000)); continue;
      }
      notFound = 0;
      const data = await r.json();
      if (data.status === "success") {
        localStorage.removeItem("shoplens-pending"); setProgress(false);
        loadHistory(); setTimeout(() => showReport(data.report_url), 300); return;
      }
      if (data.status === "error") {
        localStorage.removeItem("shoplens-pending");
        setProgress(false, "搜索失败: " + (data.error || "未知错误"));
        setTimeout(() => setProgress(false), 3000); return;
      }
    } catch { /* network error, keep trying */ }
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
  const platBtns = $("platform-btns");
  let controller = null;

  // platform checkbox linkage
  const allCb = platBtns.querySelector('.plat-all');
  const platCbs = platBtns.querySelectorAll('input[type="checkbox"]:not(.plat-all)');
  allCb.addEventListener("change", () => {
    platCbs.forEach(cb => { cb.checked = allCb.checked; });
  });
  platCbs.forEach(cb => {
    cb.addEventListener("change", () => {
      allCb.checked = Array.from(platCbs).every(c => c.checked);
    });
  });

  form.addEventListener("submit", async ev => {
    ev.preventDefault();
    hint.textContent = "";
    if (controller) controller.abort();
    controller = new AbortController();

    const keyword = kw.value.trim();
    if (!keyword) { hint.textContent = "请输入关键词"; return; }

    const checkedPlatforms = Array.from(
      platBtns.querySelectorAll('input[type="checkbox"]:checked:not(.plat-all)')
    ).map(cb => cb.value);
    if (!checkedPlatforms.length) { hint.textContent = "请至少选择一个平台"; return; }
    const platforms = checkedPlatforms.join(",");

    const f = id => parseFloat($(id)?.value) ?? undefined;
    const payload = { keyword, platforms, limit: f("param-limit") || 60, jaccard_threshold: f("param-jaccard") ?? 0.55 };
    const wp = f("param-w-price"), ws = f("param-w-sales"), wr = f("param-w-rating");
    if (wp !== undefined) payload.w_price = wp;
    if (ws !== undefined) payload.w_sales = ws;
    if (wr !== undefined) payload.w_rating = wr;
    const startPrice = f("param-start-price"), endPrice = f("param-end-price");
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

// ---- Init ----
initTheme();
initSliders();
initForm();
checkHealth();
loadHistory();

// resume pending job after refresh
const _pending = localStorage.getItem("shoplens-pending");
if (_pending) {
  const ctrl = new AbortController();
  pollJob(_pending, ctrl.signal);
}
