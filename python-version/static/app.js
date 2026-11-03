/* QA Auditor frontend - vanilla JS single page app */
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const main = $("#main");
const state = { meta: null, processes: [], filters: {}, pollTimer: null };

/* ---------- icons ---------- */
const I = (d) => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${d}</svg>`;
const icons = {
  dashboard: I('<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/>'),
  calls: I('<path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1.9.4 1.8.7 2.7a2 2 0 0 1-.5 2.1L8 9.8a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.7.7a2 2 0 0 1 1.7 2z"/>'),
  audits: I('<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="m9 12 2 2 4-4"/>'),
  advisors: I('<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.9M16 3.1a4 4 0 0 1 0 7.8"/>'),
  sop: I('<path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20V2H6.5A2.5 2.5 0 0 0 4 4.5v15z"/><path d="M8 7h8M8 11h6"/>'),
  scorecards: I('<rect x="4" y="3" width="16" height="18" rx="2"/><path d="M8 8h8M8 12h8M8 16h5"/>'),
  rca: I('<circle cx="12" cy="12" r="9"/><path d="M12 8v4l3 2"/>'),
  coaching: I('<path d="M22 10 12 5 2 10l10 5 10-5z"/><path d="M6 12v5c3 2 9 2 12 0v-5"/>'),
  reports: I('<path d="M3 3v18h18"/><path d="M7 15l4-4 3 3 5-6"/>'),
  calibration: I('<path d="M12 2v4M12 18v4M4.9 4.9l2.8 2.8M16.3 16.3l2.8 2.8M2 12h4M18 12h4M4.9 19.1l2.8-2.8M16.3 7.7l2.8-2.8"/>'),
  settings: I('<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/>'),
  upload: I('<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="m17 8-5-5-5 5M12 3v12"/>'),
  download: I('<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="m7 10 5 5 5-5M12 15V3"/>'),
  chev: I('<path d="m6 9 6 6 6-6"/>'),
  back: I('<path d="m15 18-6-6 6-6"/>'),
  refresh: I('<path d="M21 12a9 9 0 1 1-3-6.7L21 8"/><path d="M21 3v5h-5"/>'),
  plus: I('<path d="M12 5v14M5 12h14"/>'),
  spark: I('<path d="M12 3l1.9 5.8L20 10l-5.1 3.6L16.5 20 12 16.3 7.5 20l1.6-6.4L4 10l6.1-1.2z"/>'),
  trash: I('<path d="M3 6h18M8 6V4h8v2M19 6l-1 14H6L5 6"/>'),
  swap: I('<path d="M7 16V4m0 0L3 8m4-4 4 4M17 8v12m0 0 4-4m-4 4-4-4"/>'),
  doc: I('<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6"/>'),
};

const NAV = [
  ["dashboard", "Dashboard"], ["calls", "Calls"], ["audits", "AI Audits"], ["advisors", "Advisors"],
  ["sop", "SOP Knowledge Base"], ["scorecards", "QA Scorecards"], ["rca", "RCA"], ["coaching", "Coaching"],
  ["reports", "Reports"], ["calibration", "AI Calibration"], ["settings", "Settings"],
];

/* ---------- api ---------- */
async function api(path, opts = {}) {
  const o = { ...opts };
  if (o.json !== undefined) { o.body = JSON.stringify(o.json); o.headers = { "Content-Type": "application/json" }; delete o.json; }
  const r = await fetch(path, o);
  if (r.status === 401) { renderLogin(); throw new Error("login required"); }
  const ct = r.headers.get("content-type") || "";
  const data = ct.includes("json") ? await r.json() : await r.text();
  if (!r.ok) throw new Error((data && data.detail) || r.statusText);
  return data;
}
function toast(msg, bad = false) {
  const t = document.createElement("div");
  t.className = "toast" + (bad ? " bad" : "");
  t.textContent = msg;
  $("#toast").appendChild(t);
  setTimeout(() => t.remove(), bad ? 6000 : 3000);
}
function modal(html) { $("#modalCard").innerHTML = html; $("#modal").classList.remove("hidden"); }
function closeModal() { $("#modal").classList.add("hidden"); }
$("#modal").addEventListener("click", (e) => { if (e.target.id === "modal") closeModal(); });
const qs = (o) => new URLSearchParams(Object.entries(o).filter(([, v]) => v !== "" && v != null)).toString();

/* ---------- formatting ---------- */
const fmtT = (s) => { s = Math.floor(s || 0); return `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`; };
const num = (v, d = 1) => (v === null || v === undefined ? "–" : (+v).toFixed(d).replace(/\.0$/, ""));
const passMark = () => +(state.meta?.settings?.pass_mark || 85);
const scoreCls = (v) => (v == null ? "" : v >= passMark() ? "good" : v < 60 ? "bad" : "");
const RES = { met: "Met", partial: "Partial", not_met: "Not Met", na: "na" };
const RES_CHIP = { met: "ok", partial: "warn", not_met: "bad", na: "gray" };
function statusChip(s) {
  const m = { Queued: "gray spin", Transcribing: "blue spin", Auditing: "blue spin", Pending: "warn", Reviewed: "ok", Failed: "bad", Disputed: "bad" };
  return `<span class="chip ${m[s] || "gray"}">${esc(s)}</span>`;
}
const processName = (id) => state.processes.find((p) => p.id === id)?.name || "—";
const procOptions = (sel, all = true) =>
  (all ? `<option value="">All processes</option>` : "") +
  state.processes.map((p) => `<option value="${p.id}" ${+sel === p.id ? "selected" : ""}>${esc(p.name)}</option>`).join("");
function bars(items, { max = 100, suffix = "%", color = "", link } = {}) {
  if (!items.length) return `<div class="empty small">No data yet</div>`;
  const m = Math.max(max, ...items.map((i) => i.value));
  return items.map((i) => `<div class="bar-row"><div class="ellipsis" title="${esc(i.label)}">${link ? link(i) : esc(i.label)}</div>
    <div class="bar ${i.color || color}"><i style="width:${(i.value / m) * 100}%"></i></div><div class="small" style="text-align:right">${num(i.value)}${suffix}</div></div>`).join("");
}
function emptyBox(msg, action = "") {
  return `<div class="empty">${icons.audits}<div style="margin-top:8px">${msg}</div>${action ? `<div style="margin-top:14px">${action}</div>` : ""}</div>`;
}

/* ---------- router ---------- */
function renderNav(active) {
  $("#nav").innerHTML = NAV.map(([k, label]) => `<a href="#/${k}" class="${k === active ? "active" : ""}">${icons[k]}<span>${label}</span>${k === "audits" && state.pending ? `<span class="badge">${state.pending}</span>` : ""}</a>`).join("");
}
async function route() {
  clearInterval(state.pollTimer);
  const [page, id] = location.hash.replace(/^#\/?/, "").split("/");
  const p = page || "dashboard";
  renderNav(p === "audit" ? "audits" : p);
  main.innerHTML = `<div class="empty">Loading…</div>`;
  try {
    const fn = PAGES[p] || PAGES.dashboard;
    await fn(id);
  } catch (e) {
    if (e.message !== "login required") main.innerHTML = `<div class="notice red">${esc(e.message)}</div>`;
  }
}
async function refreshMeta() {
  state.meta = await api("/api/meta");
  state.processes = await api("/api/processes");
  $("#brandName").textContent = state.meta.settings.company_name || "E-Commerce AI";
}
function keyWarning() {
  const k = state.meta?.keys || {};
  const miss = [!k.sarvam && "SARVAM_API_KEY", !k.gemini && "GEMINI_API_KEY"].filter(Boolean);
  return miss.length ? `<div class="notice mb">Add <b>${miss.join("</b> and <b>")}</b> in Replit → Secrets, then restart the app. Until then audio calls can't be transcribed/audited. You can explore with demo data from Settings.</div>` : "";
}

/* ================= DASHBOARD ================= */
async function pageDashboard() {
  const f = state.filters;
  const d = await api("/api/dashboard?" + qs({ process_id: f.process_id, date_from: f.date_from, date_to: f.date_to }));
  state.pending = d.kpis.pending_review; renderNav("dashboard");
  const k = d.kpis;
  main.innerHTML = `
  <div class="page-head"><div><h1>Dashboard</h1><p>Quality overview across audited calls</p></div>${filterBar()}</div>
  ${keyWarning()}
  ${!k.audited ? `<div class="card">${emptyBox("No audited calls yet. Upload a process SOP + scorecard, then upload call recordings.", `<a class="btn primary" href="#/calls">${icons.upload} Upload calls</a> <a class="btn" href="#/settings">Load demo data</a>`)}</div>` : `
  <div class="grid g6">
    ${kpi("Audited calls", k.audited, `${k.pending_review} pending review`)}
    ${kpi("Avg final score", num(k.avg_final), `AI avg ${num(k.avg_ai)}`, "score")}
    ${kpi("Pass rate", num(k.pass_rate) + "%", `Pass mark ${k.pass_mark}`)}
    ${kpi("SOP compliance", num(k.avg_sop) + "%", "Avg steps followed")}
    ${kpi("Fatal calls", k.fatal, `${num(k.fatal_rate)}% of calls`, k.fatal ? "bad" : "")}
    ${kpi("Status", Object.entries(d.status).map(([s, n]) => `${n} ${s}`).join(" · ") || "–", "", "", true)}
  </div>
  <div class="grid g2 mt">
    <div class="card card-pad trend"><h3>Score trend</h3><div class="sub">Average final score by call date</div>${trendSvg(d.trend)}</div>
    <div class="card card-pad"><h3>Most missed parameters</h3><div class="sub">% of applicable calls marked Not Met / Partial</div><div class="mt">
      ${bars(d.params.slice(0, 8).map((p) => ({ label: p.parameter, value: p.rate, color: p.rate > 40 ? "red" : p.rate > 20 ? "amber" : "green" })))}</div></div>
  </div>
  <div class="grid g2 mt">
    <div class="card card-pad"><h3>Score by process</h3><div class="mt">${bars(d.by_process.map((p) => ({ label: `${p.process} (${p.count})`, value: p.avg || 0 })), { suffix: "" })}</div></div>
    <div class="card card-pad"><h3>Top call drivers</h3><div class="mt">${bars(d.drivers.map(([l, v]) => ({ label: l, value: v })), { max: 0, suffix: "" })}</div></div>
  </div>`}`;
  bindFilters(pageDashboard);
}
function kpi(l, v, s = "", cls = "", small = false) {
  return `<div class="card kpi"><div class="l">${l}</div><div class="v ${cls === "score" ? "score" : ""}" style="${cls === "bad" ? "color:var(--bad)" : ""}${small ? ";font-size:13px;font-weight:600;line-height:1.5" : ""}">${v}</div><div class="s">${s}</div></div>`;
}
function filterBar(extra = "") {
  const f = state.filters;
  return `<div class="filters">${extra}
    <select class="input" data-f="process_id">${procOptions(f.process_id)}</select>
    <input class="input" type="date" data-f="date_from" value="${f.date_from || ""}" title="From">
    <input class="input" type="date" data-f="date_to" value="${f.date_to || ""}" title="To"></div>`;
}
function bindFilters(rerender) {
  $$("[data-f]").forEach((el) => el.addEventListener("change", () => { state.filters[el.dataset.f] = el.value; rerender(); }));
}
function trendSvg(t) {
  if (t.length < 2) return `<div class="empty small">Need calls on at least 2 days</div>`;
  const W = 600, H = 190, P = 28, mn = 0, mx = 100;
  const x = (i) => P + (i * (W - P * 2)) / (t.length - 1), y = (v) => H - P - ((v - mn) / (mx - mn)) * (H - P * 2);
  const pts = t.map((d, i) => `${x(i)},${y(d.avg)}`).join(" ");
  const pm = passMark();
  return `<svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="none">
    ${[0, 50, 100].map((g) => `<line x1="${P}" x2="${W - P}" y1="${y(g)}" y2="${y(g)}" stroke="#eef1f6"/><text x="4" y="${y(g) + 4}" font-size="10" fill="#94a3b8">${g}</text>`).join("")}
    <line x1="${P}" x2="${W - P}" y1="${y(pm)}" y2="${y(pm)}" stroke="#22c55e" stroke-dasharray="4 4"/>
    <polyline points="${pts}" fill="none" stroke="#2563eb" stroke-width="2.5"/>
    ${t.map((d, i) => `<circle cx="${x(i)}" cy="${y(d.avg)}" r="3.5" fill="#2563eb"><title>${d.date}: ${d.avg} (${d.count} calls)</title></circle>`).join("")}
    <text x="${P}" y="${H - 6}" font-size="10" fill="#94a3b8">${t[0].date}</text><text x="${W - P}" y="${H - 6}" font-size="10" fill="#94a3b8" text-anchor="end">${t[t.length - 1].date}</text>
  </svg><div class="legend"><span><i style="background:#2563eb"></i>Avg score</span><span><i style="background:#22c55e"></i>Pass mark</span></div>`;
}

/* ================= CALLS (upload + queue) ================= */
async function pageCalls() {
  if (!state.processes.length) {
    main.innerHTML = `<div class="page-head"><div><h1>Calls</h1><p>Upload call recordings for AI audit</p></div></div>${keyWarning()}
    <div class="card">${emptyBox("Create a process first: upload its SOP and scorecard in the SOP Knowledge Base.", `<a class="btn primary" href="#/sop">${icons.plus} Create process</a>`)}</div>`;
    return;
  }
  main.innerHTML = `
  <div class="page-head"><div><h1>Calls</h1><p>Upload recordings — they are transcribed by Sarvam and audited by Gemini automatically</p></div></div>
  ${keyWarning()}
  <div class="grid" style="grid-template-columns:minmax(0,1fr) minmax(0,1.6fr)">
    <div class="card card-pad">
      <h3>Upload calls</h3><div class="sub">Audio: mp3, wav, m4a, ogg, aac, flac, webm (up to 2 hours). Or a .txt transcript.</div>
      <div class="grid g2 mt">
        <div style="grid-column:1/-1"><label class="f">Process *</label><select class="input" id="u_proc">${procOptions(state.filters.upload_proc || state.processes[0].id, false)}</select></div>
        <div><label class="f">Advisor name</label><input class="input" id="u_adv" placeholder="e.g. Isha"></div>
        <div><label class="f">Team lead</label><input class="input" id="u_tl"></div>
        <div><label class="f">Case ID</label><input class="input" id="u_case"></div>
        <div><label class="f">Suborder</label><input class="input" id="u_sub"></div>
        <div><label class="f">Call date & time</label><input class="input" type="datetime-local" id="u_dt"></div>
        <div><label class="f">Call ID <span class="muted">(single file)</span></label><input class="input" id="u_cid" placeholder="defaults to file name"></div>
      </div>
      <div class="drop mt" id="drop">${icons.upload}<b>Drop recordings here or click to browse</b><div class="small muted">Multiple files allowed — each file becomes one call (file name = Call ID)</div></div>
      <input type="file" id="u_files" multiple accept="audio/*,.mp3,.wav,.m4a,.ogg,.aac,.flac,.webm,.amr,.opus,.txt" hidden>
      <div class="files" id="u_list"></div>
      <button class="btn primary mt" id="u_go" style="width:100%;justify-content:center" disabled>${icons.spark} Upload & audit</button>
      <div class="small muted mt">Tip: put metadata in the file name, e.g. <code>788202835096.mp3</code>. Advisor/TL apply to all files in this batch.</div>
    </div>
    <div class="card">
      <div class="card-pad row" style="padding-bottom:10px"><div><h3>Processing queue</h3><div class="sub">Auto-refreshes while calls are processing</div></div><div class="spacer"></div>
        <input class="input" id="c_q" placeholder="Search call / advisor / case" style="width:220px"></div>
      <div class="tbl-wrap" id="c_tbl"></div>
    </div>
  </div>`;
  const files = [];
  const list = $("#u_list"), go = $("#u_go"), inp = $("#u_files"), drop = $("#drop");
  const showFiles = () => { list.innerHTML = files.map((f, i) => `<span class="chip blue">${esc(f.name)} · ${(f.size / 1048576).toFixed(1)}MB <a href="#" data-rm="${i}">✕</a></span>`).join(""); go.disabled = !files.length; };
  list.addEventListener("click", (e) => { if (e.target.dataset.rm) { e.preventDefault(); files.splice(+e.target.dataset.rm, 1); showFiles(); } });
  drop.onclick = () => inp.click();
  inp.onchange = () => { files.push(...inp.files); inp.value = ""; showFiles(); };
  ["dragover", "dragenter"].forEach((ev) => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.add("over"); }));
  ["dragleave", "drop"].forEach((ev) => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.remove("over"); }));
  drop.addEventListener("drop", (e) => { files.push(...e.dataTransfer.files); showFiles(); });
  go.onclick = async () => {
    const fd = new FormData();
    fd.append("process_id", $("#u_proc").value);
    state.filters.upload_proc = $("#u_proc").value;
    [["advisor", "#u_adv"], ["team_lead", "#u_tl"], ["case_id", "#u_case"], ["suborder", "#u_sub"], ["call_id", "#u_cid"]].forEach(([k, s]) => fd.append(k, $(s).value));
    fd.append("call_datetime", ($("#u_dt").value || "").replace("T", " "));
    files.forEach((f) => fd.append("files", f));
    go.disabled = true; go.innerHTML = "Uploading…";
    try {
      const r = await api("/api/calls", { method: "POST", body: fd });
      toast(`${r.created.length} call(s) queued for audit`);
      files.length = 0; showFiles(); loadQueue();
    } catch (e) { toast(e.message, true); }
    go.innerHTML = `${icons.spark} Upload & audit`; go.disabled = !files.length;
  };
  $("#c_q").addEventListener("input", debounce(loadQueue, 300));
  await loadQueue();
  state.pollTimer = setInterval(() => { if ($("#c_tbl")?.dataset.busy === "1") loadQueue(); }, 4000);
}
async function loadQueue() {
  const rows = await api("/api/calls?" + qs({ q: $("#c_q")?.value || "", limit: 200 }));
  const el = $("#c_tbl"); if (!el) return;
  el.dataset.busy = rows.some((r) => ["Queued", "Transcribing", "Auditing"].includes(r.status)) ? "1" : "0";
  el.innerHTML = rows.length ? `<table class="tbl"><tr><th>Call ID</th><th>Advisor</th><th>Process</th><th>Uploaded</th><th>Status</th><th>Score</th><th></th></tr>
    ${rows.map((r) => `<tr class="${r.audit?.call_summary ? "click" : ""}" data-id="${r.id}">
      <td><b>${esc(r.call_id)}</b><div class="small muted">${r.call_type === "Transcript" ? "Transcript" : esc(r.audio_name)}</div></td>
      <td>${esc(r.advisor || "—")}</td><td>${esc(processName(r.process_id))}</td><td class="small">${esc(r.created_at)}</td>
      <td>${statusChip(r.status)}${r.error ? `<div class="err" style="max-width:260px">${esc(r.error)}</div>` : ""}</td>
      <td class="score ${scoreCls(r.final_score)}">${num(r.final_score)}</td>
      <td style="white-space:nowrap">${r.status === "Failed" ? `<button class="btn sm" data-retry="${r.id}">${icons.refresh} Retry</button>` : ""}
        <button class="btn sm ghost danger" data-del="${r.id}" title="Delete">${icons.trash}</button></td></tr>`).join("")}</table>` : emptyBox("No calls uploaded yet");
  el.onclick = async (e) => {
    const retry = e.target.closest("[data-retry]"), del = e.target.closest("[data-del]");
    if (retry) { await api(`/api/calls/${retry.dataset.retry}/reaudit`, { method: "POST", json: { retranscribe: false } }); toast("Re-queued"); return loadQueue(); }
    if (del) { if (confirm("Delete this call and its audit?")) { await api(`/api/calls/${del.dataset.del}`, { method: "DELETE" }); loadQueue(); } return; }
    const tr = e.target.closest("tr.click"); if (tr) location.hash = `#/audit/${tr.dataset.id}`;
  };
}
const debounce = (fn, ms) => { let t; return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); }; };

/* ================= AI AUDITS LIST ================= */
async function pageAudits() {
  const f = state.filters;
  const rows = (await api("/api/calls?" + qs({ process_id: f.process_id, status: f.status, advisor: f.advisor, q: f.q, fatal: f.fatal, date_from: f.date_from, date_to: f.date_to })))
    .filter((r) => ["Pending", "Reviewed", "Disputed"].includes(r.status) || f.status);
  const advisors = [...new Set(rows.map((r) => r.advisor).filter(Boolean))].sort();
  main.innerHTML = `
  <div class="page-head"><div><h1>AI Audits</h1><p>${rows.length} audited calls · click a call to open the full audit</p></div>
    ${filterBar(`<input class="input" data-f="q" placeholder="Search…" value="${esc(f.q || "")}" style="min-width:160px">
      <select class="input" data-f="status"><option value="">All statuses</option>${["Pending", "Reviewed", "Disputed", "Failed"].map((s) => `<option ${f.status === s ? "selected" : ""}>${s}</option>`).join("")}</select>
      <select class="input" data-f="advisor"><option value="">All advisors</option>${advisors.map((a) => `<option ${f.advisor === a ? "selected" : ""}>${esc(a)}</option>`).join("")}</select>
      <select class="input" data-f="fatal"><option value="">Fatal: any</option><option value="1" ${f.fatal === "1" ? "selected" : ""}>Fatal only</option></select>`)}</div>
  <div class="card tbl-wrap">${rows.length ? `<table class="tbl"><tr><th>Call ID</th><th>Process</th><th>Advisor</th><th>Call date</th><th>Driver</th><th>AI</th><th>Final</th><th>SOP %</th><th>Fatal</th><th>Status</th></tr>
    ${rows.map((r) => `<tr class="click" data-id="${r.id}"><td><b>${esc(r.call_id)}</b></td><td>${esc(processName(r.process_id))}</td><td>${esc(r.advisor || "—")}</td>
      <td class="small">${esc(r.call_datetime)}</td><td class="small">${esc(r.audit?.call_driver || "")}</td>
      <td class="score">${num(r.ai_score)}</td><td class="score ${scoreCls(r.final_score)}">${num(r.final_score)}</td><td>${num(r.sop_compliance)}%</td>
      <td>${r.fatal ? `<span class="chip bad">Fatal</span>` : `<span class="muted">—</span>`}</td><td>${statusChip(r.status)}</td></tr>`).join("")}</table>`
    : emptyBox("No audits match these filters")}</div>`;
  bindFilters(pageAudits);
  $(".tbl")?.addEventListener("click", (e) => { const tr = e.target.closest("tr.click"); if (tr) location.hash = `#/audit/${tr.dataset.id}`; });
}

/* ================= AUDIT DETAIL ================= */
async function pageAudit(id) {
  const c = await api(`/api/calls/${id}`);
  state.call = c;
  state.review = { on: false, overrides: JSON.parse(JSON.stringify(c.overrides || {})) };
  renderAudit();
  if (["Queued", "Transcribing", "Auditing"].includes(c.status))
    state.pollTimer = setInterval(async () => { const n = await api(`/api/calls/${id}`); if (n.status !== state.call.status) { clearInterval(state.pollTimer); pageAudit(id); } }, 4000);
}
function renderAudit() {
  const c = state.call, a = c.audit || {}, rv = state.review;
  const snap = Object.fromEntries((a.scorecard_snapshot || []).map((p) => [p.id, p]));
  const adv = String(a.advisor_speaker_id ?? "0");
  const params = a.parameters || [];
  const processing = ["Queued", "Transcribing", "Auditing"].includes(c.status);
  // group by section
  const secs = [];
  params.forEach((r) => { const p = snap[r.param_id] || {}; let s = secs.find((x) => x.name === p.section); if (!s) secs.push((s = { name: p.section, items: [] })); s.items.push({ r, p }); });

  main.innerHTML = `
  <div class="row mb"><a class="btn ghost sm" href="#/audits">${icons.back} All audits</a><div class="spacer"></div>
    ${c.audio_path ? `<button class="btn sm" id="a_retx" title="Run Sarvam transcription again">${icons.refresh} Re-transcribe</button>` : ""}
    ${c.transcript?.length ? `<button class="btn sm" id="a_rerun" title="Run the Gemini audit again on this transcript">${icons.spark} Re-audit</button>` : ""}
    <button class="btn sm ghost danger" id="a_del">${icons.trash} Delete</button></div>
  <div class="card audit-head">
    <div class="row" style="align-items:flex-start">
      <div style="flex:1;min-width:260px">
        <div class="row"><h2>${esc(c.call_id)}</h2><span class="chip">${esc(c.process?.name || "")}</span>${statusChip(c.status)}${c.fatal ? `<span class="chip bad">Fatal: ${esc((c.fatal_params || []).join(", "))}</span>` : ""}</div>
        <div class="audit-meta">Advisor ${esc(c.advisor || "-")} · Case ${esc(c.case_id || "-")} · Suborder ${esc(c.suborder || "-")} · ${esc(c.call_datetime)} · ${fmtT(c.duration)} min
          <a href="#" id="a_edit" class="small" style="margin-left:6px">Edit details</a></div>
      </div>
      <div class="scores">
        <div class="sc"><div class="l">AI Score</div><div class="v">${num(c.ai_score)}</div></div>
        <div class="sc"><div class="l">Final Score</div><div class="v ${scoreCls(c.final_score) === "bad" ? "" : ""}">${num(c.final_score)}</div></div>
        <div class="sc"><div class="l">SOP Compliance</div><div class="v">${c.sop_compliance == null ? "–" : num(c.sop_compliance) + "%"}</div></div>
      </div>
      <div class="row">
        <a class="btn" href="/api/calls/${c.id}/report" target="_blank">${icons.download} Export Report</a>
        ${a.parameters ? `<button class="btn primary" id="a_review">${rv.on ? "Close review" : c.status === "Reviewed" ? "Edit review" : "Review"}</button>` : ""}
      </div>
    </div>
    ${c.error ? `<div class="notice red mt">${esc(c.error)}</div>` : ""}
    ${processing ? `<div class="notice blue mt">This call is <b>${esc(c.status.toLowerCase())}</b>. The page refreshes automatically when the audit is ready.</div>` : ""}
    ${a.call_summary ? `<div class="summary">${esc(a.call_summary)}</div>` : ""}
    ${rv.on ? reviewBar(c) : c.reviewed_at ? `<div class="small muted mt">Reviewed by <b>${esc(c.reviewer)}</b> on ${esc(c.reviewed_at)}${c.review_comments ? ` — “${esc(c.review_comments)}”` : ""}</div>` : ""}
  </div>
  <div class="cols">
    <div class="card col">
      <div class="col-head"><div class="row"><div><h3>Conversation Transcript</h3><div class="sub">${c.call_type === "Transcript" ? "Uploaded transcript" : "Voice"} · ${(c.transcript || []).length} turns${c.language ? " · " + esc(c.language) : ""}</div></div><div class="spacer"></div>
        ${c.transcript?.length && a.parameters ? `<button class="btn sm ghost" id="a_swap" title="Advisor and customer labels are wrong? Swap them">${icons.swap} Swap speakers</button>` : ""}</div>
        ${c.audio_path ? `<audio id="player" controls preload="metadata" src="/api/calls/${c.id}/audio"></audio>` : ""}</div>
      <div class="col-body" id="trans">${(c.transcript || []).map((t, i) => {
        const isAdv = String(t.speaker) === adv;
        return `<div class="turn ${isAdv ? "" : "cust"}" id="turn${i}" data-start="${t.start}"><div class="who ${isAdv ? "adv" : "cus"}">${isAdv ? "ADVISOR" : "CUSTOMER"}<span class="t" data-seek="${t.start}">${fmtT(t.start)}</span></div><div class="tx">${esc(t.text)}</div></div>`;
      }).join("") || `<div class="empty small">${processing ? "Transcribing…" : "No transcript"}</div>`}</div>
    </div>
    <div class="card col">
      <div class="col-head"><h3>AI QA Findings</h3><div class="sub">${params.length} parameters evaluated${rv.on ? " · <b style='color:var(--primary)'>Review mode: change any result</b>" : ""}</div></div>
      <div class="col-body" id="findings">${secs.map((s) => {
        const sec = (c.sections || {})[s.name] || {};
        return `<div class="sec"><div class="sec-h">${icons.chev}<span>${esc(s.name)}</span><span class="tot">${num(sec.earned)} / ${num(sec.possible)}${sec.na ? ` (${sec.na} n/a)` : ""}</span></div>
          <div class="sec-b">${s.items.map(({ r, p }) => paramCard(r, p)).join("")}</div></div>`;
      }).join("") || `<div class="empty small">${processing ? "Auditing…" : "No findings"}</div>`}
      ${a.sop_steps?.length ? `<div class="sec"><div class="sec-h">${icons.chev}<span>SOP Compliance Checklist</span><span class="tot">${num(c.sop_compliance)}%</span></div><div class="sec-b">
        ${a.sop_steps.map((s) => `<div class="chk ${s.status}"><span class="ic">${s.status === "followed" ? "✓" : s.status === "not_followed" ? "✕" : "–"}</span><div>${esc(s.step)}${s.note ? `<div class="small muted">${esc(s.note)}</div>` : ""}</div></div>`).join("")}</div></div>` : ""}
      </div>
    </div>
    <div class="card col"><div class="col-body ins">${insights(a)}</div></div>
  </div>`;
  bindAudit();
}
function curRes(r) { const o = state.review.overrides[r.param_id]; return o ? { result: o.result, score: o.score ?? r.score, comment: o.comment || "", changed: true } : { result: r.result, score: r.score, changed: false }; }
function paramCard(r, p) {
  const cur = curRes(r), rv = state.review.on;
  const mx = p.max_score;
  return `<div class="prm ${cur.changed ? "changed" : ""} ${rv ? "open" : ""}" data-pid="${r.param_id}">
    <div class="prm-h"><span class="dot ${cur.result}"></span><span class="nm ellipsis" title="${esc(p.parameter)}">${esc(p.parameter)}${p.fatal ? `<span class="fat">FATAL</span>` : ""}</span>
      ${cur.changed ? `<span class="chip blue" title="AI said ${RES[r.result]}">QA edited</span>` : ""}
      <span class="chip ${RES_CHIP[cur.result]}">${RES[cur.result]}</span><span class="pt">${cur.result === "na" ? "0" : num(cur.score)}/${num(mx)}</span></div>
    <div class="prm-b">
      <div>${esc(r.observation)}</div>
      ${r.evidence_quote ? `<div class="ev">“${esc(r.evidence_quote)}” ${r.evidence_time ? `<a href="#" data-jump="${esc(r.evidence_time)}">${esc(r.evidence_time)}</a>` : ""}</div>` : ""}
      ${r.sop_reference ? `<div class="ref">SOP: ${esc(r.sop_reference)}</div>` : ""}
      ${p.description ? `<div class="ref">Check: ${esc(p.description)}</div>` : ""}
      ${cur.changed && !rv ? `<div class="ref"><b>AI result:</b> ${RES[r.result]} (${num(r.score)}) ${cur.comment ? ` · <b>QA note:</b> ${esc(cur.comment)}` : ""}</div>` : ""}
      ${rv ? `<div class="ovr">
        <select class="input" data-ov="result">${["met", "partial", "not_met", "na"].filter((x) => x !== "na" || p.na_allowed).map((x) => `<option value="${x}" ${cur.result === x ? "selected" : ""}>${RES[x] === "na" ? "N/A" : RES[x]}</option>`).join("")}</select>
        <input class="input" type="number" step="0.5" min="0" max="${mx}" data-ov="score" value="${cur.score}" ${cur.result === "partial" ? "" : "disabled"} title="Marks">
        <input class="input" data-ov="comment" placeholder="QA comment (why changed)" value="${esc(cur.comment || "")}"></div>` : ""}
    </div></div>`;
}
function insights(a) {
  if (!a.call_summary) return `<div class="empty small">Insights appear after the audit</div>`;
  const list = (xs) => (xs && xs.length ? `<ul>${xs.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>` : `<p class="muted">—</p>`);
  const sent = { positive: "😊 Positive", neutral: "😐 Neutral", negative: "😟 Negative" };
  return `
    <h5>Customer intent</h5><p>${esc(a.customer_intent)}</p>
    <h5>Call driver</h5><p>${esc(a.call_driver)} › ${esc(a.sub_driver)}</p>
    <h5>Customer behaviour</h5><p>${esc(a.customer_behaviour)}</p>
    <h5>Advisor behaviour</h5><p>${esc(a.advisor_behaviour)}</p>
    <div class="good"><h5>Advisor strengths</h5>${list(a.advisor_strengths)}</div>
    <div class="gap"><h5>Advisor gap</h5>${list(a.advisor_gaps)}</div>
    <h5>Coaching tips</h5>${list(a.coaching_tips)}
    <h5>Sentiment</h5><p>${sent[a.customer_sentiment_start] || ""} → ${sent[a.customer_sentiment_end] || ""}</p>
    <h5>Resolution</h5><p>${esc((a.resolution_status || "").replace("_", " "))} · Repeat-call risk: <b>${esc(a.repeat_call_risk)}</b></p>
    <h5>Root cause (RCA)</h5><p><span class="chip">${esc(a.root_cause_category)}</span> ${esc(a.root_cause_detail)}</p>
    ${a.compliance_flags?.length ? `<div class="gap"><h5>Compliance flags</h5>${list(a.compliance_flags)}</div>` : ""}`;
}
function reviewBar(c) {
  return `<div class="notice blue mt"><div class="row">
    <input class="input" id="rv_name" placeholder="Reviewer name" value="${esc(c.reviewer || localStorage.getItem("qa_reviewer") || "")}" style="width:170px">
    <input class="input" id="rv_com" placeholder="Overall review comments" value="${esc(c.review_comments || "")}" style="flex:1;min-width:200px">
    <button class="btn" id="rv_save">Save draft</button><button class="btn danger" id="rv_disp">Mark disputed</button>
    <button class="btn primary" id="rv_submit">Submit review</button></div>
    <div class="small" style="margin-top:6px">Change any parameter result below. Final score is recalculated on save; the AI score is kept for calibration.</div></div>`;
}
function bindAudit() {
  const c = state.call;
  $$(".sec-h").forEach((h) => (h.onclick = () => h.parentElement.classList.toggle("closed")));
  $("#findings")?.addEventListener("click", (e) => {
    const j = e.target.closest("[data-jump]");
    if (j) { e.preventDefault(); jumpTo(j.dataset.jump); return; }
    const h = e.target.closest(".prm-h"); if (h && !state.review.on) h.parentElement.classList.toggle("open");
  });
  $("#findings")?.addEventListener("change", (e) => {
    const card = e.target.closest(".prm"); if (!card) return;
    const pid = card.dataset.pid, r = c.audit.parameters.find((x) => x.param_id === pid);
    const p = c.audit.scorecard_snapshot.find((x) => x.id === pid);
    const res = $("[data-ov=result]", card).value, sc = +$("[data-ov=score]", card).value, com = $("[data-ov=comment]", card).value;
    const score = res === "met" ? p.max_score : res === "partial" ? Math.min(p.max_score, Math.max(0, sc)) : 0;
    if (res === r.result && score === r.score && !com) delete state.review.overrides[pid];
    else state.review.overrides[pid] = { result: res, score, comment: com };
    const open = $$(".sec.closed").map((s) => $(".sec-h span", s).textContent);
    const scroll = $("#findings").scrollTop;
    renderAudit();
    $$(".sec").forEach((s) => { if (open.includes($(".sec-h span", s).textContent)) s.classList.add("closed"); });
    $("#findings").scrollTop = scroll;
  });
  $("#trans")?.addEventListener("click", (e) => { const s = e.target.closest("[data-seek]"); if (s) seek(+s.dataset.seek); });
  const player = $("#player");
  if (player) player.addEventListener("timeupdate", () => {
    const t = player.currentTime; let cur = null;
    $$(".turn").forEach((el) => { if (+el.dataset.start <= t) cur = el; });
    $$(".turn.flash").forEach((el) => el !== cur && el.classList.remove("flash"));
    if (cur && !cur.classList.contains("flash")) { cur.classList.add("flash"); }
  });
  $("#a_review") && ($("#a_review").onclick = () => { state.review.on = !state.review.on; if (!state.review.on) state.review.overrides = JSON.parse(JSON.stringify(c.overrides || {})); renderAudit(); });
  const save = async (extra) => {
    const name = $("#rv_name").value.trim();
    if (extra.final && !name) return toast("Enter reviewer name", true);
    localStorage.setItem("qa_reviewer", name);
    try {
      state.call = await api(`/api/calls/${c.id}/review`, { method: "POST", json: { overrides: state.review.overrides, reviewer: name, comments: $("#rv_com").value, ...extra } });
      if (extra.final || extra.dispute) state.review.on = false;
      toast(extra.final ? "Review submitted" : extra.dispute ? "Marked as disputed" : "Draft saved");
      renderAudit();
    } catch (e) { toast(e.message, true); }
  };
  $("#rv_save") && ($("#rv_save").onclick = () => save({}));
  $("#rv_submit") && ($("#rv_submit").onclick = () => save({ final: true }));
  $("#rv_disp") && ($("#rv_disp").onclick = () => save({ dispute: true }));
  $("#a_swap") && ($("#a_swap").onclick = async () => { state.call = await api(`/api/calls/${c.id}/swap-speakers`, { method: "POST" }); renderAudit(); });
  $("#a_rerun") && ($("#a_rerun").onclick = async () => { if (!confirm("Run the AI audit again? QA edits on this call will be cleared.")) return; await api(`/api/calls/${c.id}/reaudit`, { method: "POST", json: { retranscribe: false } }); toast("Re-audit started"); pageAudit(c.id); });
  $("#a_retx") && ($("#a_retx").onclick = async () => { if (!confirm("Transcribe the audio again and re-audit?")) return; await api(`/api/calls/${c.id}/reaudit`, { method: "POST", json: { retranscribe: true } }); toast("Re-transcription started"); pageAudit(c.id); });
  $("#a_del").onclick = async () => { if (confirm("Delete this call and its audit?")) { await api(`/api/calls/${c.id}`, { method: "DELETE" }); location.hash = "#/audits"; } };
  $("#a_edit").onclick = (e) => { e.preventDefault(); editCallModal(c); };
}
function seek(t) { const p = $("#player"); if (p) { p.currentTime = t; p.play(); } }
function jumpTo(stamp) {
  const [m, s] = stamp.split(":").map(Number); const t = m * 60 + s;
  let best = null; $$(".turn").forEach((el) => { if (+el.dataset.start <= t + 1) best = el; });
  best = best || $(".turn");
  if (best) { best.scrollIntoView({ behavior: "smooth", block: "center" }); best.classList.add("flash"); setTimeout(() => best.classList.remove("flash"), 1800); }
  seek(t);
}
function editCallModal(c) {
  modal(`<h3>Edit call details</h3><div class="grid g2">
    ${[["call_id", "Call ID"], ["advisor", "Advisor"], ["team_lead", "Team lead"], ["case_id", "Case ID"], ["suborder", "Suborder"], ["call_datetime", "Call date/time"]].map(([k, l]) => `<div><label class="f">${l}</label><input class="input" data-k="${k}" value="${esc(c[k] || "")}"></div>`).join("")}
    <div style="grid-column:1/-1"><label class="f">Process</label><select class="input" data-k="process_id">${procOptions(c.process_id, false)}</select><div class="small muted">Changing process needs a Re-audit to apply the new scorecard.</div></div></div>
    <div class="row mt"><div class="spacer"></div><button class="btn" onclick="closeModal()">Cancel</button><button class="btn primary" id="ec_save">Save</button></div>`);
  $("#ec_save").onclick = async () => {
    const data = {}; $$("#modalCard [data-k]").forEach((el) => (data[el.dataset.k] = el.dataset.k === "process_id" ? +el.value : el.value));
    state.call = await api(`/api/calls/${c.id}`, { method: "PUT", json: data }); closeModal(); renderAudit();
  };
}

/* ================= ADVISORS ================= */
async function pageAdvisors() {
  const f = state.filters;
  const rows = await api("/api/advisors?" + qs({ process_id: f.process_id, date_from: f.date_from, date_to: f.date_to }));
  main.innerHTML = `<div class="page-head"><div><h1>Advisors</h1><p>Advisor-wise quality performance (lowest first)</p></div>${filterBar()}</div>
  <div class="card tbl-wrap">${rows.length ? `<table class="tbl"><tr><th>Advisor</th><th>Team lead</th><th>Calls</th><th>Avg final</th><th>Avg AI</th><th>SOP %</th><th>Pass rate</th><th>Fatal</th><th>Top gaps</th><th></th></tr>
  ${rows.map((r) => `<tr><td><b>${esc(r.advisor)}</b></td><td>${esc(r.team_lead || "—")}</td><td>${r.calls}</td>
    <td class="score ${scoreCls(r.avg_final)}">${num(r.avg_final)}</td><td>${num(r.avg_ai)}</td><td>${num(r.avg_sop)}%</td>
    <td><div class="bar ${r.pass_rate >= 80 ? "green" : r.pass_rate >= 50 ? "amber" : "red"}" style="width:90px;display:inline-block;vertical-align:middle"><i style="width:${r.pass_rate}%"></i></div> <span class="small">${num(r.pass_rate)}%</span></td>
    <td>${r.fatal ? `<span class="chip bad">${r.fatal}</span>` : "0"}</td>
    <td class="small">${r.top_gaps.map(([g, n]) => `${esc(g)} <span class="muted">(${n})</span>`).join("<br>") || "—"}</td>
    <td><a class="btn sm" href="#/audits" data-adv="${esc(r.advisor)}">Calls</a></td></tr>`).join("")}</table>` : emptyBox("No audited calls yet")}</div>`;
  bindFilters(pageAdvisors);
  $$("[data-adv]").forEach((a) => (a.onclick = () => { state.filters.advisor = a.dataset.adv; }));
}

/* ================= SOP KNOWLEDGE BASE ================= */
async function pageSop(id) {
  await refreshMeta();
  if (id) return processDetail(+id);
  main.innerHTML = `<div class="page-head"><div><h1>SOP Knowledge Base</h1><p>One process per call type / LOB. Each has its SOP documents and an audit scorecard.</p></div>
    <button class="btn primary" id="np">${icons.plus} New process</button></div>
  <div class="grid g3">${state.processes.map((p) => `<a class="card card-pad" href="#/sop/${p.id}" style="color:inherit">
    <div class="row"><h3 style="flex:1">${esc(p.name)}</h3>${p.lob ? `<span class="chip blue">${esc(p.lob)}</span>` : ""}</div>
    <div class="sub" style="margin:4px 0 12px">${esc(p.description || "")}</div>
    <div class="row small"><span class="chip ${p.sop_chars ? "ok" : "warn"}">${p.sop_chars ? `${(p.sop_files || []).length} SOP file(s)` : "No SOP"}</span>
      <span class="chip ${p.scorecard?.length ? "ok" : "warn"}">${p.scorecard?.length ? p.scorecard.length + " parameters" : "No scorecard"}</span>
      <span class="chip">${p.calls} calls</span><span class="chip gray">v${p.version}</span></div></a>`).join("") || `<div class="card" style="grid-column:1/-1">${emptyBox("No processes yet. Create one for each call type you audit (e.g. Wrong Product Received, Refund Status).")}</div>`}</div>`;
  $("#np").onclick = () => {
    modal(`<h3>New process</h3>
      <label class="f">Process name *</label><input class="input" id="np_name" placeholder="e.g. Sexual Wellness – Post Delivery">
      <div class="grid g2 mt"><div><label class="f">LOB</label><input class="input" id="np_lob" placeholder="e.g. IB Vernac BLR"></div>
      <div><label class="f">Key terms <span class="muted">(comma separated)</span></label><input class="input" id="np_kt" placeholder="Snapdeal, suborder, invoice"></div></div>
      <label class="f mt">Description</label><textarea class="input" id="np_desc" rows="2"></textarea>
      <div class="small muted mt">Key terms help Sarvam spell brand/product words correctly.</div>
      <div class="row mt"><div class="spacer"></div><button class="btn" onclick="closeModal()">Cancel</button><button class="btn primary" id="np_go">Create</button></div>`);
    $("#np_go").onclick = async () => {
      const fd = new FormData(); fd.append("name", $("#np_name").value); fd.append("lob", $("#np_lob").value); fd.append("keyterms", $("#np_kt").value); fd.append("description", $("#np_desc").value);
      if (!$("#np_name").value.trim()) return toast("Name required", true);
      const p = await api("/api/processes", { method: "POST", body: fd }); closeModal(); location.hash = `#/sop/${p.id}`;
    };
  };
}
async function processDetail(id) {
  const p = await api(`/api/processes/${id}`);
  main.innerHTML = `<div class="row mb"><a class="btn ghost sm" href="#/sop">${icons.back} All processes</a></div>
  <div class="page-head"><div><h1>${esc(p.name)}</h1><p>${esc(p.lob || "")} ${p.description ? "· " + esc(p.description) : ""} · version ${p.version}</p></div>
    <div class="row"><button class="btn" id="pd_edit">Edit</button><button class="btn danger" id="pd_del">${icons.trash} Delete</button></div></div>
  <div class="grid g2">
    <div class="card card-pad"><h3>1. SOP documents</h3><div class="sub">PDF, DOCX, XLSX, TXT. The AI audits every call against this text.</div>
      <div class="drop mt" id="sop_drop">${icons.doc}<b>Upload SOP files</b><div class="small muted">Adds to existing SOP text</div></div>
      <input type="file" id="sop_in" multiple accept=".pdf,.docx,.xlsx,.txt,.md" hidden>
      <div class="mt">${(p.sop_files || []).map((f) => `<div class="row small" style="padding:4px 0">${icons.doc.replace("<svg", '<svg width="15" height="15"')}<b>${esc(f.name)}</b><span class="muted">${f.chars} chars · ${esc(f.uploaded_at)}</span></div>`).join("") || `<div class="muted small">No SOP uploaded yet</div>`}</div>
      ${p.sop_text ? `<div class="row mt"><span class="small muted">${p.sop_text.length.toLocaleString()} characters of SOP text</span><div class="spacer"></div>
        <button class="btn sm" id="sop_view">View / edit text</button><button class="btn sm danger" id="sop_clear">Clear</button></div>` : ""}
    </div>
    <div class="card card-pad"><h3>2. Audit scorecard</h3><div class="sub">Parameters, weightage, fatal flags. Upload your Excel, or let AI build it from the SOP.</div>
      <div class="drop mt" id="sc_drop">${icons.upload}<b>Upload scorecard (.xlsx)</b><div class="small muted">Replaces the current scorecard</div></div>
      <input type="file" id="sc_in" accept=".xlsx,.xlsm" hidden>
      <div class="row mt"><a class="btn sm" href="/api/scorecard-template">${icons.download} Template</a>
        <button class="btn sm" id="sc_gen" ${p.sop_text ? "" : "disabled"}>${icons.spark} Generate from SOP</button>
        <div class="spacer"></div>${p.scorecard?.length ? `<a class="btn sm primary" href="#/scorecards/${p.id}">Edit ${p.scorecard.length} parameters</a>` : ""}</div>
      ${p.scorecard?.length ? `<div class="mt small">${Object.entries(groupBy(p.scorecard, "section")).map(([s, xs]) => `<div class="row" style="padding:3px 0"><b style="flex:1">${esc(s)}</b><span class="muted">${xs.length} params · ${xs.reduce((a, x) => a + x.max_score, 0)} marks${xs.some((x) => x.fatal) ? " · fatal" : ""}</span></div>`).join("")}
        <div class="row" style="padding-top:6px;border-top:1px solid var(--line2);margin-top:4px"><b style="flex:1">Total</b><b>${p.scorecard.reduce((a, x) => a + x.max_score, 0)} marks</b></div></div>` : ""}
    </div>
  </div>
  <div class="card card-pad mt"><h3>3. Ready to audit?</h3>
    <div class="row mt">${p.scorecard?.length ? `<span class="chip ok">Scorecard ready</span>` : `<span class="chip warn">Scorecard missing</span>`}
      ${p.sop_text ? `<span class="chip ok">SOP loaded</span>` : `<span class="chip warn">SOP optional but recommended</span>`}<div class="spacer"></div>
      <a class="btn primary" href="#/calls" onclick="state.filters.upload_proc='${p.id}'">${icons.upload} Upload calls for this process</a></div></div>`;
  const wire = (dropId, inId, fn) => {
    const d = $(dropId), i = $(inId);
    d.onclick = () => i.click(); i.onchange = () => fn([...i.files]);
    ["dragover", "dragenter"].forEach((ev) => d.addEventListener(ev, (e) => { e.preventDefault(); d.classList.add("over"); }));
    ["dragleave", "drop"].forEach((ev) => d.addEventListener(ev, (e) => { e.preventDefault(); d.classList.remove("over"); }));
    d.addEventListener("drop", (e) => fn([...e.dataTransfer.files]));
  };
  wire("#sop_drop", "#sop_in", async (files) => {
    const fd = new FormData(); files.forEach((f) => fd.append("files", f));
    try { await api(`/api/processes/${id}/sop`, { method: "POST", body: fd }); toast("SOP uploaded"); processDetail(id); } catch (e) { toast(e.message, true); }
  });
  wire("#sc_drop", "#sc_in", async (files) => {
    const fd = new FormData(); fd.append("file", files[0]);
    try { const r = await api(`/api/processes/${id}/scorecard`, { method: "POST", body: fd }); toast(`${r.scorecard.length} parameters loaded`); processDetail(id); } catch (e) { toast(e.message, true); }
  });
  $("#sc_gen").onclick = async (e) => {
    if (p.scorecard?.length && !confirm("Replace the current scorecard with an AI-generated one?")) return;
    e.target.disabled = true; e.target.textContent = "Generating…";
    try { await api(`/api/processes/${id}/generate-scorecard`, { method: "POST" }); toast("Scorecard generated — review it before auditing"); location.hash = `#/scorecards/${id}`; }
    catch (err) { toast(err.message, true); processDetail(id); }
  };
  $("#sop_view") && ($("#sop_view").onclick = () => {
    modal(`<h3>SOP text</h3><textarea class="input" id="sop_txt" style="min-height:55vh;font-size:12.5px">${esc(p.sop_text)}</textarea>
      <div class="row mt"><div class="spacer"></div><button class="btn" onclick="closeModal()">Close</button><button class="btn primary" id="sop_save">Save</button></div>`);
    $("#modalCard").style.width = "min(900px,100%)";
    $("#sop_save").onclick = async () => { await api(`/api/processes/${id}`, { method: "PUT", json: { sop_text: $("#sop_txt").value } }); closeModal(); $("#modalCard").style.width = ""; toast("Saved"); processDetail(id); };
  });
  $("#sop_clear") && ($("#sop_clear").onclick = async () => { if (confirm("Remove all SOP text for this process?")) { await api(`/api/processes/${id}`, { method: "PUT", json: { sop_text: "" } }); processDetail(id); } });
  $("#pd_del").onclick = async () => { if (confirm(`Delete process "${p.name}"? Its calls stay but can't be re-audited.`)) { await api(`/api/processes/${id}`, { method: "DELETE" }); location.hash = "#/sop"; } };
  $("#pd_edit").onclick = () => {
    modal(`<h3>Edit process</h3><label class="f">Name</label><input class="input" id="e_name" value="${esc(p.name)}">
      <div class="grid g2 mt"><div><label class="f">LOB</label><input class="input" id="e_lob" value="${esc(p.lob)}"></div><div><label class="f">Key terms</label><input class="input" id="e_kt" value="${esc(p.keyterms)}"></div></div>
      <label class="f mt">Description</label><textarea class="input" id="e_desc">${esc(p.description)}</textarea>
      <div class="row mt"><div class="spacer"></div><button class="btn" onclick="closeModal()">Cancel</button><button class="btn primary" id="e_save">Save</button></div>`);
    $("#e_save").onclick = async () => { await api(`/api/processes/${id}`, { method: "PUT", json: { name: $("#e_name").value, lob: $("#e_lob").value, keyterms: $("#e_kt").value, description: $("#e_desc").value } }); closeModal(); processDetail(id); };
  };
}
const groupBy = (xs, k) => xs.reduce((a, x) => ((a[x[k]] = a[x[k]] || []).push(x), a), {});

/* ================= SCORECARDS ================= */
async function pageScorecards(id) {
  await refreshMeta();
  if (!state.processes.length) { main.innerHTML = `<div class="page-head"><div><h1>QA Scorecards</h1></div></div><div class="card">${emptyBox("Create a process first", `<a class="btn primary" href="#/sop">Go to SOP Knowledge Base</a>`)}</div>`; return; }
  const pid = +(id || state.processes[0].id);
  const p = await api(`/api/processes/${pid}`);
  let rows = JSON.parse(JSON.stringify(p.scorecard || []));
  const draw = () => {
    const total = rows.reduce((a, r) => a + (+r.max_score || 0), 0);
    $("#sc_body").innerHTML = rows.map((r, i) => `<tr data-i="${i}">
      <td><input class="input" data-k="section" value="${esc(r.section)}"></td>
      <td><input class="input" data-k="parameter" value="${esc(r.parameter)}"></td>
      <td><textarea class="input" data-k="description" rows="2" style="min-height:44px">${esc(r.description)}</textarea></td>
      <td style="width:80px"><input class="input" type="number" min="0" step="0.5" data-k="max_score" value="${r.max_score}"></td>
      <td style="text-align:center"><input type="checkbox" data-k="fatal" ${r.fatal ? "checked" : ""}></td>
      <td style="text-align:center"><input type="checkbox" data-k="na_allowed" ${r.na_allowed ? "checked" : ""}></td>
      <td style="white-space:nowrap"><button class="btn sm ghost" data-mv="-1" title="Move up">↑</button><button class="btn sm ghost" data-mv="1" title="Move down">↓</button><button class="btn sm ghost danger" data-rm title="Remove">${icons.trash}</button></td></tr>`).join("");
    $("#sc_total").textContent = `${rows.length} parameters · ${total} total marks`;
  };
  main.innerHTML = `<div class="page-head"><div><h1>QA Scorecards</h1><p>Edit parameters, weightage and fatal flags. Changes apply to new audits.</p></div>
    <div class="filters"><select class="input" id="sc_proc">${procOptions(pid, false)}</select></div></div>
  <div class="card"><div class="card-pad row"><b id="sc_total"></b><div class="spacer"></div>
    <a class="btn sm" href="/api/processes/${pid}/scorecard.xlsx">${icons.download} Download .xlsx</a>
    <a class="btn sm" href="#/sop/${pid}">${icons.upload} Upload / generate</a>
    <button class="btn sm" id="sc_add">${icons.plus} Add parameter</button><button class="btn sm primary" id="sc_save">Save scorecard</button></div>
    <div class="tbl-wrap"><table class="tbl sc-table"><tr><th style="width:150px">Section</th><th style="width:240px">Parameter</th><th>What the AI should check</th><th>Marks</th><th>Fatal</th><th>NA ok</th><th></th></tr><tbody id="sc_body"></tbody></table></div>
    ${!rows.length ? `<div class="card-pad">${emptyBox("No parameters yet. Upload your Excel scorecard, generate from SOP, or add rows.")}</div>` : ""}</div>`;
  draw();
  $("#sc_proc").onchange = (e) => (location.hash = `#/scorecards/${e.target.value}`);
  $("#sc_body").addEventListener("input", (e) => {
    const tr = e.target.closest("tr"), k = e.target.dataset.k; if (!k) return;
    rows[+tr.dataset.i][k] = e.target.type === "checkbox" ? e.target.checked : k === "max_score" ? +e.target.value : e.target.value;
    if (k === "max_score") $("#sc_total").textContent = `${rows.length} parameters · ${rows.reduce((a, r) => a + (+r.max_score || 0), 0)} total marks`;
  });
  $("#sc_body").addEventListener("click", (e) => {
    const tr = e.target.closest("tr"); if (!tr) return; const i = +tr.dataset.i;
    if (e.target.closest("[data-rm]")) { rows.splice(i, 1); draw(); }
    const mv = e.target.closest("[data-mv]"); if (mv) { const j = i + +mv.dataset.mv; if (j >= 0 && j < rows.length) { [rows[i], rows[j]] = [rows[j], rows[i]]; draw(); } }
  });
  $("#sc_add").onclick = () => { rows.push({ id: "", section: rows.at(-1)?.section || "General", parameter: "", description: "", max_score: 5, fatal: false, na_allowed: false }); draw(); $("#sc_body tr:last-child [data-k=parameter]").focus(); };
  $("#sc_save").onclick = async () => {
    const seen = new Set(); rows.forEach((r) => { if (!r.id || seen.has(r.id)) r.id = "p" + Math.random().toString(36).slice(2, 8); seen.add(r.id); });
    try { const r = await api(`/api/processes/${pid}/scorecard`, { method: "PUT", json: rows }); rows = r.scorecard; draw(); toast("Scorecard saved (version " + r.version + ")"); } catch (e) { toast(e.message, true); }
  };
}

/* ================= RCA ================= */
async function pageRca() {
  const f = state.filters;
  const d = await api("/api/rca?" + qs({ process_id: f.process_id, date_from: f.date_from, date_to: f.date_to }));
  const toBars = (xs) => xs.map(([l, v]) => ({ label: l, value: d.total ? (v / d.total) * 100 : 0 }));
  main.innerHTML = `<div class="page-head"><div><h1>Root Cause Analysis</h1><p>Why customers call and what caused it — ${d.total} audited calls</p></div>${filterBar()}</div>
  ${!d.total ? `<div class="card">${emptyBox("No audited calls yet")}</div>` : `
  <div class="grid g2">
    <div class="card card-pad"><h3>Root cause category</h3><div class="sub">Advisor vs process vs seller/logistics…</div><div class="mt">${bars(toBars(d.root_causes))}</div></div>
    <div class="card card-pad"><h3>Call drivers</h3><div class="mt">${bars(toBars(d.drivers))}</div></div>
    <div class="card card-pad"><h3>Driver › sub-driver</h3><div class="mt">${bars(toBars(d.sub_drivers))}</div></div>
    <div class="card card-pad"><h3>Resolution & repeat-call risk</h3><div class="mt">${bars(toBars(d.resolution))}</div><div class="mt">${bars(toBars(d.repeat_risk).map((x) => ({ ...x, color: x.label === "high" ? "red" : x.label === "medium" ? "amber" : "green" })))}</div></div>
    <div class="card card-pad"><h3>Customer sentiment (start → end)</h3><div class="mt">${bars(toBars(d.sentiment))}</div></div>
    <div class="card card-pad"><h3>Compliance flags</h3><div class="mt">${d.flags.length ? d.flags.slice().reverse().map((x) => `<div class="small" style="padding:5px 0;border-bottom:1px dashed var(--line2)"><a href="#/audit/${x.id}"><b>${esc(x.call)}</b></a> · ${esc(x.advisor)} — ${esc(x.flag)}</div>`).join("") : `<div class="muted small">No flags</div>`}</div></div>
  </div>
  <div class="card card-pad mt"><h3>Root cause details</h3><div class="grid g3 mt">${Object.entries(d.root_details).map(([k, xs]) => `<div><b>${esc(k)}</b>${xs.map((x) => `<div class="small" style="padding:4px 0"><a href="#/audit/${x.id}">${esc(x.call)}</a> — ${esc(x.detail)}</div>`).join("")}</div>`).join("")}</div></div>`}`;
  bindFilters(pageRca);
}

/* ================= COACHING ================= */
async function pageCoaching() {
  const f = state.filters;
  const rows = await api("/api/coaching?" + qs({ process_id: f.process_id, date_from: f.date_from, date_to: f.date_to }));
  main.innerHTML = `<div class="page-head"><div><h1>Coaching</h1><p>Focus areas and coaching points per advisor, built from their audits</p></div>${filterBar()}</div>
  ${rows.length ? `<div class="grid g2">${rows.map((r) => `<div class="card card-pad">
    <div class="row"><h3 style="flex:1">${esc(r.advisor)}</h3><span class="muted small">${r.count} calls</span><span class="score ${scoreCls(r.avg)}" style="font-size:18px">${num(r.avg)}</span></div>
    <div class="ins"><h5>Focus parameters (times missed)</h5>${bars(r.focus.map(([l, v]) => ({ label: l, value: v, color: "amber" })), { max: 0, suffix: "" })}
    <div class="gap"><h5>Recent gaps</h5><ul>${[...new Set(r.gaps)].slice(0, 5).map((g) => `<li>${esc(g)}</li>`).join("") || "<li>—</li>"}</ul></div>
    <h5>Coaching points</h5><ul>${r.tips.slice(0, 5).map((g) => `<li>${esc(g)}</li>`).join("") || "<li>—</li>"}</ul>
    <h5>Calls for coaching session</h5><div class="row">${r.calls.slice(0, 8).map((c) => `<a class="chip ${c.fatal ? "bad" : c.score >= passMark() ? "ok" : "warn"}" href="#/audit/${c.id}">${esc(c.call)} · ${num(c.score)}</a>`).join("")}</div></div>
    <div class="row mt"><button class="btn sm" data-copy="${esc(r.advisor)}">Copy coaching note</button></div></div>`).join("")}</div>` : `<div class="card">${emptyBox("No audited calls yet")}</div>`}`;
  bindFilters(pageCoaching);
  $$("[data-copy]").forEach((b) => (b.onclick = () => {
    const r = rows.find((x) => x.advisor === b.dataset.copy);
    const txt = `Coaching note – ${r.advisor}\nCalls audited: ${r.count} | Avg score: ${num(r.avg)}\n\nFocus areas:\n${r.focus.map(([l, v]) => `- ${l} (missed ${v}x)`).join("\n")}\n\nCoaching points:\n${r.tips.slice(0, 5).map((t) => "- " + t).join("\n")}\n\nReference calls: ${r.calls.slice(0, 5).map((c) => c.call).join(", ")}`;
    navigator.clipboard.writeText(txt).then(() => toast("Coaching note copied"));
  }));
}

/* ================= REPORTS ================= */
async function pageReports() {
  const f = state.filters;
  const rows = (await api("/api/calls?" + qs({ process_id: f.process_id, status: f.rstatus, date_from: f.date_from, date_to: f.date_to }))).filter((r) => ["Pending", "Reviewed", "Disputed"].includes(r.status));
  const href = "/api/export.xlsx?" + qs({ process_id: f.process_id, status: f.rstatus, date_from: f.date_from, date_to: f.date_to });
  const avg = (k) => (rows.length ? rows.reduce((a, r) => a + (r[k] || 0), 0) / rows.length : null);
  main.innerHTML = `<div class="page-head"><div><h1>Reports</h1><p>Export audits to Excel (summary + parameter-level sheets) or print single-call reports</p></div>
    ${filterBar(`<select class="input" data-f="rstatus"><option value="">Pending + Reviewed</option>${["Pending", "Reviewed", "Disputed"].map((s) => `<option ${f.rstatus === s ? "selected" : ""}>${s}</option>`).join("")}</select>`)}</div>
  <div class="grid g4">${kpi("Calls in report", rows.length)}${kpi("Avg final score", num(avg("final_score")), "", "score")}${kpi("Avg SOP compliance", num(avg("sop_compliance")) + "%")}${kpi("Fatal", rows.filter((r) => r.fatal).length)}</div>
  <div class="card card-pad mt row"><div><h3>Audit export (.xlsx)</h3><div class="sub">Sheet 1: one row per call with scores, drivers, RCA, gaps. Sheet 2: every parameter result, AI vs QA.</div></div><div class="spacer"></div>
    <a class="btn primary" href="${href}">${icons.download} Download Excel</a></div>
  <div class="card mt tbl-wrap"><table class="tbl"><tr><th>Call ID</th><th>Advisor</th><th>Process</th><th>Date</th><th>Final</th><th>Status</th><th>Report</th></tr>
    ${rows.slice(0, 200).map((r) => `<tr><td><a href="#/audit/${r.id}"><b>${esc(r.call_id)}</b></a></td><td>${esc(r.advisor)}</td><td>${esc(processName(r.process_id))}</td><td class="small">${esc(r.call_datetime)}</td>
      <td class="score ${scoreCls(r.final_score)}">${num(r.final_score)}</td><td>${statusChip(r.status)}</td><td><a class="btn sm" target="_blank" href="/api/calls/${r.id}/report">${icons.download} PDF</a></td></tr>`).join("")}</table></div>`;
  bindFilters(pageReports);
}

/* ================= CALIBRATION ================= */
async function pageCalibration() {
  const d = await api("/api/calibration?" + qs({ process_id: state.filters.process_id }));
  main.innerHTML = `<div class="page-head"><div><h1>AI Calibration</h1><p>How often QA reviewers agree with the AI — use this to improve scorecard descriptions and SOP</p></div>
    <div class="filters"><select class="input" data-f="process_id">${procOptions(state.filters.process_id)}</select></div></div>
  ${!d.reviewed ? `<div class="card">${emptyBox("No reviewed calls yet. Open an audit, click Review, and submit — then AI vs QA agreement shows here.")}</div>` : `
  <div class="grid g3">${kpi("Reviewed calls", d.reviewed)}${kpi("Parameter agreement", num(d.agreement) + "%", "AI result = QA final result")}${kpi("Avg score gap", num(d.avg_delta), "|Final − AI| points")}</div>
  <div class="grid g2 mt">
    <div class="card card-pad"><h3>Agreement by parameter</h3><div class="sub">Low agreement = rewrite that parameter's description so the AI checks it better</div><div class="mt">
      ${bars(d.params.map((p) => ({ label: `${p.parameter} (${p.total})`, value: p.agreement, color: p.agreement < 70 ? "red" : p.agreement < 90 ? "amber" : "green" })))}</div></div>
    <div class="card tbl-wrap"><div class="card-pad"><h3>Biggest AI vs QA differences</h3></div><table class="tbl"><tr><th>Call</th><th>Advisor</th><th>AI</th><th>Final</th><th>Δ</th><th>Params changed</th><th>Reviewer</th></tr>
      ${d.calls.map((c) => `<tr class="click" data-id="${c.id}"><td><b>${esc(c.call)}</b></td><td>${esc(c.advisor)}</td><td>${num(c.ai)}</td><td>${num(c.final)}</td><td class="${c.delta ? "score" : ""}">${c.delta > 0 ? "+" : ""}${num(c.delta)}</td><td>${c.changed}</td><td>${esc(c.reviewer)}</td></tr>`).join("")}</table></div>
  </div>`}`;
  bindFilters(pageCalibration);
  $(".tbl")?.addEventListener("click", (e) => { const tr = e.target.closest("tr.click"); if (tr) location.hash = `#/audit/${tr.dataset.id}`; });
}

/* ================= SETTINGS ================= */
async function pageSettings() {
  await refreshMeta();
  const s = state.meta.settings, k = state.meta.keys;
  const opt = (id, val, opts) => `<select class="input" id="${id}">${opts.map(([v, l]) => `<option value="${v}" ${val === v ? "selected" : ""}>${l}</option>`).join("")}</select>`;
  main.innerHTML = `<div class="page-head"><div><h1>Settings</h1><p>API connections, transcription and scoring rules</p></div></div>
  <div class="grid g2">
    <div class="card card-pad"><h3>API keys</h3><div class="sub">Set these in Replit → Tools → Secrets (never in code)</div>
      <div class="mt row"><span class="chip ${k.sarvam ? "ok" : "bad"}">${k.sarvam ? "Connected" : "Missing"}</span><b>SARVAM_API_KEY</b><span class="small muted">— speech-to-text</span></div>
      <div class="mt row"><span class="chip ${k.gemini ? "ok" : "bad"}">${k.gemini ? "Connected" : "Missing"}</span><b>GEMINI_API_KEY</b><span class="small muted">— AI audit</span></div>
      <div class="mt row"><span class="chip ${state.meta.password_protected ? "ok" : "warn"}">${state.meta.password_protected ? "On" : "Off"}</span><b>APP_PASSWORD</b><span class="small muted">— optional login for your team</span></div>
      <div class="notice blue mt small">Sarvam key: dashboard.sarvam.ai → API keys. Gemini key: aistudio.google.com → Get API key. After adding secrets, restart the app.</div></div>
    <div class="card card-pad"><h3>General</h3>
      <label class="f mt">Company / app name</label><input class="input" id="s_company_name" value="${esc(s.company_name)}">
      <div class="grid g2 mt"><div><label class="f">Pass mark (%)</label><input class="input" type="number" id="s_pass_mark" value="${esc(s.pass_mark)}"></div>
      <div><label class="f">Fatal error</label>${opt("s_fatal_zeroes_score", s.fatal_zeroes_score, [["true", "Score becomes 0"], ["false", "Flag only, keep score"]])}</div></div></div>
    <div class="card card-pad"><h3>Transcription (Sarvam)</h3>
      <div class="grid g2 mt"><div><label class="f">Model</label>${opt("s_sarvam_model", s.sarvam_model, [["saaras:v4", "Saaras v4 (latest)"], ["saaras:v3", "Saaras v3"]])}</div>
      <div><label class="f">Language</label>${opt("s_sarvam_language", s.sarvam_language, [["hi-IN", "Hindi"], ["en-IN", "English (India)"], ["unknown", "Auto-detect"], ["kn-IN", "Kannada"], ["ta-IN", "Tamil"], ["te-IN", "Telugu"], ["bn-IN", "Bengali"], ["mr-IN", "Marathi"], ["gu-IN", "Gujarati"], ["ml-IN", "Malayalam"], ["pa-IN", "Punjabi"], ["od-IN", "Odia"]])}</div>
      <div style="grid-column:1/-1"><label class="f">Output</label>${opt("s_sarvam_mode", s.sarvam_mode, [["transcribe", "Original script (Devanagari for Hindi)"], ["codemix", "Code-mixed Hinglish (English words in English)"], ["translit", "Roman script (Hinglish)"], ["translate", "Translate to English"], ["verbatim", "Verbatim incl. fillers"]])}</div></div></div>
    <div class="card card-pad"><h3>AI auditor (Gemini)</h3>
      <label class="f mt">Model</label><input class="input" id="s_gemini_model" value="${esc(s.gemini_model)}" list="gm">
      <datalist id="gm"><option value="gemini-flash-latest"><option value="gemini-pro-latest"><option value="gemini-2.5-flash"><option value="gemini-2.5-pro"></datalist>
      <div class="small muted mt">“gemini-flash-latest” always uses Google's newest Flash model. Use a Pro model for stricter, slower audits.</div></div>
  </div>
  <div class="row mt"><button class="btn primary" id="s_save">Save settings</button><div class="spacer"></div>
    <button class="btn" id="s_demo">${icons.spark} Load demo data</button></div>`;
  $("#s_save").onclick = async () => {
    const v = {}; ["company_name", "pass_mark", "fatal_zeroes_score", "sarvam_model", "sarvam_language", "sarvam_mode", "gemini_model"].forEach((k) => (v[k] = $("#s_" + k).value));
    await api("/api/settings", { method: "POST", json: v }); await refreshMeta(); toast("Settings saved");
  };
  $("#s_demo").onclick = async () => { const r = await api("/api/demo", { method: "POST" }); toast(r.message); await refreshMeta(); };
}

/* ---------- login ---------- */
function renderLogin() {
  $(".sidebar").classList.add("hidden");
  main.innerHTML = `<div class="card card-pad login"><div class="brand"><div class="logo">QA</div><div><div class="brand-name">QA Auditor</div><div class="brand-sub">Sign in to continue</div></div></div>
    <label class="f">Password</label><input class="input" type="password" id="pw" autofocus><button class="btn primary mt" id="pw_go" style="width:100%;justify-content:center">Sign in</button></div>`;
  const go = async () => {
    const r = await fetch("/api/login", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ password: $("#pw").value }) });
    if (r.ok) { $(".sidebar").classList.remove("hidden"); await refreshMeta(); route(); } else toast("Wrong password", true);
  };
  $("#pw_go").onclick = go; $("#pw").onkeydown = (e) => e.key === "Enter" && go();
}

const PAGES = {
  dashboard: pageDashboard, calls: pageCalls, audits: pageAudits, audit: pageAudit, advisors: pageAdvisors, sop: pageSop,
  scorecards: pageScorecards, rca: pageRca, coaching: pageCoaching, reports: pageReports, calibration: pageCalibration, settings: pageSettings,
};
window.addEventListener("hashchange", route);
(async () => {
  const a = await (await fetch("/api/auth")).json();
  if (a.required && !a.ok) return renderLogin();
  await refreshMeta();
  route();
})();
