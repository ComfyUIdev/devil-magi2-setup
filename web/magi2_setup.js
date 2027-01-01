/**
 * Devil MAGI-2 Setup — the card on the graph.
 *
 * Buttons talk to this ComfyUI. Queueing a prompt does nothing.
 * Works in classic LiteGraph and in Nodes 2.0.
 */
import { app } from "../../scripts/app.js";
import { api } from "../../scripts/api.js";
import {
  comboRefreshDecision,
  isActiveStatus,
  loadRefreshedKeys,
  saveRefreshedKeys,
} from "./job_refresh.js";

const NODE_TYPE = "DevilMAGI2Setup";
const STYLE_ID = "devil-magi2-setup-style";
const HEADER = { "Content-Type": "application/json", "X-Devil-MAGI2-Setup": "1" };
const POLL_MS = 800;
const IDLE_POLL_MS = 5000;
const RESTART_WAIT_MS = 90000;
let cardSerial = 0;

function nextCardKey() {
  cardSerial += 1;
  return `dms-${Date.now().toString(36)}-${cardSerial}-${Math.random().toString(36).slice(2, 8)}`;
}

const CSS = `
.dms-root{box-sizing:border-box;display:flex;flex-direction:column;width:100%;height:100%;min-width:100%;min-height:100%;margin:0;padding:0;color:#f3ebe7;font:12px/1.45 system-ui,sans-serif;pointer-events:auto;}
.dms-root *{box-sizing:border-box;}
.dms-card{display:flex;flex-direction:column;flex:1 1 auto;width:100%;height:100%;overflow:hidden;border:1px solid #5a3330;border-radius:6px;background:#1c1412;pointer-events:auto;}
.dms-scroll{flex:1 1 auto;min-height:0;overflow:auto;padding:0 0 16px;}
.dms-head{padding:12px 14px 10px;border-left:4px solid #e25b45;}
.dms-kicker{margin:0 0 2px;color:#e25b45;font-size:10px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;}
.dms-title{margin:0;color:#fff7f4;font-size:20px;font-weight:700;line-height:1.2;}
.dms-lead{margin:6px 0 0;color:#d8c8c2;font-size:12px;}
.dms-sec{margin:8px 12px 0;padding:8px 10px;border:1px solid #5a3330;border-radius:6px;background:#241816;}
.dms-sec h3{margin:0 0 6px;color:#ffe7c2;font-size:12px;font-weight:700;}
.dms-hw{color:#d8c8c2;}
.dms-hw b{color:#fff7f4;font-weight:600;}
.dms-row{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-top:6px;}
.dms-row label{color:#d8c8c2;}
.dms-stack{display:flex;flex-direction:column;gap:6px;margin-top:6px;}
.dms-stack label{color:#d8c8c2;}
.dms-root select,.dms-root input[type=checkbox]{pointer-events:auto;}
.dms-root select{width:100%;min-width:0;height:28px;padding:0 8px;border:1px solid #6a403c;border-radius:4px;background:#2a1c1a;color:#fff7f4;font:12px system-ui,sans-serif;}
.dms-warn{margin:8px 12px 0;padding:8px 10px;border:1px solid rgba(226,91,69,.55);border-radius:6px;background:rgba(226,91,69,.12);color:#ffd4bf;}
.dms-ok{margin:8px 12px 0;padding:8px 10px;border:1px solid rgba(125,206,160,.4);border-radius:6px;background:rgba(125,206,160,.1);color:#c8f0d8;}
.dms-license{color:#d8c8c2;}
.dms-license a{color:#7dcea0;}
.dms-actions{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px;}
.dms-btn{height:30px;padding:0 12px;border:1px solid #6a403c;border-radius:4px;background:#2a1c1a;color:#fff7f4;font:600 12px system-ui,sans-serif;cursor:pointer;pointer-events:auto;}
.dms-btn:hover{border-color:#e25b45;}
.dms-btn.primary{border-color:#e25b45;background:#e25b45;color:#1c1412;}
.dms-btn:disabled{opacity:.5;cursor:default;}
.dms-btn.restart{border-color:#e25b45;background:#e25b45;color:#1c1412;}
.dms-bar{height:8px;margin-top:8px;border-radius:99px;background:#2a1c1a;overflow:hidden;}
.dms-bar > span{display:block;height:100%;width:0;background:#e25b45;}
.dms-meta{margin-top:6px;color:#d8c8c2;font-size:11px;}
.dms-meta b{color:#fff7f4;}
.dms-status{margin:8px 12px 0;color:#d8c8c2;min-height:16px;}
.dms-reason,.dms-error{margin-top:6px;font-size:12px;}
.dms-reason{color:#ffe7c2;}
.dms-error{color:#ffd4bf;}
.dms-confirm{margin-top:8px;padding:8px;border:1px solid #e25b45;border-radius:6px;background:#2a1c1a;color:#fff7f4;}
.dms-restart-needed{border-color:#e25b45;box-shadow:0 0 0 1px rgba(226,91,69,.35);}
.lg-node:has(.dms-root) [data-testid="node-widgets"]{flex:1 1 auto !important;width:100% !important;min-height:0 !important;align-self:stretch !important;grid-template-columns:minmax(0,1fr) !important;grid-template-rows:minmax(0,1fr) !important;}
.lg-node:has(.dms-root) [data-widget-name="setup_panel"],
.lg-node:has(.dms-root) [data-widget-name="setup_panel"] > *{width:100% !important;height:100% !important;min-width:0 !important;min-height:100% !important;align-self:stretch !important;pointer-events:auto !important;}
.lg-node .dms-root,.lg-node .dms-root *{pointer-events:auto !important;}
`;

function ensureCss() {
  if (document.getElementById(STYLE_ID)) return;
  const style = document.createElement("style");
  style.id = STYLE_ID;
  style.textContent = CSS;
  document.head.appendChild(style);
}

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text) node.textContent = text;
  return node;
}

function stopDrag(node) {
  for (const name of ["pointerdown", "mousedown", "dblclick", "wheel"]) {
    node.addEventListener(name, (event) => event.stopPropagation());
  }
}

function formatBytes(bps) {
  const n = Number(bps) || 0;
  if (n < 1024) return `${n.toFixed(0)} B/s`;
  if (n < 1024 ** 2) return `${(n / 1024).toFixed(1)} KB/s`;
  if (n < 1024 ** 3) return `${(n / 1024 ** 2).toFixed(1)} MB/s`;
  return `${(n / 1024 ** 3).toFixed(2)} GB/s`;
}

function formatEta(seconds) {
  if (seconds == null || !Number.isFinite(Number(seconds))) return "—";
  const s = Math.max(0, Math.round(Number(seconds)));
  if (s < 90) return `${s} s`;
  if (s < 3600) return `${Math.floor(s / 60)} min ${String(s % 60).padStart(2, "0")} s`;
  const h = Math.floor(s / 3600);
  const m = Math.round((s % 3600) / 60);
  return `${h} h ${m} min`;
}

async function fetchJson(path, options) {
  const response = await api.fetchApi(path, options);
  const body = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(body.error || "The setup request failed.");
  }
  return body;
}

function attach(node) {
  if (node.devilMagi2Setup) return node.devilMagi2Setup;
  ensureCss();

  const cardKey = nextCardKey();
  const root = el("div", "dms-root");
  const card = el("div", "dms-card");
  const scroll = el("div", "dms-scroll");
  card.append(scroll);
  root.append(card);
  stopDrag(root);

  const head = el("div", "dms-head");
  head.append(el("p", "dms-kicker", "Devil Nodes"));
  head.append(el("h2", "dms-title", "MAGI-2 Setup"));
  head.append(
    el(
      "p",
      "dms-lead",
      "This card checks your PC, installs MAGI-2 if needed, and downloads the models. You do not need a terminal.",
    ),
  );
  scroll.append(head);

  const hwBox = el("div", "dms-sec");
  hwBox.append(el("h3", "", "This PC"));
  const hwText = el("div", "dms-hw", "Reading the graphics card, RAM, and free disk…");
  hwBox.append(hwText);
  scroll.append(hwBox);

  const verBox = el("div", "dms-sec");
  verBox.append(el("h3", "", "Model version"));
  const recText = el("div", "dms-hw", "Choosing a version for this PC…");
  verBox.append(recText);
  const verRow = el("div", "dms-stack");
  const quantSel = document.createElement("select");
  quantSel.setAttribute("aria-label", "Model version");
  const formatSel = document.createElement("select");
  formatSel.setAttribute("aria-label", "File layout");
  formatSel.append(new Option("Folder of parts (easier to resume)", "sharded"));
  formatSel.append(new Option("One single file", "single"));
  verRow.append(el("label", "", "Version"));
  verRow.append(quantSel);
  verRow.append(el("label", "", "Files"));
  verRow.append(formatSel);
  verBox.append(verRow);
  const loraRow = el("div", "dms-row");
  const loraBox = document.createElement("input");
  loraBox.type = "checkbox";
  loraBox.id = `${cardKey}-lora`;
  const loraLabel = document.createElement("label");
  loraLabel.htmlFor = loraBox.id;
  loraLabel.textContent = "Also download the speed LoRA (faster videos, 6 to 8 steps)";
  loraRow.append(loraBox);
  loraRow.append(loraLabel);
  verBox.append(loraRow);
  scroll.append(verBox);

  const warnBox = el("div", "dms-warn");
  warnBox.style.display = "none";
  scroll.append(warnBox);

  const packBox = el("div", "dms-sec");
  packBox.append(el("h3", "", "MAGI-2 nodes"));
  const packText = el("div", "dms-hw", "Looking for MAGI-2-ComfyUI…");
  packBox.append(packText);
  const packActions = el("div", "dms-actions");
  const installBtn = el("button", "dms-btn primary", "Install MAGI-2-ComfyUI");
  installBtn.type = "button";
  packActions.append(installBtn);
  packBox.append(packActions);
  const installError = el("div", "dms-error");
  packBox.append(installError);
  scroll.append(packBox);

  const restartBox = el("div", "dms-sec");
  restartBox.append(el("h3", "", "Restart ComfyUI"));
  const restartText = el(
    "div",
    "dms-hw",
    "Restart loads newly installed nodes. The same launch settings are kept.",
  );
  restartBox.append(restartText);
  const restartActions = el("div", "dms-actions");
  const restartBtn = el("button", "dms-btn restart", "Restart ComfyUI");
  restartBtn.type = "button";
  restartActions.append(restartBtn);
  restartBox.append(restartActions);
  const restartConfirm = el("div", "dms-confirm");
  restartConfirm.style.display = "none";
  restartConfirm.append(
    el("div", "", "Restart ComfyUI now? This page will reload when the server is back."),
  );
  const restartConfirmActions = el("div", "dms-actions");
  const restartYes = el("button", "dms-btn restart", "Yes, restart");
  restartYes.type = "button";
  const restartNo = el("button", "dms-btn", "Keep running");
  restartNo.type = "button";
  restartConfirmActions.append(restartYes, restartNo);
  restartConfirm.append(restartConfirmActions);
  restartBox.append(restartConfirm);
  const restartNote = el("div", "dms-reason");
  const restartError = el("div", "dms-error");
  restartBox.append(restartNote, restartError);
  scroll.append(restartBox);

  const licBox = el("div", "dms-sec");
  licBox.append(el("h3", "", "License"));
  const licText = el("div", "dms-license");
  licBox.append(licText);
  const licRow = el("div", "dms-row");
  const licCheck = document.createElement("input");
  licCheck.type = "checkbox";
  licCheck.id = `${cardKey}-lic`;
  const licLabel = document.createElement("label");
  licLabel.htmlFor = licCheck.id;
  licLabel.textContent = "I accept the MAGI-2 license (non-commercial use only)";
  licRow.append(licCheck);
  licRow.append(licLabel);
  licBox.append(licRow);
  scroll.append(licBox);

  const dlBox = el("div", "dms-sec");
  dlBox.append(el("h3", "", "Download"));
  const fileText = el("div", "dms-hw", "Checking which files are already here…");
  dlBox.append(fileText);
  const dlActions = el("div", "dms-actions");
  const downloadBtn = el("button", "dms-btn primary", "Download models");
  downloadBtn.type = "button";
  const cancelBtn = el("button", "dms-btn", "Cancel");
  cancelBtn.type = "button";
  const resumeBtn = el("button", "dms-btn", "Resume");
  resumeBtn.type = "button";
  dlActions.append(downloadBtn, cancelBtn, resumeBtn);
  dlBox.append(dlActions);
  const downloadReason = el("div", "dms-reason");
  const downloadError = el("div", "dms-error");
  dlBox.append(downloadReason, downloadError);
  const bar = el("div", "dms-bar");
  const barFill = document.createElement("span");
  bar.append(barFill);
  dlBox.append(bar);
  const meta = el("div", "dms-meta");
  dlBox.append(meta);
  scroll.append(dlBox);

  const nextBox = el("div", "dms-ok");
  nextBox.style.display = "none";
  scroll.append(nextBox);

  const status = el("div", "dms-status");
  scroll.append(status);

  const state = {
    node,
    root,
    timer: null,
    pollMs: 0,
    last: null,
    filling: false,
    restarting: false,
    previousJobStatus: "",
    sawActiveJob: false,
    refreshedJobs: loadRefreshedKeys(window.sessionStorage),
  };
  node.devilMagi2Setup = state;

  function downloadBlockReason() {
    const job = state.last?.job;
    const running = job && (job.status === "running" || job.status === "cancelling");
    if (running) return "Download is off while a setup job is running.";
    const missing = [];
    if (!state.last?.pack?.installed) missing.push("install MAGI-2-ComfyUI first");
    if (!licCheck.checked) missing.push("tick the license box");
    if (!missing.length) return "";
    if (missing.length === 1) return `Download is off: ${missing[0]}.`;
    return `Download is off: ${missing[0]}, and ${missing[1]}.`;
  }

  function setBusy(job) {
    const running = job && (job.status === "running" || job.status === "cancelling");
    const queueBusy = !!state.last?.queue_busy;
    installBtn.disabled = running || !!state.last?.pack?.installed || state.restarting;
    downloadBtn.disabled = running || !licCheck.checked || !state.last?.pack?.installed || state.restarting;
    cancelBtn.disabled = !running || state.restarting;
    const canResume = job && ["interrupted", "cancelled", "error"].includes(job.status) && job.kind === "download";
    resumeBtn.disabled = running || !canResume || !licCheck.checked || state.restarting;
    quantSel.disabled = running || state.restarting;
    formatSel.disabled = running || state.restarting;
    loraBox.disabled = running || state.restarting;
    restartBtn.disabled = running || queueBusy || state.restarting;
    restartYes.disabled = running || queueBusy || state.restarting;
    downloadReason.textContent = downloadBlockReason();
  }

  function renderJob(job) {
    const pct = Math.max(0, Math.min(100, Number(job?.percent) || 0));
    barFill.style.width = `${pct}%`;
    const file = job?.current_file || "—";
    meta.innerHTML = "";
    const line = (label, value) => {
      const span = document.createElement("span");
      span.append(`${label}: `);
      const b = document.createElement("b");
      b.textContent = value;
      span.append(b, "  ");
      meta.append(span);
    };
    line("Progress", `${pct.toFixed(0)}%`);
    line("File", file);
    line("Speed", formatBytes(job?.speed_bps));
    line("Time left", formatEta(job?.eta_seconds));
    if (job?.message) status.textContent = job.message;
    if (job?.error) {
      status.textContent = job.error;
      downloadError.textContent = job.error;
    }
    if (job?.status === "done") {
      nextBox.style.display = "block";
      if (job.next_step === "restart" || job.kind === "install") {
        nextBox.textContent =
          "Restart ComfyUI, then come back here. After the models finish, open a MAGI-2 workflow such as t2v_clean.json, pick the model, and press Run.";
      } else {
        nextBox.textContent =
          "Models are ready. If a MAGI-2 list still looks empty, refresh the browser. Then open a MAGI-2 workflow, pick the model named on this card, and press Run.";
        maybeRefreshCombos(job);
      }
    } else if (job?.status !== "running") {
      nextBox.style.display = "none";
    }
    setBusy(job);
    if (isActiveStatus(job?.status)) state.sawActiveJob = true;
    state.previousJobStatus = job?.status || "";
  }

  function maybeRefreshCombos(job) {
    const decision = comboRefreshDecision(
      job,
      state.previousJobStatus,
      state.refreshedJobs,
      state.sawActiveJob,
    );
    if (decision.remember && decision.key) {
      state.refreshedJobs.add(decision.key);
      saveRefreshedKeys(window.sessionStorage, state.refreshedJobs);
    }
    state.sawActiveJob = false;
    if (!decision.refresh) return;
    try {
      app.refreshComboInNodes?.();
    } catch (_) {
      /* older frontends skip this */
    }
  }

  function schedulePoll() {
    const ms = isActiveStatus(state.last?.job?.status) ? POLL_MS : IDLE_POLL_MS;
    if (state.timer && state.pollMs === ms) return;
    if (state.timer) clearInterval(state.timer);
    state.pollMs = ms;
    state.timer = setInterval(refresh, ms);
  }

  function fillVersions(rec) {
    if (quantSel.options.length === 0) {
      quantSel.append(new Option("Recommended for this PC", "auto"));
      for (const version of rec.versions || []) {
        const size = version.size_gb || version.size_gib;
        const tag = version.entropack ? "EntroPack, optional" : `~${Math.round(version.size_gib)} GiB`;
        quantSel.append(new Option(`${version.label} (${tag}, ${size} GB)`, version.quant));
      }
      quantSel.value = "auto";
    }
    const chosen = rec.choice || {};
    const running = state.last?.job && ["running", "cancelling"].includes(state.last.job.status);
    formatSel.disabled = running || chosen.allows_single === false;
    if (chosen.allows_single === false) formatSel.value = "sharded";
  }

  function renderStatus(data) {
    state.last = data;
    const hw = data.hardware || {};
    const rec = data.recommendation || {};
    hwText.innerHTML = "";
    const bits = [
      ["Card", `${hw.gpu_name || "Unknown"} (${hw.vram_gb ?? 0} GB)`],
      ["RAM", `${hw.ram_total_gb ?? 0} GB`],
      ["Free disk", `${hw.disk_free_gb ?? 0} GB`],
    ];
    bits.forEach(([k, v], i) => {
      if (i) hwText.append(" · ");
      hwText.append(`${k}: `);
      const b = document.createElement("b");
      b.textContent = v;
      hwText.append(b);
    });
    if (hw.ram_limited_by_container) {
      hwText.append(document.createElement("br"));
      hwText.append("RAM is the container limit on this host.");
    }

    fillVersions(rec);
    const recLabel = rec.recommended?.label || "QTIP 2-bit";
    const chosen = rec.choice || {};
    recText.textContent =
      quantSel.value === "auto"
        ? `Recommended: ${recLabel}. ${rec.recommended?.plain || ""} About ${Math.round(rec.needed_gib || 0)} GB with the helper files.`
        : `You chose ${chosen.label}. ${chosen.plain || ""} About ${Math.round(rec.needed_gib || 0)} GiB with the helper files.`;
    if (chosen.entropack) {
      recText.textContent += " Windows is less tested for EntroPack.";
    }

    const warnings = rec.warnings || [];
    if (warnings.length) {
      warnBox.style.display = "block";
      warnBox.textContent = warnings.join(" ");
    } else {
      warnBox.style.display = "none";
      warnBox.textContent = "";
    }

    const restartNeeded = !!(data.restart?.needed || (data.pack?.installed && !data.nodes_loaded));
    if (data.pack?.installed) {
      packText.textContent = data.nodes_loaded
        ? "MAGI-2-ComfyUI is installed and loaded."
        : "MAGI-2-ComfyUI is on disk. Restart ComfyUI so its nodes appear.";
      installBtn.style.display = "none";
    } else {
      packText.textContent =
        "MAGI-2-ComfyUI is not installed. Press the button, confirm, then restart ComfyUI.";
      installBtn.style.display = "";
    }
    restartBox.classList.toggle(
      "dms-restart-needed",
      restartNeeded || (data.job?.kind === "install" && data.job?.status === "done"),
    );
    if (restartNeeded) {
      restartText.textContent =
        "MAGI-2-ComfyUI is installed but not loaded yet. Restart ComfyUI so the new nodes appear.";
    } else {
      restartText.textContent =
        "Restart loads newly installed nodes. The same launch settings are kept.";
    }
    if (data.queue_busy) {
      restartNote.textContent = "Restart is off while a workflow is running or queued.";
    } else if (data.job && (data.job.status === "running" || data.job.status === "cancelling")) {
      restartNote.textContent = "Restart is off while a setup job is running.";
    } else {
      restartNote.textContent = "";
    }

    const license = data.license || {};
    licText.innerHTML = "";
    licText.append((license.notice || "MAGI-2 is non-commercial.") + " ");
    const link = document.createElement("a");
    link.href = license.url || "https://github.com/alisson-anjos/MAGI-2-ComfyUI/blob/main/LICENSE";
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    link.textContent = "Read the license";
    licText.append(link);

    const files = data.files || {};
    if (files.complete) {
      fileText.textContent = "All files for this version are already in the models folders.";
    } else if (files.missing?.length) {
      fileText.textContent = `Still needed: ${files.missing.join(", ")}. Files already there are skipped.`;
    } else {
      fileText.textContent = "Ready to download into ComfyUI's models folders.";
    }

    renderJob(data.job || {});
  }

  async function refresh() {
    if (state.filling) return;
    state.filling = true;
    try {
      const params = new URLSearchParams({
        quant: quantSel.value || "auto",
        format: formatSel.value || "sharded",
        include_lora: loraBox.checked ? "1" : "0",
      });
      const data = await fetchJson(`/devil-magi2-setup/status?${params.toString()}`);
      renderStatus(data);
      schedulePoll();
    } catch (err) {
      if (!state.restarting) {
        status.textContent = err.message || "Could not read setup status.";
      }
    } finally {
      state.filling = false;
    }
  }

  async function post(path, body) {
    return fetchJson(path, {
      method: "POST",
      headers: HEADER,
      body: JSON.stringify(body || {}),
    });
  }

  installBtn.addEventListener("click", async () => {
    const ok = window.confirm(
      "Install MAGI-2-ComfyUI from GitHub into custom_nodes and install its Python packages? Nothing is downloaded until you confirm.",
    );
    if (!ok) return;
    try {
      installError.textContent = "";
      status.textContent = "Installing MAGI-2-ComfyUI…";
      await post("/devil-magi2-setup/install", { confirm: true });
      await refresh();
    } catch (err) {
      installError.textContent = err.message;
      status.textContent = err.message;
    }
  });

  downloadBtn.addEventListener("click", async () => {
    const reason = downloadBlockReason();
    if (reason) {
      downloadError.textContent = reason;
      status.textContent = reason;
      return;
    }
    try {
      downloadError.textContent = "";
      status.textContent = "Starting download…";
      await post("/devil-magi2-setup/download", {
        quant: quantSel.value || "auto",
        format: formatSel.value || "sharded",
        include_lora: !!loraBox.checked,
        license_accepted: true,
      });
      state.sawActiveJob = true;
      await refresh();
    } catch (err) {
      downloadError.textContent = err.message;
      status.textContent = err.message;
    }
  });

  cancelBtn.addEventListener("click", async () => {
    try {
      downloadError.textContent = "";
      await post("/devil-magi2-setup/cancel", {});
      await refresh();
    } catch (err) {
      downloadError.textContent = err.message;
      status.textContent = err.message;
    }
  });

  resumeBtn.addEventListener("click", async () => {
    if (!licCheck.checked) {
      downloadError.textContent = "Tick the license box before resuming.";
      status.textContent = downloadError.textContent;
      return;
    }
    try {
      downloadError.textContent = "";
      await post("/devil-magi2-setup/resume", { license_accepted: true });
      state.sawActiveJob = true;
      await refresh();
    } catch (err) {
      downloadError.textContent = err.message;
      status.textContent = err.message;
    }
  });

  async function waitForRestart() {
    const started = Date.now();
    let sawDown = false;
    while (Date.now() - started < RESTART_WAIT_MS) {
      try {
        const response = await api.fetchApi("/devil-magi2-setup/status");
        if (response.ok && (sawDown || Date.now() - started > 8000)) {
          restartNote.textContent = "ComfyUI is back. Reloading so the new nodes appear…";
          window.location.reload();
          return;
        }
      } catch (_) {
        sawDown = true;
        restartNote.textContent = "ComfyUI is restarting. Waiting for it to come back…";
      }
      await new Promise((resolve) => setTimeout(resolve, 700));
    }
    state.restarting = false;
    restartError.textContent =
      "ComfyUI did not come back in time. Start it again the same way you usually do, then refresh this page.";
    restartNote.textContent = "";
    setBusy(state.last?.job);
  }

  restartBtn.addEventListener("click", () => {
    restartError.textContent = "";
    if (restartBtn.disabled) {
      restartError.textContent = restartNote.textContent || "Restart is not available right now.";
      return;
    }
    restartConfirm.style.display = "block";
  });
  restartNo.addEventListener("click", () => {
    restartConfirm.style.display = "none";
  });
  restartYes.addEventListener("click", async () => {
    restartConfirm.style.display = "none";
    try {
      restartError.textContent = "";
      await post("/devil-magi2-setup/restart", {});
      state.restarting = true;
      if (state.timer) clearInterval(state.timer);
      state.timer = null;
      restartNote.textContent = "ComfyUI is restarting. Waiting for it to come back…";
      setBusy(state.last?.job);
      await waitForRestart();
    } catch (err) {
      restartError.textContent = err.message;
      status.textContent = err.message;
    }
  });

  licCheck.addEventListener("change", () => setBusy(state.last?.job));
  quantSel.addEventListener("change", refresh);
  formatSel.addEventListener("change", refresh);
  loraBox.addEventListener("change", refresh);

  if (typeof node.addDOMWidget === "function") {
    const widget = node.addDOMWidget("setup_panel", "devil_magi2_setup", root, {
      serialize: false,
      hideOnZoom: false,
      getMinHeight() {
        return 920;
      },
      getHeight() {
        return 1080;
      },
    });
    widget.serialize = false;
    widget.computeLayoutSize = () => ({ minHeight: 920, minWidth: 440 });
    widget.computeSize = (width) => [Math.max(width || 0, 440), 1080];
  }

  const width = Math.max(node.size?.[0] || 0, 500);
  const height = Math.max(node.size?.[1] || 0, 1180);
  node.setSize?.([width, height]);

  refresh();
  schedulePoll();
  const previousRemoved = node.onRemoved;
  node.onRemoved = function (...args) {
    if (state.timer) clearInterval(state.timer);
    node.devilMagi2Setup = null;
    return previousRemoved?.apply(this, args);
  };
  return state;
}

function isSetup(node) {
  return !!node && (node.comfyClass === NODE_TYPE || node.type === NODE_TYPE);
}

app.registerExtension({
  name: "devil-magi2-setup.card",
  nodeCreated(node) {
    if (isSetup(node)) attach(node);
  },
  loadedGraphNode(node) {
    if (isSetup(node)) attach(node);
  },
  beforeRegisterNodeDef(nodeType, nodeData) {
    if (nodeData?.name !== NODE_TYPE) return;
    const created = nodeType.prototype.onNodeCreated;
    nodeType.prototype.onNodeCreated = function (...args) {
      const result = created?.apply(this, args);
      attach(this);
      return result;
    };
  },
});
