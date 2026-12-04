#!/usr/bin/env node
// Real-browser gate: loads the page in headless Chromium at four widths
// and checks what a screenshot cannot show: console errors, horizontal
// overflow, broken images, dead controls. Optionally captures
// screenshots for regression diffing (scripts/shot_diff.py).
//
// Usage:
//   node browser_gate.mjs <url-or-file> [--shots <dir>] [--widths 1440,1024,768,390]
// Exit 0 clean, 2 findings, 1 infra error (no Chromium found).
// Chromium discovery: $CHROME_BIN, puppeteer/playwright caches, system paths.
// Install one with: npx @puppeteer/browsers install chrome-headless-shell
import { spawnChrome, killChrome, installChromeCleanup } from "./chrome_spawn.mjs";
import { existsSync, mkdirSync, writeFileSync, readdirSync } from "node:fs";
import { join } from "node:path";
import { homedir } from "node:os";

const WIDTHS = [1440, 1024, 768, 390];
const HEIGHT = 900;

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
      let entries = [];
      try { entries = readdirSync(d, { withFileTypes: true }); } catch { continue; }
      for (const e of entries) {
        const p = join(d, e.name);
        if (e.isDirectory()) stack.push(p);
        else if (e.name === "chrome-headless-shell" || e.name === "chrome" || e.name === "chromium") return p;
      }
    }
  }
  for (const p of ["/usr/bin/chromium", "/usr/bin/chromium-browser", "/usr/bin/google-chrome", "/usr/bin/google-chrome-stable"]) {
    if (existsSync(p)) return p;
  }
  return null;
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function main() {
  const args = process.argv.slice(2);
  const target = args.find((a) => !a.startsWith("--"));
  const shotsIdx = args.indexOf("--shots");
  const shotsDir = shotsIdx >= 0 ? args[shotsIdx + 1] : null;
  const widthsIdx = args.indexOf("--widths");
  const widths = widthsIdx >= 0 ? args[widthsIdx + 1].split(",").map(Number) : WIDTHS;
  if (!target) { console.error("usage: browser_gate.mjs <url-or-file> [--shots <dir>] [--widths a,b,c]"); process.exit(1); }
  const url = target.startsWith("http") || target.startsWith("file://") ? target : "file://" + (target.startsWith("/") ? target : join(process.cwd(), target));
  const chrome = findChrome();
  if (!chrome) {
    console.error("browser_gate: no Chromium found. Install: npx @puppeteer/browsers install chrome-headless-shell, or set CHROME_BIN.");
    process.exit(1);
  }
  const port = 9333;
  const proc = spawnChrome(chrome, [
    "--headless", "--no-sandbox", "--disable-gpu", `--remote-debugging-port=${port}`,
    "--remote-debugging-address=127.0.0.1", "about:blank",
  ]);
  installChromeCleanup(proc);
  const findings = [];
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
    const events = [];
    ws.onmessage = (m) => {
      const msg = JSON.parse(m.data);
      if (msg.id && pending.has(msg.id)) { pending.get(msg.id)(msg); pending.delete(msg.id); }
      else if (msg.method) events.push(msg);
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
    await S("Log.enable");
    if (shotsDir) mkdirSync(shotsDir, { recursive: true });
    for (const w of widths) {
      events.length = 0;
      await S("Emulation.setDeviceMetricsOverride", { width: w, height: HEIGHT, deviceScaleFactor: 1, mobile: w < 500 });
      await S("Page.navigate", { url });
      await sleep(1800);
      const errs = events.filter((e) =>
        (e.method === "Runtime.consoleAPICalled" && e.params.type === "error") ||
        (e.method === "Log.entryAdded" && e.params.entry.level === "error") ||
        e.method === "Runtime.exceptionThrown");
      for (const e of errs.slice(0, 5)) {
        const text = e.params.entry?.text || e.params.exceptionDetails?.text || "console error";
        findings.push(`[${w}px] console error: ${String(text).slice(0, 140)}`);
      }
      const probe = await S("Runtime.evaluate", {
        expression: `(() => {
          const de = document.scrollingElement;
          const overflow = de.scrollWidth > de.clientWidth + 1;
          const offenders = [];
          if (overflow) {
            for (const el of document.querySelectorAll("*")) {
              const r = el.getBoundingClientRect();
              if (r.right > de.clientWidth + 1 && r.width > 0) offenders.push(el.tagName.toLowerCase() + (el.className && typeof el.className === "string" ? "." + el.className.split(" ")[0] : ""));
              if (offenders.length >= 3) break;
            }
          }
          const broken = [...document.images].filter(i => i.complete && i.naturalWidth === 0).map(i => i.src.slice(-60));
          const dead = [...document.querySelectorAll("a")].filter(a => ["#", "", "javascript:void(0)"].includes(a.getAttribute("href") || "")).length;
          const lum = (c) => { const [r, g, b] = c.map(v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
          const oklchToRgb = (L, C, H) => { const a = C * Math.cos(H * Math.PI / 180), b = C * Math.sin(H * Math.PI / 180); const l = Math.pow(L + 0.3963377774 * a + 0.2158037573 * b, 3), m = Math.pow(L - 0.1055613458 * a - 0.0638541728 * b, 3), s = Math.pow(L - 0.0894841775 * a - 1.2914855480 * b, 3); const lin = [4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s, -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s, -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s]; return lin.map(v => { v = Math.max(0, Math.min(1, v)); return Math.round(255 * (v <= 0.0031308 ? 12.92 * v : 1.055 * Math.pow(v, 1 / 2.4) - 0.055)); }); };
          const parse = (s) => { const ok = s.match(/oklch\\(([^)]+)\\)/); if (ok) { const p = ok[1].replace("%", " ").split(/[\\s/]+/).filter(Boolean).map(Number); if (p.length >= 3) return { rgb: oklchToRgb(p[0] > 1 ? p[0] / 100 : p[0], p[1], p[2]), a: p.length >= 4 ? p[3] : 1 }; return null; } const m = s.match(/rgba?\\(([^)]+)\\)/); if (!m) return null; const p = m[1].split(",").map(Number); return { rgb: p.slice(0, 3), a: p.length === 4 ? p[3] : 1 }; };
          const blend = (fg, bg) => fg.rgb.map((v, i) => Math.round(v * fg.a + bg[i] * (1 - fg.a)));
          const gradStop = (img) => { if (!img || img === "none") return null; const layers = img.split(/,(?![^()]*\))/); const last = layers[layers.length - 1] || ""; const m = last.match(/rgba?\([^)]+\)|oklch\([^)]+\)|#[0-9a-fA-F]{3,8}/); if (!m) return null; if (m[0][0] === "#") { const h = m[0].slice(1); const v = h.length <= 4 ? h.split("").map((c) => parseInt(c + c, 16)) : [0, 2, 4].map((i) => parseInt(h.slice(i, i + 2), 16)); return { rgb: v.slice(0, 3), a: 1 }; } return parse(m[0]); };
          const bgOf = (el) => { const stack = []; let n = el; while (n) { const cs = getComputedStyle(n); const c = parse(cs.backgroundColor); if (c && c.a > 0) { stack.push(c); if (c.a >= 1) break; } else { const g = gradStop(cs.backgroundImage); if (g && g.a > 0) { stack.push(g); if (g.a >= 1) break; } } n = n.parentElement; } let base = [255, 255, 255]; for (let i = stack.length - 1; i >= 0; i--) base = blend(stack[i], base); return base; };
          const fgOf = (el, bg) => { const c = parse(getComputedStyle(el).color); if (!c) return null; return c.a >= 1 ? c.rgb : blend(c, bg); };
          const lowContrast = [];
          const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
          let node;
          while ((node = walker.nextNode()) && lowContrast.length < 5) {
            if (!node.textContent.trim()) continue;
            const el = node.parentElement; if (!el) continue;
            const cs = getComputedStyle(el);
            const bg = bgOf(el);
            const fg = fgOf(el, bg); if (!fg) continue;
            const ratio = (Math.max(lum(fg), lum(bg)) + 0.05) / (Math.min(lum(fg), lum(bg)) + 0.05);
            const size = parseFloat(cs.fontSize);
            const need = size >= 18 || (size >= 14 && parseInt(cs.fontWeight) >= 700) ? 3 : 4.5;
            if (ratio < need) lowContrast.push(el.tagName.toLowerCase() + " " + ratio.toFixed(1) + ":1 '" + node.textContent.trim().slice(0, 24) + "'");
          }
          return JSON.stringify({ overflow, offenders, broken, dead, lowContrast });
        })()`,
        returnByValue: true,
      });
      const r = JSON.parse(probe.result?.result?.value || "{}");
      if (r.overflow) findings.push(`[${w}px] horizontal overflow (${(r.offenders || []).join(", ") || "unknown element"})`);
      for (const b of (r.broken || []).slice(0, 3)) findings.push(`[${w}px] broken image: ${b}`);
      if (r.dead > 0) findings.push(`[${w}px] ${r.dead} dead link(s) (href="#" or empty)`);
      for (const c of (r.lowContrast || [])) findings.push(`[${w}px] low contrast text: ${c}`);
      if (shotsDir) {
        const shot = await S("Page.captureScreenshot", { format: "png" });
        if (shot.result?.data) writeFileSync(join(shotsDir, `shot-${w}.png`), Buffer.from(shot.result.data, "base64"));
      }
    }
    ws.close();
  } finally {
    await killChrome(proc);
  }
  if (findings.length === 0) {
    console.log(`browser gate: clean at ${widths.join("/")}px (no console errors, no overflow, no broken images, no dead links)`);
    process.exit(0);
  }
  console.log("browser gate findings:");
  for (const f of findings) console.log("  " + f);
  process.exit(2);
}

main().catch((e) => { console.error("browser_gate infra error:", e.message); process.exit(1); });
