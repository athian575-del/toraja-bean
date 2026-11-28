"""Template HTML/SVG/CSS/JS murni 100% offline untuk kanvas grafis alur aplikasi (APP_FLOW_VISUAL.html)."""

from __future__ import annotations

APP_FLOW_VISUAL_TEMPLATE = """<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Peta Grafis Alur Aplikasi — __PROJECT_NAME__</title>
<style>
  :root {
    --bg-root: #0b1120;
    --bg-panel: #111827;
    --bg-card: #1e293b;
    --bg-input: #0f172a;
    --bg-hover: #273549;
    --border: #334155;
    --fg-primary: #f8fafc;
    --fg-secondary: #94a3b8;
    --fg-muted: #64748b;
    --blue: #38bdf8;
    --green: #10b981;
    --amber: #f59e0b;
    --purple: #c084fc;
    --red: #f43f5e;
  }
  * { box-sizing: border-box; }
  html, body {
    margin: 0; padding: 0; height: 100%; overflow: hidden;
    background: var(--bg-root); color: var(--fg-primary);
    font-family: "Segoe UI", system-ui, -apple-system, sans-serif;
    font-size: 12px;
  }
  .app-shell { display: flex; flex-direction: column; height: 100vh; }

  .topbar {
    background: var(--bg-card); border-bottom: 1px solid var(--border);
    padding: 8px 14px; display: flex; flex-wrap: wrap; gap: 10px;
    align-items: center; justify-content: space-between; z-index: 20;
  }
  .brand-group { display: flex; flex-direction: column; gap: 2px; }
  .brand-title { font-size: 13px; font-weight: 700; color: var(--fg-primary); }
  .brand-meta { font-size: 11px; color: var(--fg-secondary); }
  .ctrl-group { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }
  .divider { width: 1px; height: 22px; background: var(--border); margin: 0 2px; }

  button {
    background: var(--bg-input); color: var(--fg-primary);
    border: 1px solid var(--border); border-radius: 5px;
    padding: 5px 10px; font-size: 11px; font-weight: 600;
    cursor: pointer; transition: background 0.12s, border-color 0.12s;
  }
  button:hover { background: var(--bg-hover); border-color: #475569; }
  button.active-mode { background: #0c4a6e; border-color: var(--blue); color: #e0f2fe; }
  button.btn-green { background: #065f46; border-color: var(--green); color: #ecfdf5; }
  button.btn-green:hover { background: #047857; }
  button.btn-amber { background: #92400e; border-color: var(--amber); color: #fef3c7; }
  button.btn-amber:hover { background: #b45309; }

  .hub-box {
    display: flex; align-items: center; gap: 6px;
    background: var(--bg-input); border: 1px solid var(--border);
    padding: 4px 8px; border-radius: 5px; font-size: 11px;
  }
  .hub-box input[type="range"] { width: 72px; accent-color: var(--blue); }
  .hub-val { font-family: Consolas, monospace; color: var(--amber); font-weight: 700; min-width: 20px; }

  .workspace { display: flex; flex: 1; min-height: 0; }

  .sidebar {
    width: 292px; min-width: 250px; background: var(--bg-panel);
    border-right: 1px solid var(--border); display: flex; flex-direction: column;
  }
  .side-head { padding: 10px; border-bottom: 1px solid var(--border); display: flex; flex-direction: column; gap: 8px; }
  .search-input {
    width: 100%; background: var(--bg-input); color: var(--fg-primary);
    border: 1px solid var(--border); border-radius: 5px; padding: 6px 8px;
    font-size: 12px; outline: none;
  }
  .search-input:focus { border-color: var(--blue); }
  .side-filters { display: flex; gap: 4px; flex-wrap: wrap; }
  .side-filters button { flex: 1; padding: 4px 5px; font-size: 10.5px; }
  .side-list { flex: 1; overflow-y: auto; padding: 6px; }

  .side-item {
    display: flex; align-items: center; gap: 6px;
    padding: 5px 6px; border-radius: 5px; margin-bottom: 3px;
    border: 1px solid transparent; cursor: pointer;
  }
  .side-item:hover { background: var(--bg-hover); }
  .side-item.selected { background: #172554; border-color: var(--blue); }
  .side-item.is-off { opacity: 0.46; }
  .chk-btn {
    width: 22px; height: 20px; padding: 0; font-family: Consolas, monospace;
    font-size: 10.5px; flex-shrink: 0; text-align: center;
  }
  .chk-btn.on { background: #064e3b; border-color: var(--green); color: #6ee7b7; }
  .chk-btn.off { background: var(--bg-input); border-color: var(--border); color: var(--fg-muted); }
  .side-text { flex: 1; min-width: 0; display: flex; flex-direction: column; }
  .side-name {
    font-family: Consolas, monospace; font-size: 11px; color: var(--fg-primary);
    overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
  }
  .side-folder {
    font-family: Consolas, monospace; font-size: 9.5px; color: var(--fg-muted);
    overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
  }
  .pill {
    font-family: Consolas, monospace; font-size: 9px; font-weight: 700;
    padding: 1px 4px; border-radius: 3px; flex-shrink: 0;
  }
  .pill-anchor { background: #0c4a6e; color: #bae6fd; border: 1px solid var(--blue); }
  .pill-linked { background: #064e3b; color: #6ee7b7; border: 1px solid var(--green); }
  .pill-unref { background: #451a03; color: #fcd34d; border: 1px solid var(--amber); }
  .pill-asset { background: #3b0764; color: #e9d5ff; border: 1px solid var(--purple); }
  .pill-hub { background: #450a0a; color: #fca5a5; border: 1px solid var(--red); }
  .pill-deg { background: #1e293b; color: var(--fg-secondary); border: 1px solid var(--border); }

  .main-area { flex: 1; display: flex; flex-direction: column; min-width: 0; position: relative; }
  .focus-bar {
    background: #172033; border-bottom: 1px solid var(--border);
    padding: 7px 14px; display: none; align-items: center;
    justify-content: space-between; gap: 10px; flex-wrap: wrap;
  }
  .focus-bar.visible { display: flex; }
  .focus-info { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
  .focus-title { font-family: Consolas, monospace; font-size: 12.5px; font-weight: 700; color: var(--blue); }
  .focus-sub { color: var(--fg-secondary); font-size: 11px; }

  .legend-bar {
    background: var(--bg-panel); border-bottom: 1px solid var(--border);
    padding: 5px 14px; display: flex; flex-wrap: wrap; gap: 14px;
    align-items: center; font-size: 11px; color: var(--fg-secondary);
  }
  .leg-item { display: flex; align-items: center; gap: 5px; }
  .leg-swatch { width: 18px; height: 3px; border-radius: 2px; display: inline-block; }
  .leg-static { background: var(--green); }
  .leg-dyn { background: var(--purple); }
  .leg-asset { background: var(--blue); }
  .leg-cyc { border-top: 2px dashed var(--amber); height: 0; }

  .viewport {
    flex: 1; overflow: auto; position: relative;
    background-image: radial-gradient(#1e293b 1px, transparent 1px);
    background-size: 22px 22px;
  }
  .stage { position: relative; transform-origin: 0 0; min-width: 100%; min-height: 100%; }
  #edge-layer { position: absolute; top: 0; left: 0; pointer-events: none; overflow: visible; }
  #edge-layer path { pointer-events: stroke; cursor: pointer; transition: opacity 0.14s; }
  #card-layer { position: absolute; top: 0; left: 0; }

  .col-header {
    position: absolute; font-size: 10.5px; font-weight: 700; letter-spacing: 0.5px;
    text-transform: uppercase; color: var(--fg-secondary);
    background: rgba(15, 23, 42, 0.92); border: 1px solid var(--border);
    padding: 4px 10px; border-radius: 999px;
  }

  .mod-card {
    position: absolute; width: 274px; background: var(--bg-card);
    border: 1px solid var(--border); border-radius: 7px;
    box-shadow: 0 6px 16px rgba(0, 0, 0, 0.35);
    overflow: hidden; transition: border-color 0.14s, opacity 0.14s, box-shadow 0.14s;
  }
  .mod-card:hover { border-color: var(--blue); }
  .mod-card.selected {
    border-color: var(--blue);
    box-shadow: 0 0 0 2px rgba(56, 189, 248, 0.42), 0 8px 22px rgba(0, 0, 0, 0.5);
  }
  .mod-card.st-anchor { border-top: 3px solid var(--blue); }
  .mod-card.st-linked { border-top: 3px solid var(--green); }
  .mod-card.st-hub { border-top: 3px solid var(--red); }
  .mod-card.st-asset { border-top: 3px solid var(--purple); }
  .mod-card.st-unref { border-top: 3px dashed var(--amber); }
  .mod-card.dimmed { opacity: 0.22; }

  .card-head {
    background: #0f172a; padding: 7px 9px; border-bottom: 1px solid var(--border);
    display: flex; align-items: center; justify-content: space-between; gap: 6px;
    cursor: pointer;
  }
  .card-title {
    font-family: Consolas, monospace; font-size: 12px; font-weight: 700;
    color: var(--fg-primary); overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
  }
  .mod-card.st-anchor .card-title { color: var(--blue); }
  .card-actions { display: flex; gap: 3px; flex-shrink: 0; }
  .card-actions button { padding: 1px 5px; font-size: 10px; line-height: 1.3; }
  .card-path {
    padding: 4px 9px; font-family: Consolas, monospace; font-size: 10px;
    color: var(--fg-secondary); background: #162032; border-bottom: 1px solid var(--border);
    overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
  }
  .card-meta {
    padding: 5px 9px; font-size: 10px; color: var(--fg-secondary);
    display: flex; align-items: center; justify-content: space-between; gap: 6px; flex-wrap: wrap;
  }
  .card-pills { display: flex; gap: 4px; flex-wrap: wrap; }
  .card-mechs {
    padding: 4px 9px 6px 9px; border-top: 1px solid rgba(51, 65, 85, 0.45);
    font-family: Consolas, monospace; font-size: 9.5px; color: #94a3b8;
  }
  .card-mechs div { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

  .empty-state {
    position: absolute; inset: 0; display: flex; flex-direction: column;
    align-items: center; justify-content: center; gap: 10px;
    color: var(--fg-secondary); text-align: center; padding: 30px;
  }
  .print-header { display: none; }

  @media print {
    @page { size: A4 landscape; margin: 10mm; }
    html, body { height: auto; overflow: visible; background: #ffffff; color: #0f172a; }
    .no-print { display: none !important; }
    .app-shell, .workspace, .main-area, .viewport {
      display: block; height: auto; overflow: visible; background: #ffffff;
    }
    .print-header {
      display: block; border-bottom: 2px solid #0f172a; padding-bottom: 8px; margin-bottom: 12px;
    }
    .print-header h1 { margin: 0 0 3px 0; font-size: 16px; color: #0f172a; }
    .print-header p { margin: 0; font-size: 10px; color: #334155; }
    .stage { transform: none !important; }
    .mod-card {
      background: #ffffff; border: 1px solid #64748b; box-shadow: none; color: #0f172a;
    }
    .mod-card.dimmed { opacity: 1 !important; }
    .card-head { background: #e2e8f0; border-bottom: 1px solid #94a3b8; }
    .card-title { color: #0f172a !important; }
    .card-path { background: #f8fafc; color: #334155; border-bottom: 1px solid #cbd5e1; }
    .card-meta, .card-mechs { color: #334155; }
    .col-header { background: #f1f5f9; color: #0f172a; border-color: #94a3b8; }
  }
</style>
</head>
<body>
<div class="app-shell">
  <div class="topbar no-print">
    <div class="brand-group">
      <div class="brand-title">PETA GRAFIS ALUR APLIKASI OFFLINE — __PROJECT_NAME__</div>
      <div class="brand-meta" id="meta-summary">Anchor: __ANCHOR_KEY__</div>
    </div>
    <div class="ctrl-group">
      <button id="btn-mode-lanes" class="active-mode">Peta Lajur BFS (Kiri → Kanan)</button>
      <button id="btn-mode-focus">Fokus 3-Kolom</button>
      <div class="divider"></div>
      <button id="btn-toggle-unref">Tampilkan UNREF</button>
      <div class="hub-box" title="Sembunyikan garis masuk menuju modul Hub (in-degree >= N) agar alur tidak kusut.">
        <label><input type="checkbox" id="chk-hide-hub"> Sembunyikan Garis Hub ≥</label>
        <input type="range" id="rng-hub" min="2" max="20" step="1" value="4">
        <span class="hub-val" id="lbl-hub-val">4</span>
      </div>
      <div class="divider"></div>
      <button id="btn-reset-vis" class="btn-green">Tampilkan Semua</button>
      <div class="divider"></div>
      <button id="btn-zoom-out">-</button>
      <button id="btn-zoom-reset">100%</button>
      <button id="btn-zoom-in">+</button>
      <div class="divider"></div>
      <button id="btn-print" class="btn-amber">Cetak / PDF Peta Aktif</button>
    </div>
  </div>

  <div class="workspace">
    <aside class="sidebar no-print">
      <div class="side-head">
        <input type="text" id="side-search" class="search-input" placeholder="Cari modul atau folder...">
        <div class="side-filters">
          <button data-filter="all" class="active-mode">Semua</button>
          <button data-filter="linked">Linked</button>
          <button data-filter="hub">Hub</button>
          <button data-filter="unref">UNREF</button>
          <button data-filter="cycle">Siklus</button>
        </div>
      </div>
      <div class="side-list" id="side-list"></div>
    </aside>

    <main class="main-area">
      <div class="focus-bar no-print" id="focus-bar">
        <div class="focus-info">
          <span class="focus-title" id="fb-title">-</span>
          <span class="focus-sub" id="fb-meta">-</span>
        </div>
        <div class="ctrl-group">
          <button id="fb-toggle-focus" class="active-mode">Lihat Fokus 3-Kolom</button>
          <button id="fb-hide-single">Sembunyikan Modul Ini</button>
          <button id="fb-clear">Tutup Pilihan</button>
        </div>
      </div>

      <div class="legend-bar no-print">
        <span class="leg-item"><span class="leg-swatch leg-static"></span> Import Statis (Pemanggil Kiri → Dipanggil Kanan)</span>
        <span class="leg-item"><span class="leg-swatch leg-dyn"></span> Panggilan Dinamis (importlib / pkgutil / subprocess / router)</span>
        <span class="leg-item"><span class="leg-swatch leg-asset"></span> Kaitan Aset Lokal</span>
        <span class="leg-item"><span class="leg-swatch leg-cyc"></span> Garis Balik / Siklus Import</span>
      </div>

      <div class="print-header">
        <h1>Peta Grafis Alur Aplikasi — __PROJECT_NAME__</h1>
        <p id="print-meta">Anchor: __ANCHOR_KEY__</p>
      </div>

      <div class="viewport" id="viewport">
        <div class="stage" id="canvas-stage">
          <svg id="edge-layer"></svg>
          <div id="card-layer"></div>
          <div class="empty-state" id="empty-state" style="display:none;">
            <strong style="font-size:15px;color:#f8fafc;">Peta Alur Kosong</strong>
            <span>Tidak ada modul aktif untuk digambar. Klik <b>Tampilkan Semua</b> di bilah atas.</span>
          </div>
        </div>
      </div>
    </main>
  </div>
</div>

<script>
(function() {
  "use strict";
  const DATA = __PAYLOAD_JSON__;
  const NODE_MAP = new Map();
  DATA.nodes.forEach(n => NODE_MAP.set(n.key, n));

  const CYCLE_KEYS = new Set();
  (DATA.mutual_cycles || []).forEach(pair => {
    if (Array.isArray(pair) && pair.length >= 2) {
      CYCLE_KEYS.add(pair[0]);
      CYCLE_KEYS.add(pair[1]);
    }
  });

  const state = {
    hiddenKeys: new Set(),
    showUnref: Boolean(DATA.default_show_unref),
    selectedKey: null,
    viewMode: "lanes",        // "lanes" | "focus"
    sideFilter: "all",        // "all" | "linked" | "hub" | "unref" | "cycle"
    search: "",
    hubThreshold: Math.max(2, Number(DATA.hub_threshold || 4)),
    hideHubEdges: Boolean(DATA.hide_hub_edges),
    zoom: 1.0
  };

  const elMetaSummary = document.getElementById("meta-summary");
  const elPrintMeta = document.getElementById("print-meta");
  const elSideList = document.getElementById("side-list");
  const elSideSearch = document.getElementById("side-search");
  const elStage = document.getElementById("canvas-stage");
  const elEdgeLayer = document.getElementById("edge-layer");
  const elCardLayer = document.getElementById("card-layer");
  const elEmptyState = document.getElementById("empty-state");
  const elFocusBar = document.getElementById("focus-bar");
  const elFbTitle = document.getElementById("fb-title");
  const elFbMeta = document.getElementById("fb-meta");
  const elFbToggleFocus = document.getElementById("fb-toggle-focus");
  const elChkHideHub = document.getElementById("chk-hide-hub");
  const elRngHub = document.getElementById("rng-hub");
  const elLblHubVal = document.getElementById("lbl-hub-val");
  const elBtnLanes = document.getElementById("btn-mode-lanes");
  const elBtnFocus = document.getElementById("btn-mode-focus");
  const elBtnToggleUnref = document.getElementById("btn-toggle-unref");
  const elBtnZoomReset = document.getElementById("btn-zoom-reset");

  const maxDeg = Math.max(12, Number(DATA.max_in_degree || 0) + 2, state.hubThreshold);
  elRngHub.max = String(maxDeg);
  elRngHub.value = String(state.hubThreshold);
  elLblHubVal.textContent = String(state.hubThreshold);
  elChkHideHub.checked = state.hideHubEdges;

  function escHtml(s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function natSort(a, b) {
    return String(a).localeCompare(String(b), undefined, { numeric: true, sensitivity: "base" });
  }

  function isNodeVisible(node) {
    if (state.hiddenKeys.has(node.key)) return false;
    if (node.is_unref && !state.showUnref) return false;
    return true;
  }

  function computeMetrics() {
    const activeNodes = DATA.nodes.filter(isNodeVisible);
    const activeSet = new Set(activeNodes.map(n => n.key));
    const activeEdges = DATA.edges.filter(
      e => activeSet.has(e.from) && activeSet.has(e.to)
    );

    const callersMap = new Map();
    const calleesMap = new Map();
    activeNodes.forEach(n => {
      callersMap.set(n.key, new Set());
      calleesMap.set(n.key, new Set());
    });
    activeEdges.forEach(e => {
      if (e.is_self_loop) return;
      if (callersMap.has(e.to)) callersMap.get(e.to).add(e.from);
      if (calleesMap.has(e.from)) calleesMap.get(e.from).add(e.to);
    });

    const inDeg = new Map();
    const outDeg = new Map();
    const hubSet = new Set();
    activeNodes.forEach(n => {
      const idg = callersMap.get(n.key).size;
      const odg = calleesMap.get(n.key).size;
      inDeg.set(n.key, idg);
      outDeg.set(n.key, odg);
      if (idg >= state.hubThreshold) hubSet.add(n.key);
    });

    const visibleEdges = [];
    let suppressedCount = 0;
    activeEdges.forEach(e => {
      if (state.hideHubEdges && !e.is_self_loop && hubSet.has(e.to)) {
        suppressedCount += 1;
      } else {
        visibleEdges.push(e);
      }
    });

    return {
      activeNodes, activeSet, activeEdges, visibleEdges, suppressedCount,
      callersMap, calleesMap, inDeg, outDeg, hubSet
    };
  }

  function computeBfsLanes(activeNodes, inDeg, outDeg) {
    if (activeNodes.length === 0) return { columns: [], titles: [] };
    const cmp = (a, b) => {
      const aAnc = a === DATA.anchor_key ? 0 : 1;
      const bAnc = b === DATA.anchor_key ? 0 : 1;
      if (aAnc !== bAnc) return aAnc - bAnc;
      const da = inDeg.get(a) || 0;
      const db = inDeg.get(b) || 0;
      if (da !== db) return db - da;
      const oa = outDeg.get(a) || 0;
      const ob = outDeg.get(b) || 0;
      if (oa !== ob) return ob - oa;
      return natSort(a, b);
    };

    const buckets = new Map();
    const unrefKeys = [];
    activeNodes.forEach(n => {
      if (n.bfs_depth >= 0 && !n.is_unref) {
        if (!buckets.has(n.bfs_depth)) buckets.set(n.bfs_depth, []);
        buckets.get(n.bfs_depth).push(n.key);
      } else {
        unrefKeys.push(n.key);
      }
    });

    const columns = [];
    const titles = [];
    Array.from(buckets.keys()).sort((a, b) => a - b).forEach(depth => {
      const col = buckets.get(depth).sort(cmp);
      columns.push(col);
      const label = depth === 0 ? "L0 Anchor" : "L" + depth + " BFS";
      titles.push(label + " (" + col.length + ")");
    });
    if (unrefKeys.length > 0) {
      unrefKeys.sort(cmp);
      columns.push(unrefKeys);
      titles.push("UNREF (" + unrefKeys.length + ")");
    }
    return { columns, titles };
  }

  function buildCardHtml(node, metrics, extraBadge) {
    const isSel = state.selectedKey === node.key;
    const idg = metrics.inDeg.get(node.key) || 0;
    const odg = metrics.outDeg.get(node.key) || 0;
    const isHub = metrics.hubSet.has(node.key);

    let stCls = "st-linked";
    if (node.status === "ANCHOR") stCls = "st-anchor";
    else if (node.is_unref) stCls = "st-unref";
    else if (isHub) stCls = "st-hub";
    else if (node.kind === "asset") stCls = "st-asset";

    const pills = [];
    if (node.status === "ANCHOR") pills.push("<span class='pill pill-anchor'>ANCHOR</span>");
    else if (node.is_unref) pills.push("<span class='pill pill-unref'>" + escHtml(node.status) + "</span>");
    else if (node.kind === "asset") pills.push("<span class='pill pill-asset'>ASSET</span>");
    else pills.push("<span class='pill pill-linked'>L" + node.bfs_depth + "</span>");

    if (isHub) pills.push("<span class='pill pill-hub'>HUB:" + idg + "</span>");
    if (node.has_self_loop) pills.push("<span class='pill pill-asset'>↻</span>");
    if (CYCLE_KEYS.has(node.key)) pills.push("<span class='pill pill-unref'>⇄</span>");
    if (extraBadge) pills.push("<span class='pill pill-hub'>" + escHtml(extraBadge) + "</span>");

    const outEdges = metrics.activeEdges.filter(e => e.from === node.key && !e.is_self_loop);
    const mechPreview = outEdges.slice(0, 3).map(e => {
      const dstNode = NODE_MAP.get(e.to);
      const dstShort = dstNode ? dstNode.name : e.to;
      return "<div>→ " + escHtml(dstShort) + " <span style='color:#64748b'>(" + escHtml(e.label) + ")</span></div>";
    }).join("");
    const moreNote = outEdges.length > 3
      ? "<div style='color:#64748b'>+" + (outEdges.length - 3) + " panggilan lain</div>"
      : "";

    const lineStr = node.line_count >= 0 ? (node.line_count + " brs") : "-";

    return (
      "<div class='mod-card " + stCls + (isSel ? " selected" : "") + "' data-key='" + escHtml(node.key) + "'>" +
        "<div class='card-head' data-act='select' data-key='" + escHtml(node.key) + "'>" +
          "<span class='card-title' title='" + escHtml(node.key) + "'>" + escHtml(node.name) + "</span>" +
          "<div class='card-actions no-print'>" +
            "<button data-act='hide' data-key='" + escHtml(node.key) + "' title='Sembunyikan modul ini'>×</button>" +
          "</div>" +
        "</div>" +
        "<div class='card-path' title='" + escHtml(node.key) + "'>" + escHtml(node.folder) + "</div>" +
        "<div class='card-meta'>" +
          "<span>In:" + idg + " | Out:" + odg + " | " + escHtml(lineStr) + "</span>" +
          "<span class='card-pills'>" + pills.join("") + "</span>" +
        "</div>" +
        (mechPreview ? "<div class='card-mechs'>" + mechPreview + moreNote + "</div>" : "") +
      "</div>"
    );
  }

  function drawEdges(edgesToDraw, rects, focusKey) {
    const NS = "http://www.w3.org/2000/svg";
    elEdgeLayer.innerHTML = "";

    const defs = document.createElementNS(NS, "defs");
    const markers = [
      ["arr-static", "#10b981"],
      ["arr-dyn", "#c084fc"],
      ["arr-asset", "#38bdf8"],
      ["arr-back", "#f59e0b"]
    ];
    markers.forEach(([id, color]) => {
      const m = document.createElementNS(NS, "marker");
      m.setAttribute("id", id);
      m.setAttribute("viewBox", "0 0 10 10");
      m.setAttribute("refX", "9");
      m.setAttribute("refY", "5");
      m.setAttribute("markerWidth", "6");
      m.setAttribute("markerHeight", "6");
      m.setAttribute("orient", "auto-start-reverse");
      const p = document.createElementNS(NS, "path");
      p.setAttribute("d", "M 0 1 L 10 5 L 0 9 z");
      p.setAttribute("fill", color);
      m.appendChild(p);
      defs.appendChild(m);
    });
    elEdgeLayer.appendChild(defs);

    const pairSlot = new Map();

    edgesToDraw.forEach(e => {
      if (e.is_self_loop) return;
      const rSrc = rects.get(e.from);
      const rDst = rects.get(e.to);
      if (!rSrc || !rDst) return;

      const pairKey = e.from + "->" + e.to;
      const slot = pairSlot.get(pairKey) || 0;
      pairSlot.set(pairKey, slot + 1);
      const offsetY = ((slot % 5) - Math.floor(Math.min(slot, 4) / 2)) * 10;

      const isBack = rSrc.col > rDst.col;
      const isSameCol = rSrc.col === rDst.col;
      let d = "";

      if (isSameCol) {
        const x1 = rSrc.x + rSrc.w;
        const y1 = rSrc.y + Math.min(30, rSrc.h / 2) + offsetY;
        const x2 = rDst.x + rDst.w;
        const y2 = rDst.y + Math.min(30, rDst.h / 2) + offsetY;
        const bend = 44 + (slot * 14);
        d = "M " + x1 + " " + y1 + " C " + (x1 + bend) + " " + y1 + ", " + (x2 + bend) + " " + y2 + ", " + x2 + " " + y2;
      } else if (!isBack) {
        const x1 = rSrc.x + rSrc.w;
        const y1 = rSrc.y + Math.min(32, rSrc.h * 0.45) + offsetY;
        const x2 = rDst.x;
        const y2 = rDst.y + Math.min(32, rDst.h * 0.45) + offsetY;
        const dx = Math.max(46, Math.abs(x2 - x1) * 0.45);
        d = "M " + x1 + " " + y1 + " C " + (x1 + dx) + " " + y1 + ", " + (x2 - dx) + " " + y2 + ", " + x2 + " " + y2;
      } else {
        const x1 = rSrc.x;
        const y1 = rSrc.y + 18 + offsetY;
        const x2 = rDst.x + rDst.w;
        const y2 = rDst.y + 18 + offsetY;
        const lift = 34 + (slot * 12);
        const midX = (x1 + x2) / 2;
        const midY = Math.min(y1, y2) - lift;
        d = "M " + x1 + " " + y1 + " Q " + midX + " " + midY + " " + x2 + " " + y2;
      }

      const dstNode = NODE_MAP.get(e.to);
      const isAssetTarget = dstNode && dstNode.kind === "asset";

      let stroke = "#10b981";
      let marker = "url(#arr-static)";
      let sw = "1.8";
      let dash = "";

      if (isBack || e.is_mutual_cycle) {
        stroke = "#f59e0b";
        marker = "url(#arr-back)";
        sw = "1.9";
        dash = "6,4";
      } else if (e.is_dynamic) {
        stroke = "#c084fc";
        marker = "url(#arr-dyn)";
        sw = "2.1";
      } else if (isAssetTarget) {
        stroke = "#38bdf8";
        marker = "url(#arr-asset)";
        sw = "1.9";
      }

      let opacity = "0.75";
      if (focusKey) {
        const touches = (e.from === focusKey || e.to === focusKey);
        opacity = touches ? "1" : "0.12";
        if (touches) sw = String(Number(sw) + 0.6);
      }

      const path = document.createElementNS(NS, "path");
      path.setAttribute("d", d);
      path.setAttribute("fill", "none");
      path.setAttribute("stroke", stroke);
      path.setAttribute("stroke-width", sw);
      path.setAttribute("opacity", opacity);
      path.setAttribute("marker-end", marker);
      if (dash) path.setAttribute("stroke-dasharray", dash);

      const title = document.createElementNS(NS, "title");
      title.textContent = e.from + " -> " + e.to + " | " + e.label;
      path.appendChild(title);
      elEdgeLayer.appendChild(path);
    });
  }

  function renderSidebar(metrics) {
    const q = state.search.trim().toLowerCase();
    const items = DATA.nodes.filter(n => {
      if (state.sideFilter === "linked" && n.is_unref) return false;
      if (state.sideFilter === "unref" && !n.is_unref) return false;
      if (state.sideFilter === "hub" && !metrics.hubSet.has(n.key)) return false;
      if (state.sideFilter === "cycle" && !CYCLE_KEYS.has(n.key)) return false;
      if (!q) return true;
      return n.key.toLowerCase().includes(q) || n.name.toLowerCase().includes(q);
    });

    elSideList.innerHTML = items.map(n => {
      const isVis = isNodeVisible(n);
      const isSel = state.selectedKey === n.key;
      const idg = metrics.inDeg.get(n.key) || 0;
      const isHub = metrics.hubSet.has(n.key);

      let stPill = "<span class='pill pill-linked'>L" + n.bfs_depth + "</span>";
      if (n.status === "ANCHOR") stPill = "<span class='pill pill-anchor'>ANC</span>";
      else if (n.is_unref) stPill = "<span class='pill pill-unref'>UNREF</span>";
      else if (n.kind === "asset") stPill = "<span class='pill pill-asset'>AST</span>";

      return (
        "<div class='side-item" + (isSel ? " selected" : "") + (isVis ? "" : " is-off") + "' data-side-act='select' data-key='" + escHtml(n.key) + "'>" +
          "<button class='chk-btn " + (isVis ? "on" : "off") + "' data-side-act='toggle' data-key='" + escHtml(n.key) + "'>" + (isVis ? "✓" : " ") + "</button>" +
          "<div class='side-text'>" +
            "<span class='side-name' title='" + escHtml(n.key) + "'>" + escHtml(n.name) + "</span>" +
            "<span class='side-folder'>" + escHtml(n.folder) + "</span>" +
          "</div>" +
          stPill +
          (isHub ? "<span class='pill pill-hub'>HUB</span>" : "") +
          "<span class='pill pill-deg'>in:" + idg + "</span>" +
        "</div>"
      );
    }).join("");
  }

  function renderFocusBar(metrics) {
    if (!state.selectedKey || !metrics.activeSet.has(state.selectedKey)) {
      elFocusBar.classList.remove("visible");
      return;
    }
    const node = NODE_MAP.get(state.selectedKey);
    const idg = metrics.inDeg.get(node.key) || 0;
    const odg = metrics.outDeg.get(node.key) || 0;
    const lvlTxt = node.bfs_depth >= 0 ? ("L" + node.bfs_depth) : "UNREF";

    elFbTitle.textContent = node.key;
    elFbMeta.textContent =
      "Status: " + node.status + " (" + lvlTxt + ") | Pemanggil (In): " + idg +
      " | Dipanggil (Out): " + odg +
      (node.line_count >= 0 ? (" | " + node.line_count + " baris") : "");

    elFbToggleFocus.textContent = state.viewMode === "focus" ? "Kembali ke Peta Lajur" : "Lihat Fokus 3-Kolom";
    elFocusBar.classList.add("visible");
  }

  function renderCanvas(metrics) {
    elCardLayer.innerHTML = "";
    elEdgeLayer.innerHTML = "";

    if (metrics.activeNodes.length === 0) {
      elEmptyState.style.display = "flex";
      elStage.style.width = "100%";
      elStage.style.height = "100%";
      return;
    }
    elEmptyState.style.display = "none";

    const CARD_W = 274;
    const COL_GAP = 104;
    const ROW_GAP = 18;
    const PAD_X = 36;
    const PAD_Y = 54;

    let columns = [];
    let colTitles = [];
    let edgesToDraw = metrics.visibleEdges;
    const badgeByKey = new Map();

    if (state.viewMode === "focus") {
      if (!state.selectedKey || !metrics.activeSet.has(state.selectedKey)) {
        state.selectedKey = metrics.activeNodes[0].key;
      }
      const fKey = state.selectedKey;
      const callers = new Set();
      const callees = new Set();
      metrics.activeEdges.forEach(e => {
        if (e.is_self_loop) return;
        if (e.to === fKey && e.from !== fKey) callers.add(e.from);
        if (e.from === fKey && e.to !== fKey) callees.add(e.to);
      });
      callers.forEach(c => {
        if (callees.has(c)) {
          callees.delete(c);
          badgeByKey.set(c, "⇄ 2-Arah");
        }
      });
      columns = [
        Array.from(callers).sort(natSort),
        [fKey],
        Array.from(callees).sort(natSort)
      ];
      colTitles = [
        "Pemanggil / Callers (" + columns[0].length + ")",
        "Modul Fokus",
        "Dipanggil / Callees (" + columns[2].length + ")"
      ];
      edgesToDraw = metrics.activeEdges.filter(
        e => !e.is_self_loop && (e.from === fKey || e.to === fKey)
      );
    } else {
      const laid = computeBfsLanes(metrics.activeNodes, metrics.inDeg, metrics.outDeg);
      columns = laid.columns;
      colTitles = laid.titles;
    }

    const htmlParts = [];
    columns.forEach((colKeys, colIdx) => {
      const left = PAD_X + colIdx * (CARD_W + COL_GAP);
      htmlParts.push(
        "<div class='col-header' style='left:" + left + "px;top:14px;'>" + escHtml(colTitles[colIdx]) + "</div>"
      );
      colKeys.forEach(k => {
        const node = NODE_MAP.get(k);
        if (node) htmlParts.push(buildCardHtml(node, metrics, badgeByKey.get(k) || ""));
      });
    });
    elCardLayer.innerHTML = htmlParts.join("");

    const rects = new Map();
    let maxRight = 820;
    let maxBottom = 500;

    const connectedToSelected = new Set();
    if (state.selectedKey && state.viewMode === "lanes") {
      connectedToSelected.add(state.selectedKey);
      edgesToDraw.forEach(e => {
        if (e.from === state.selectedKey) connectedToSelected.add(e.to);
        if (e.to === state.selectedKey) connectedToSelected.add(e.from);
      });
    }

    columns.forEach((colKeys, colIdx) => {
      const left = PAD_X + colIdx * (CARD_W + COL_GAP);
      let cursorY = PAD_Y;
      colKeys.forEach(k => {
        const cardEl = elCardLayer.querySelector(".mod-card[data-key='" + CSS.escape(k) + "']");
        if (!cardEl) return;
        cardEl.style.left = left + "px";
        cardEl.style.top = cursorY + "px";
        if (state.selectedKey && state.viewMode === "lanes" && !connectedToSelected.has(k)) {
          cardEl.classList.add("dimmed");
        }
        const h = cardEl.offsetHeight || 96;
        rects.set(k, { x: left, y: cursorY, w: CARD_W, h: h, col: colIdx });
        cursorY += h + ROW_GAP;
        maxRight = Math.max(maxRight, left + CARD_W + PAD_X + 80);
        maxBottom = Math.max(maxBottom, cursorY + 60);
      });
    });

    elStage.style.width = maxRight + "px";
    elStage.style.height = maxBottom + "px";
    elStage.style.transform = "scale(" + state.zoom + ")";

    elEdgeLayer.setAttribute("width", String(maxRight));
    elEdgeLayer.setAttribute("height", String(maxBottom));
    elEdgeLayer.setAttribute("viewBox", "0 0 " + maxRight + " " + maxBottom);

    drawEdges(edgesToDraw, rects, state.selectedKey);
  }

  function renderAll() {
    const metrics = computeMetrics();

    elBtnLanes.classList.toggle("active-mode", state.viewMode === "lanes");
    elBtnFocus.classList.toggle("active-mode", state.viewMode === "focus");
    elBtnToggleUnref.classList.toggle("active-mode", state.showUnref);
    elBtnToggleUnref.textContent = (state.showUnref ? "Sembunyikan" : "Tampilkan") + " UNREF (" + (DATA.total_unref || 0) + ")";
    elBtnZoomReset.textContent = Math.round(state.zoom * 100) + "%";

    const hubNote = state.hideHubEdges
      ? " | Garis Hub Disembunyikan: " + metrics.suppressedCount
      : "";
    const summaryText =
      "Anchor: " + DATA.anchor_key + " | Modul Tampil: " + metrics.activeNodes.length + "/" + DATA.nodes.length +
      " (Linked: " + (DATA.total_linked || 0) + ", UNREF: " + (DATA.total_unref || 0) + ")" +
      " | Sisi: " + metrics.visibleEdges.length + "/" + metrics.activeEdges.length +
      hubNote + " | Siklus 2-Arah: " + (DATA.mutual_cycles ? DATA.mutual_cycles.length : 0);

    elMetaSummary.textContent = summaryText;
    elPrintMeta.textContent = summaryText + " | Waktu: " + DATA.generated_at;

    renderSidebar(metrics);
    renderFocusBar(metrics);
    renderCanvas(metrics);
  }

  elBtnLanes.addEventListener("click", () => { state.viewMode = "lanes"; renderAll(); });
  elBtnFocus.addEventListener("click", () => {
    const metrics = computeMetrics();
    if (!state.selectedKey && metrics.activeNodes.length > 0) {
      state.selectedKey = metrics.activeNodes[0].key;
    }
    state.viewMode = "focus";
    renderAll();
  });
  elBtnToggleUnref.addEventListener("click", () => {
    state.showUnref = !state.showUnref;
    renderAll();
  });
  elChkHideHub.addEventListener("change", () => {
    state.hideHubEdges = elChkHideHub.checked;
    renderAll();
  });
  elRngHub.addEventListener("input", () => {
    state.hubThreshold = Number(elRngHub.value);
    elLblHubVal.textContent = String(state.hubThreshold);
    renderAll();
  });
  document.getElementById("btn-reset-vis").addEventListener("click", () => {
    state.hiddenKeys.clear();
    renderAll();
  });
  document.getElementById("btn-zoom-in").addEventListener("click", () => {
    state.zoom = Math.min(1.8, Math.round((state.zoom + 0.1) * 10) / 10);
    renderAll();
  });
  document.getElementById("btn-zoom-out").addEventListener("click", () => {
    state.zoom = Math.max(0.4, Math.round((state.zoom - 0.1) * 10) / 10);
    renderAll();
  });
  elBtnZoomReset.addEventListener("click", () => { state.zoom = 1.0; renderAll(); });
  document.getElementById("btn-print").addEventListener("click", () => window.print());

  elSideSearch.addEventListener("input", () => { state.search = elSideSearch.value; renderAll(); });
  document.querySelectorAll(".side-filters button").forEach(btn => {
    btn.addEventListener("click", () => {
      state.sideFilter = btn.getAttribute("data-filter") || "all";
      if (state.sideFilter === "unref" && !state.showUnref) {
        state.showUnref = true;
      }
      document.querySelectorAll(".side-filters button").forEach(b => b.classList.remove("active-mode"));
      btn.classList.add("active-mode");
      renderAll();
    });
  });

  elSideList.addEventListener("click", (ev) => {
    const target = ev.target.closest("[data-side-act]");
    if (!target) return;
    const act = target.getAttribute("data-side-act");
    const key = target.getAttribute("data-key");
    if (!key) return;
    ev.stopPropagation();
    const node = NODE_MAP.get(key);
    if (!node) return;

    if (act === "toggle") {
      if (node.is_unref && !state.showUnref) {
        state.showUnref = true;
        state.hiddenKeys.delete(key);
      } else if (state.hiddenKeys.has(key)) {
        state.hiddenKeys.delete(key);
      } else {
        state.hiddenKeys.add(key);
        if (state.selectedKey === key) {
          state.selectedKey = null;
          if (state.viewMode === "focus") state.viewMode = "lanes";
        }
      }
      renderAll();
      return;
    }

    if (act === "select") {
      if (node.is_unref && !state.showUnref) state.showUnref = true;
      state.hiddenKeys.delete(key);
      state.selectedKey = (state.selectedKey === key && state.viewMode === "lanes") ? null : key;
      renderAll();
    }
  });

  elCardLayer.addEventListener("click", (ev) => {
    const target = ev.target.closest("[data-act]");
    if (!target) return;
    const act = target.getAttribute("data-act");
    const key = target.getAttribute("data-key");
    if (!key) return;
    ev.stopPropagation();

    if (act === "hide") {
      state.hiddenKeys.add(key);
      if (state.selectedKey === key) {
        state.selectedKey = null;
        if (state.viewMode === "focus") state.viewMode = "lanes";
      }
      renderAll();
      return;
    }
    if (act === "select") {
      state.selectedKey = key;
      renderAll();
    }
  });

  elFbToggleFocus.addEventListener("click", () => {
    state.viewMode = state.viewMode === "focus" ? "lanes" : "focus";
    renderAll();
  });
  document.getElementById("fb-hide-single").addEventListener("click", () => {
    if (!state.selectedKey) return;
    state.hiddenKeys.add(state.selectedKey);
    state.selectedKey = null;
    if (state.viewMode === "focus") state.viewMode = "lanes";
    renderAll();
  });
  document.getElementById("fb-clear").addEventListener("click", () => {
    state.selectedKey = null;
    state.viewMode = "lanes";
    renderAll();
  });

  renderAll();
})();
</script>
</body>
</html>
"""
