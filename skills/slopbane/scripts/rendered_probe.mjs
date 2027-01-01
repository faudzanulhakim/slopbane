#!/usr/bin/env node
// rendered_probe.mjs - rendered box-density probe (WARN only).
//
// Why this exists: the source-level identical-cards check counts
// elements whose class name contains "card". A utility-CSS
// dashboard draws its boxes with border/radius/background utilities
// and no such class name, so that check is blind exactly where the
// eye complains: a first viewport tiled with separated boxes, a
// button on every tile, and a paragraph under every heading. This
// probe measures the rendered page instead - computed styles and
// geometry in a real Chromium - and never reads a class name.
//
// Measured in the first viewport (default 1440x900, --width/--height
// to change):
//   - bordered containers: visible elements with a computed border
//     (width > 0, style not none/hidden) on at least 3 of 4 sides,
//     at least 80x40px, excluding form controls (button, input,
//     select, textarea) and table cells (td, th). Three sides, not
//     one: a lone border-bottom is a row divider, not a box.
//   - box nesting depth: the deepest chain of bordered containers
//     inside bordered containers (1 = boxes on the ground only).
//   - boxed area: share of the first viewport inside bordered
//     containers, by grid sampling (8px cells, a cell counts when
//     its centre falls inside any bordered rect clipped to the
//     viewport; overlaps count once, so this is a union estimate,
//     accurate to roughly the cell size). Reported raw, and again
//     excluding the single largest container ("inner" boxed area):
//     one app shell or workbench panel covering the screen is not
//     density, the boxes tiled inside it are.
//   - visible actions: button, [role=button], a[href], and
//     button-like inputs intersecting the first viewport.
//   - visible text characters: text nodes whose rendered rect
//     intersects the first viewport, whitespace-trimmed per node.
//   - identical sibling groups: groups of >= 4 bordered containers
//     sharing a parent and near-identical size (width and height
//     within 4px) - the uniform tile grid, whatever it is named.
//
// Findings are WARN only, never FAIL. The thresholds below are an
// initial conservative calibration, not a verdict: they are meant
// to be moved by measuring rejected and accepted builds, and the
// raw numbers are always printed so a human can judge. Do not add
// decoration to lower a number; the honest fixes are merging
// panels, rows/tables instead of tiles, a metric strip instead of
// metric boxes, and secondary actions behind a menu. Whether the
// page reads as generated is the owner's call (see
// references/visual-critique-loop.md), not this script's.
//
// Known limits: boxes drawn with box-shadow or background contrast
// alone (no border) are not counted; canvas/WebGL surfaces are
// invisible to it; text inside shadow DOM is not walked; the first
// viewport only - density below the fold is not measured.
//
// Usage: node rendered_probe.mjs <page> [--width 1440] [--height 900] [--json]
// Exit 0 always when the probe ran (WARNs included), 1 infra error
// (no Chromium, page did not load). Follows layout_check.mjs: CDP
// via chrome_spawn.mjs, no dependencies, page served over local
// HTTP (127.0.0.1, not file://).
import { spawnChrome, killChrome, installChromeCleanup } from "./chrome_spawn.mjs";
import { createServer } from "node:http";
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { join, dirname, basename, extname, resolve } from "node:path";
import { homedir } from "node:os";

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// Initial conservative calibration (WARN bars). Move these only
// from measured rejected/accepted builds, never to silence a page.
const THRESHOLDS = {
  borderedContainers: 12, // > 12 bordered boxes in the first viewport
  nestingDepth: 3,        // >= 3 boxes deep
  innerBoxedAreaPct: 55,  // > 55% of the viewport inside inner boxes
  visibleActions: 16,     // > 16 actions competing in the first viewport
  textChars: 2200,        // > 2200 visible text chars in one viewport
  identicalGroup: 6,      // >= 6 near-identical sibling boxes (groups
                          // of 4-5 are reported, not warned: a small
                          // product row is ordinary)
};

function findChrome() {
  if (process.env.CHROME_BIN && existsSync(process.env.CHROME_BIN)) return process.env.CHROME_BIN;
  const roots = [
    join(homedir(), "workspace/tools/browsers"),
    join(homedir(), ".cache/puppeteer"),
    join(homedir(), ".cache/ms-playwright"),
  ];
  for (const root of roots) {
    if (!existsSync(root)) continue;
    const stack = [root];
    while (stack.length) {
      const d = stack.pop();
      let entries;
      try { entries = readdirSync(d, { withFileTypes: true }); } catch { continue; }
      for (const e of entries) {
        const p = join(d, e.name);
        if (e.isDirectory()) stack.push(p);
        else if (e.name === "chrome-headless-shell" || e.name === "chrome" || e.name === "headless_shell") return p;
      }
    }
  }
  for (const p of ["/usr/bin/chromium", "/usr/bin/chromium-browser",
                   "/usr/bin/google-chrome", "/usr/bin/google-chrome-stable"]) {
    if (existsSync(p)) return p;
  }
  return null;
}

// --- in-page probe --------------------------------------------------------
// No class names are read anywhere in here; that is the point.
const PROBE = `(() => {
  const vw = window.innerWidth, vh = window.innerHeight;
  const SKIP_TAGS = new Set(["BUTTON", "INPUT", "SELECT", "TEXTAREA", "TD", "TH",
    "SCRIPT", "STYLE", "IMG", "VIDEO", "CANVAS", "SVG", "HR", "BR"]);
  const intersects = (r) => r.bottom > 0 && r.top < vh && r.right > 0 && r.left < vw;
  const visible = (el) => {
    const r = el.getBoundingClientRect();
    if (r.width <= 0 || r.height <= 0) return null;
    const cs = getComputedStyle(el);
    if (cs.display === "none" || cs.visibility === "hidden" || parseFloat(cs.opacity) === 0) return null;
    return { r, cs };
  };
  const borderedSides = (cs) => {
    let n = 0;
    for (const side of ["Top", "Right", "Bottom", "Left"]) {
      const w = parseFloat(cs["border" + side + "Width"]) || 0;
      const s = cs["border" + side + "Style"];
      if (w > 0 && s !== "none" && s !== "hidden") n++;
    }
    return n;
  };

  // Bordered containers, whole page then first viewport.
  const all = [];
  for (const el of document.body.querySelectorAll("*")) {
    if (SKIP_TAGS.has(el.tagName)) continue;
    const v = visible(el);
    if (!v) continue;
    if (v.r.width < 80 || v.r.height < 40) continue;
    if (borderedSides(v.cs) < 3) continue;
    all.push({ el, r: v.r });
  }
  const inView = all.filter((b) => intersects(b.r));
  const inViewSet = new Set(inView.map((b) => b.el));
  const allSet = new Set(all.map((b) => b.el));

  // Nesting depth: bordered ancestors + 1, deepest in the viewport.
  let maxDepth = 0;
  for (const b of inView) {
    let depth = 1, p = b.el.parentElement;
    while (p) { if (allSet.has(p)) depth++; p = p.parentElement; }
    if (depth > maxDepth) maxDepth = depth;
  }

  // Boxed area by 8px grid sampling over rects clipped to the viewport.
  const clip = (r) => ({
    left: Math.max(0, r.left), top: Math.max(0, r.top),
    right: Math.min(vw, r.right), bottom: Math.min(vh, r.bottom),
  });
  const rects = inView.map((b) => clip(b.r))
    .filter((r) => r.right > r.left && r.bottom > r.top);
  const areaOf = (r) => (r.right - r.left) * (r.bottom - r.top);
  let largestIdx = -1, largestArea = 0;
  rects.forEach((r, i) => { if (areaOf(r) > largestArea) { largestArea = areaOf(r); largestIdx = i; } });
  const STEP = 8;
  const sampledPct = (list) => {
    if (!list.length) return 0;
    let inside = 0, total = 0;
    for (let y = STEP / 2; y < vh; y += STEP) {
      for (let x = STEP / 2; x < vw; x += STEP) {
        total++;
        for (const r of list) {
          if (x >= r.left && x < r.right && y >= r.top && y < r.bottom) { inside++; break; }
        }
      }
    }
    return Math.round((inside / total) * 1000) / 10;
  };
  const boxedAreaPct = sampledPct(rects);
  const innerBoxedAreaPct = sampledPct(rects.filter((_, i) => i !== largestIdx));

  // Visible actions in the first viewport.
  const actionEls = document.body.querySelectorAll(
    'button, [role="button"], a[href], input[type="button"], input[type="submit"], input[type="reset"]');
  let actions = 0;
  const actionsByTag = {};
  for (const el of actionEls) {
    const v = visible(el);
    if (!v || !intersects(v.r)) continue;
    actions++;
    const tag = el.tagName.toLowerCase();
    actionsByTag[tag] = (actionsByTag[tag] || 0) + 1;
  }

  // Visible text characters in the first viewport.
  let textChars = 0;
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let node;
  while ((node = walker.nextNode())) {
    const parent = node.parentElement;
    if (!parent || parent.tagName === "SCRIPT" || parent.tagName === "STYLE") continue;
    const text = node.textContent.trim();
    if (!text) continue;
    if (!visible(parent)) continue;
    const range = document.createRange();
    range.selectNodeContents(node);
    const r = range.getBoundingClientRect();
    if (r.width > 0 && intersects(r)) textChars += text.length;
  }

  // Near-identical bordered siblings (same parent, size within 4px).
  const byParent = new Map();
  for (const b of inView) {
    const p = b.el.parentElement;
    if (!p) continue;
    if (!byParent.has(p)) byParent.set(p, []);
    byParent.get(p).push(b);
  }
  const identicalGroups = [];
  for (const [parent, sibs] of byParent) {
    if (sibs.length < 4) continue;
    const sorted = [...sibs].sort((a, b) => a.r.width - b.r.width || a.r.height - b.r.height);
    const used = new Set();
    for (let i = 0; i < sorted.length; i++) {
      if (used.has(i)) continue;
      const group = [sorted[i]];
      for (let j = i + 1; j < sorted.length; j++) {
        if (used.has(j)) continue;
        if (Math.abs(sorted[j].r.width - sorted[i].r.width) <= 4
            && Math.abs(sorted[j].r.height - sorted[i].r.height) <= 4) {
          group.push(sorted[j]); used.add(j);
        }
      }
      if (group.length >= 4) {
        identicalGroups.push({
          parentTag: parent.tagName.toLowerCase(),
          count: group.length,
          width: Math.round(sorted[i].r.width),
          height: Math.round(sorted[i].r.height),
        });
      }
    }
  }
  identicalGroups.sort((a, b) => b.count - a.count);

  return {
    viewport: { width: vw, height: vh },
    borderedContainers: inView.length,
    borderedContainersTotal: all.length,
    nestingDepth: maxDepth,
    boxedAreaPct,
    innerBoxedAreaPct,
    visibleActions: actions,
    actionsByTag,
    textChars,
    identicalGroups,
  };
})()`;

function warningsFor(m) {
  const t = THRESHOLDS;
  const warnings = [];
  const warn = (id, value, threshold, detail) =>
    warnings.push({ id, severity: "WARN", value, threshold, detail });
  if (m.borderedContainers > t.borderedContainers) {
    warn("bordered-containers", m.borderedContainers, t.borderedContainers,
      `${m.borderedContainers} bordered containers in the first viewport (> ${t.borderedContainers}): merge panels, use rows/a table/a metric strip instead of separate boxes`);
  }
  if (m.nestingDepth >= t.nestingDepth) {
    warn("box-nesting", m.nestingDepth, t.nestingDepth,
      `bordered boxes nest ${m.nestingDepth} deep (>= ${t.nestingDepth}): inner boxes rarely need their own border`);
  }
  if (m.innerBoxedAreaPct > t.innerBoxedAreaPct) {
    warn("boxed-area", m.innerBoxedAreaPct, t.innerBoxedAreaPct,
      `${m.innerBoxedAreaPct}% of the first viewport sits inside inner bordered boxes (> ${t.innerBoxedAreaPct}%, largest shell/panel excluded): the viewport is tiled, not composed`);
  }
  if (m.visibleActions > t.visibleActions) {
    warn("visible-actions", m.visibleActions, t.visibleActions,
      `${m.visibleActions} visible actions in the first viewport (> ${t.visibleActions}): one primary action, secondary actions quieter or behind a menu`);
  }
  if (m.textChars > t.textChars) {
    warn("text-density", m.textChars, t.textChars,
      `${m.textChars} visible text characters in the first viewport (> ${t.textChars}): labels and numbers first, explanatory prose only where a decision needs it`);
  }
  for (const g of m.identicalGroups) {
    if (g.count >= t.identicalGroup) {
      warn("identical-siblings", g.count, t.identicalGroup,
        `${g.count} near-identical bordered siblings (${g.width}x${g.height}px under <${g.parentTag}>): a uniform tile grid - check a table or list would not read faster`);
    }
  }
  return warnings;
}

async function main() {
  const args = process.argv.slice(2);
  const target = args.find((a) => !a.startsWith("--"));
  const jsonOut = args.includes("--json");
  const widthIdx = args.indexOf("--width");
  const heightIdx = args.indexOf("--height");
  const width = widthIdx >= 0 ? Number(args[widthIdx + 1]) : 1440;
  const height = heightIdx >= 0 ? Number(args[heightIdx + 1]) : 900;
  if (!target || !Number.isFinite(width) || width <= 0 || !Number.isFinite(height) || height <= 0) {
    console.error("usage: rendered_probe.mjs <page> [--width 1440] [--height 900] [--json]");
    process.exit(1);
  }

  const isUrl = target.startsWith("http://") || target.startsWith("https://");
  const pagePath = isUrl ? null : resolve(target);
  if (!isUrl && !existsSync(pagePath)) {
    console.error(`rendered_probe: no such file: ${target}`);
    process.exit(1);
  }
  const chrome = findChrome();
  if (!chrome) {
    console.error("rendered_probe: no Chromium found. Install: npx @puppeteer/browsers install chrome-headless-shell, or set CHROME_BIN.");
    process.exit(1);
  }

  // Serve the page dir over local HTTP (relative CSS must resolve the
  // way a real server resolves it, not file://).
  let server = null;
  let url = target;
  if (!isUrl) {
    const pageDir = dirname(pagePath);
    const MIME = { ".html": "text/html", ".css": "text/css", ".js": "text/javascript",
      ".mjs": "text/javascript", ".json": "application/json", ".svg": "image/svg+xml",
      ".png": "image/png", ".jpg": "image/jpeg", ".webp": "image/webp" };
    server = createServer((req, res) => {
      const path = join(pageDir, decodeURIComponent(req.url.split("?")[0]).replace(/^\/+/, "") || basename(pagePath));
      if (!existsSync(path) || !path.startsWith(pageDir)) { res.writeHead(404); res.end(); return; }
      res.writeHead(200, { "Content-Type": MIME[extname(path)] || "application/octet-stream" });
      res.end(readFileSync(path));
    });
    await new Promise((res) => server.listen(0, "127.0.0.1", res));
    url = `http://127.0.0.1:${server.address().port}/${basename(pagePath)}`;
  }

  const port = 9350;
  const proc = spawnChrome(chrome, [
    "--headless", "--no-sandbox", "--disable-gpu", `--remote-debugging-port=${port}`,
    "--remote-debugging-address=127.0.0.1", "about:blank",
  ]);
  installChromeCleanup(proc);
  let metrics = null;
  try {
    let version = null;
    for (let i = 0; i < 50; i++) {
      try { version = await (await fetch(`http://127.0.0.1:${port}/json/version`)).json(); break; }
      catch { await sleep(200); }
    }
    if (!version) throw new Error("chromium did not start");
    const ws = new WebSocket(version.webSocketDebuggerUrl);
    await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
    let id = 0;
    const pending = new Map();
    ws.onmessage = (m) => {
      const msg = JSON.parse(m.data);
      if (msg.id && pending.has(msg.id)) { pending.get(msg.id)(msg); pending.delete(msg.id); }
    };
    const send = (method, params = {}, sessionId) => new Promise((res) => {
      const mid = ++id;
      pending.set(mid, res);
      ws.send(JSON.stringify({ id: mid, method, params, ...(sessionId ? { sessionId } : {}) }));
    });
    const { result: { targetId } } = await send("Target.createTarget", { url: "about:blank" });
    const { result: { sessionId } } = await send("Target.attachToTarget", { targetId, flatten: true });
    const S = (method, params) => send(method, params, sessionId);
    await S("Page.enable");
    await S("Runtime.enable");
    await S("Emulation.setDeviceMetricsOverride",
      { width, height, deviceScaleFactor: 1, mobile: width < 500 });
    await S("Page.navigate", { url });
    await sleep(1600);
    const r = await S("Runtime.evaluate", { expression: PROBE, returnByValue: true });
    metrics = r.result?.result?.value;
    if (!metrics) {
      const detail = r.result?.exceptionDetails?.exception?.description || "probe returned nothing";
      throw new Error(`probe failed (page may not have loaded): ${detail}`);
    }
    ws.close();
  } finally {
    await killChrome(proc);
    if (server) await new Promise((res) => server.close(res));
  }

  const warnings = warningsFor(metrics);
  if (jsonOut) {
    console.log(JSON.stringify(
      { page: target, requested: { width, height }, metrics,
        thresholds: THRESHOLDS, warnings }, null, 2));
  } else {
    const m = metrics;
    console.log(`rendered probe: ${target} at ${m.viewport.width}x${m.viewport.height} (first viewport)`);
    if (m.viewport.width !== width || m.viewport.height !== height) {
      // Mobile emulation on a page with no viewport meta tag lays out
      // at ~980px; report the truth instead of the request.
      console.log(`  note: requested ${width}x${height}, page laid out at ${m.viewport.width}x${m.viewport.height} (no viewport meta tag?)`);
    }
    console.log(`  bordered containers: ${m.borderedContainers} (whole page: ${m.borderedContainersTotal})`);
    console.log(`  box nesting depth:   ${m.nestingDepth}`);
    console.log(`  boxed area:          ${m.boxedAreaPct}% (inner, largest excluded: ${m.innerBoxedAreaPct}%)`);
    console.log(`  visible actions:     ${m.visibleActions} ${JSON.stringify(m.actionsByTag)}`);
    console.log(`  visible text chars:  ${m.textChars}`);
    console.log(`  identical sibling groups (>=4): ${
      m.identicalGroups.length
        ? m.identicalGroups.map((g) => `${g.count}x ${g.width}x${g.height}px under <${g.parentTag}>`).join(", ")
        : "none"}`);
    if (warnings.length) {
      console.log(`  ${warnings.length} WARN (advisory, thresholds are initial calibration):`);
      for (const w of warnings) console.log(`    WARN ${w.id}: ${w.detail}`);
    } else {
      console.log("  no WARN at the initial calibration thresholds (raw numbers above still stand)");
    }
  }
  process.exit(0);
}

main().catch((e) => { console.error("rendered_probe infra error:", e.message); process.exit(1); });
