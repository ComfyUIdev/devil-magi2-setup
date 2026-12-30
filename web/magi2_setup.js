/**
 * Devil MAGI-2 Setup — the card on the graph.
 *
 * Buttons talk to this ComfyUI. Queueing a prompt does nothing.
 * Works in classic LiteGraph and in Nodes 2.0.
 */
import { app } from "../../scripts/app.js";
import { api } from "../../scripts/api.js";

const NODE_TYPE = "DevilMAGI2Setup";
const STYLE_ID = "devil-magi2-setup-style";
const HEADER = { "Content-Type": "application/json", "X-Devil-MAGI2-Setup": "1" };
const POLL_MS = 800;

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
.dms-bar{height:8px;margin-top:8px;border-radius:99px;background:#2a1c1a;overflow:hidden;}
.dms-bar > span{display:block;height:100%;width:0;background:#e25b45;}
.dms-meta{margin-top:6px;color:#d8c8c2;font-size:11px;}
.dms-meta b{color:#fff7f4;}
.dms-status{margin:8px 12px 0;color:#d8c8c2;min-height:16px;}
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
  loraBox.id = `dms-lora-${node.id}`;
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
  scroll.append(packBox);

  const licBox = el("div", "dms-sec");
  licBox.append(el("h3", "", "License"));
  const licText = el("div", "dms-license");
  licBox.append(licText);
  const licRow = el("div", "dms-row");
  const licCheck = document.createElement("input");
  licCheck.type = "checkbox";
  licCheck.id = `dms-lic-${node.id}`;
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
    last: null,
    filling: false,
  };
  node.devilMagi2Setup = state;

  function setBusy(job) {
    const running = job && (job.status === "running" || job.status === "cancelling");
    installBtn.disabled = running || !!state.last?.pack?.installed;
    downloadBtn.disabled = running || !licCheck.checked || !state.last?.pack?.installed;
    cancelBtn.disabled = !running;
    const canResume = job && ["interrupted", "cancelled", "error"].includes(job.status) && job.kind === "download";
    resumeBtn.disabled = running || !canResume || !licCheck.checked;
    quantSel.disabled = running;
    formatSel.disabled = running;
    loraBox.disabled = running;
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
    if (job?.error) status.textContent = job.error;
    if (job?.status === "done") {
      nextBox.style.display = "block";
      if (job.next_step === "restart" || job.kind === "install") {
        nextBox.textContent =
          "Restart ComfyUI, then come back here. After the models finish, open a MAGI-2 workflow such as t2v_clean.json, pick the model, and press Run.";
      } else {
        nextBox.textContent =
          "Models are ready. If a MAGI-2 list still looks empty, refresh the browser. Then open a MAGI-2 workflow, pick the model named on this card, and press Run.";
        try {
          app.refreshComboInNodes?.();
        } catch (_) {
          /* older frontends skip this */
        }
      }
    } else if (job?.status !== "running") {
      nextBox.style.display = "none";
    }
    setBusy(job);
  }

  function fillVersions(rec) {
    if (quantSel.options.length === 0) {
      quantSel.append(new Option("Recommended for this PC", "auto"));
      for (const version of rec.versions || []) {
        quantSel.append(new Option(`${version.label} (~${Math.round(version.size_gib)} GB)`, version.quant));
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
        : `You chose ${chosen.label}. ${chosen.plain || ""} About ${Math.round(rec.needed_gib || 0)} GB with the helper files.`;

    const warnings = rec.warnings || [];
    if (warnings.length) {
      warnBox.style.display = "block";
      warnBox.textContent = warnings.join(" ");
    } else {
      warnBox.style.display = "none";
      warnBox.textContent = "";
    }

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
    } catch (err) {
      status.textContent = err.message || "Could not read setup status.";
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
      status.textContent = "Installing MAGI-2-ComfyUI…";
      await post("/devil-magi2-setup/install", { confirm: true });
      await refresh();
    } catch (err) {
      status.textContent = err.message;
    }
  });

  downloadBtn.addEventListener("click", async () => {
    if (!licCheck.checked) {
      status.textContent = "Tick the license box before downloading.";
      return;
    }
    try {
      status.textContent = "Starting download…";
      await post("/devil-magi2-setup/download", {
        quant: quantSel.value || "auto",
        format: formatSel.value || "sharded",
        include_lora: !!loraBox.checked,
        license_accepted: true,
      });
      await refresh();
    } catch (err) {
      status.textContent = err.message;
    }
  });

  cancelBtn.addEventListener("click", async () => {
    try {
      await post("/devil-magi2-setup/cancel", {});
      await refresh();
    } catch (err) {
      status.textContent = err.message;
    }
  });

  resumeBtn.addEventListener("click", async () => {
    if (!licCheck.checked) {
      status.textContent = "Tick the license box before resuming.";
      return;
    }
    try {
      await post("/devil-magi2-setup/resume", { license_accepted: true });
      await refresh();
    } catch (err) {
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
        return 780;
      },
      getHeight() {
        return 920;
      },
    });
    widget.serialize = false;
    widget.computeLayoutSize = () => ({ minHeight: 780, minWidth: 440 });
    widget.computeSize = (width) => [Math.max(width || 0, 440), 920];
  }

  const width = Math.max(node.size?.[0] || 0, 500);
  const height = Math.max(node.size?.[1] || 0, 1020);
  node.setSize?.([width, height]);

  refresh();
  state.timer = setInterval(refresh, POLL_MS);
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
