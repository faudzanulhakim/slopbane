#!/usr/bin/env node
// Capture spec: measure a live page into a token spec.
//
// Loads the page in headless Chromium, walks the visible DOM, and
// aggregates computed styles into token candidates: colors (with usage
// counts), font families, type sizes, radii, shadows, spacing values.
// The output is a measured starting point for DESIGN.md when the
// reference is a live site rather than a screenshot: numbers from the
// browser's own cascade, not guesses from looking at it.
//
// Usage: node capture_spec.mjs <url-or-file> [--width 1440] [--json]
// Exit 0 ok, 1 infra error (no Chromium found).
// Chromium discovery: $CHROME_BIN, puppeteer/playwright caches, system paths.
import { spawnChrome, killChrome, installChromeCleanup } from "./chrome_spawn.mjs";
import { existsSync, readdirSync } from "node:fs";
import { join } from "node:path";
import { homedir } from "node:os";

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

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
  return null;
}

const PROBE = `(() => {
  const tally = (map, key) => { if (key) map[key] = (map[key] || 0) + 1; };
  const colors = {}, backgrounds = {}, fonts = {}, sizes = {}, weights = {},
        radii = {}, shadows = {}, spacing = {};
  const hex = (rgb) => {
    const m = rgb.match(/rgba?\\(([^)]+)\\)/);
    if (!m) return rgb;
    const p = m[1].split(",").map((v) => parseFloat(v));
    if (p.length === 4 && p[3] === 0) return null;
    return "#" + p.slice(0, 3).map((v) => Math.round(v).toString(16).padStart(2, "0")).join("");
  };
  let seen = 0;
  for (const el of document.querySelectorAll("body *")) {
    const r = el.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) continue;
    const cs = getComputedStyle(el);
    if (cs.display === "none" || cs.visibility === "hidden") continue;
    seen++;
    tally(colors, hex(cs.color));
    tally(backgrounds, hex(cs.backgroundColor));
    tally(fonts, cs.fontFamily.split(",")[0].trim().replace(/["']/g, ""));
    tally(sizes, cs.fontSize);
    tally(weights, cs.fontWeight);
    if (cs.borderRadius !== "0px") tally(radii, cs.borderRadius);
    if (cs.boxShadow !== "none") tally(shadows, cs.boxShadow.slice(0, 80));
    for (const v of [cs.paddingTop, cs.paddingLeft, cs.marginTop, cs.marginLeft]) {
      if (v !== "0px") tally(spacing, v);
    }
  }
  const top = (map, n) => Object.entries(map).sort((a, b) => b[1] - a[1]).slice(0, n)
    .map(([value, count]) => ({ value, count }));
  return {
    elements: seen,
    colors: top(colors, 12),
    backgrounds: top(backgrounds, 12),
    fonts: top(fonts, 6),
    font_sizes: top(sizes, 10),
    font_weights: top(weights, 6),
    radii: top(radii, 8),
    shadows: top(shadows, 6),
    spacing: top(spacing, 12),
  };
})()`;

async function main() {
  const args = process.argv.slice(2);
  const target = args.find((a) => !a.startsWith("--"));
  const widthIdx = args.indexOf("--width");
  const width = widthIdx >= 0 ? Number(args[widthIdx + 1]) : 1440;
  const asJson = args.includes("--json");
  if (!target) { console.error("usage: capture_spec.mjs <url-or-file> [--width N] [--json]"); process.exit(1); }
  const url = target.startsWith("http") || target.startsWith("file://") ? target : "file://" + (target.startsWith("/") ? target : join(process.cwd(), target));
  const chrome = findChrome();
  if (!chrome) {
    console.error("capture_spec: no Chromium found. Install: npx @puppeteer/browsers install chrome-headless-shell, or set CHROME_BIN.");
    process.exit(1);
  }
  const port = 9343;
  const proc = spawnChrome(chrome, [
    "--headless", "--no-sandbox", "--disable-gpu", `--remote-debugging-port=${port}`,
    "--remote-debugging-address=127.0.0.1", "about:blank",
  ]);
  installChromeCleanup(proc);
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
    await S("Emulation.setDeviceMetricsOverride", { width, height: 900, deviceScaleFactor: 1, mobile: false });
    await S("Page.navigate", { url });
    await sleep(1800);
    const r = await S("Runtime.evaluate", { expression: PROBE, returnByValue: true });
    const v = r.result?.result?.value;
    if (!v) throw new Error("probe returned nothing");
    ws.close();
    if (asJson) {
      console.log(JSON.stringify(v, null, 2));
      return;
    }
    console.log(`capture spec: ${v.elements} visible elements at ${width}px`);
    const show = (label, rows) => {
      console.log(label + ":");
      for (const row of rows) console.log(`  ${row.value}  (x${row.count})`);
    };
    show("text colors", v.colors);
    show("backgrounds", v.backgrounds);
    show("fonts", v.fonts);
    show("font sizes", v.font_sizes);
    show("font weights", v.font_weights);
    show("radii", v.radii);
    show("shadows", v.shadows);
    show("spacing", v.spacing);
  } finally {
    await killChrome(proc);
  }
}

main().catch((e) => { console.error("capture_spec infra error:", e.message); process.exit(1); });
