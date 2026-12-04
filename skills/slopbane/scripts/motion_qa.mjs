#!/usr/bin/env node
// Motion and performance QA on the RENDERED page under CPU throttling:
// screenshots are blind to time, so this scrolls the page at 4x CPU
// throttle and measures what a mid-range phone would feel - long tasks
// on the main thread, frame rate while scrolling, console errors, and
// media that starts playing sound without a gesture. A page can pass
// every static gate and still jank; this is the gate that feels it.
//
// Usage: node motion_qa.mjs <file.html> [--port N] [--throttle 4]
// Exit 0 = smooth, 2 = findings, 1 = infra error. Stdlib + CDP only.
// Thresholds are deliberately conservative: headless software rendering
// inflates frame cost, so only clearly bad numbers count as findings.
import { spawnChrome, killChrome, installChromeCleanup } from "./chrome_spawn.mjs";
import { existsSync, readdirSync } from "node:fs";
import { join } from "node:path";
import { homedir } from "node:os";

function findChrome() {
  if (process.env.CHROME_BIN && existsSync(process.env.CHROME_BIN)) return process.env.CHROME_BIN;
  const roots = [join(homedir(), "workspace/tools/browsers"), join(homedir(), ".cache/ms-playwright"), join(homedir(), ".cache/puppeteer")];
  const walk = (d, depth) => {
    if (depth > 6 || !existsSync(d)) return null;
    for (const e of readdirSync(d, { withFileTypes: true })) {
      const p = join(d, e.name);
      if (e.isFile() && (e.name === "chrome-headless-shell" || e.name === "chrome" || e.name === "headless_shell")) return p;
      if (e.isDirectory()) { const r = walk(p, depth + 1); if (r) return r; }
    }
    return null;
  };
  for (const r of roots) { const hit = walk(r, 0); if (hit) return hit; }
  return null;
}

const file = process.argv[2];
const portArg = process.argv.indexOf("--port");
const PORT = portArg > 0 ? Number(process.argv[portArg + 1]) : 9346;
const thrArg = process.argv.indexOf("--throttle");
const THROTTLE = thrArg > 0 ? Number(process.argv[thrArg + 1]) : 4;
if (!file || !existsSync(file)) { console.error("usage: motion_qa.mjs <file.html>"); process.exit(1); }
const chrome = findChrome();
if (!chrome) { console.error("motion qa: no chromium found (set CHROME_BIN)"); process.exit(1); }

const proc = spawnChrome(chrome, ["--headless", "--no-sandbox", "--disable-gpu",
  `--remote-debugging-port=${PORT}`, "--window-size=1440,900", "about:blank"]);
installChromeCleanup(proc);

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
async function cdp(ws, method, params = {}, idRef) {
  const id = ++idRef.n;
  ws.send(JSON.stringify({ id, method, params }));
  return new Promise((resolve) => {
    const on = (ev) => { const m = JSON.parse(ev.data); if (m.id === id) { ws.removeEventListener("message", on); resolve(m.result || {}); } };
    ws.addEventListener("message", on);
  });
}

try {
  let targets = null;
  for (let i = 0; i < 40; i++) {
    try { targets = await (await fetch(`http://127.0.0.1:${PORT}/json`)).json(); break; } catch { await sleep(250); }
  }
  if (!targets) throw new Error("chrome did not start");
  const page = targets.find((t) => t.type === "page");
  const ws = new WebSocket(page.webSocketDebuggerUrl);
  await new Promise((r) => ws.addEventListener("open", r, { once: true }));
  const idRef = { n: 0 };

  const consoleErrors = [];
  ws.addEventListener("message", (ev) => {
    const m = JSON.parse(ev.data);
    if (m.method === "Runtime.consoleAPICalled" && m.params && m.params.type === "error") {
      const text = (m.params.args || []).map((a) => a.value || a.description || "").join(" ");
      consoleErrors.push(text.slice(0, 160));
    }
    if (m.method === "Runtime.exceptionThrown" && m.params) {
      const d = m.params.exceptionDetails || {};
      consoleErrors.push(String(d.text || (d.exception && d.exception.description) || "exception").slice(0, 160));
    }
  });

  await cdp(ws, "Page.enable", {}, idRef);
  await cdp(ws, "Runtime.enable", {}, idRef);
  await cdp(ws, "Emulation.setCPUThrottlingRate", { rate: THROTTLE }, idRef);
  await cdp(ws, "Page.navigate", { url: "file://" + (file.startsWith("/") ? file : join(process.cwd(), file)) }, idRef);
  await sleep(2500);

  const evaluate = async (expr) => {
    const r = await cdp(ws, "Runtime.evaluate", { expression: expr, returnByValue: true }, idRef);
    return r.result ? r.result.value : undefined;
  };

  // Install long-task observer + frame counter, then scroll the page
  // top to bottom over ~2.5s while frames are counted. Load-phase
  // long tasks are recorded separately: first paint on a throttled
  // headless browser is not the page's scroll behavior, and counting
  // it would flag every page that parses a script.
  await evaluate(`(() => {
    window.__longtasks = [];
    try {
      new PerformanceObserver((list) => {
        for (const e of list.getEntries()) window.__longtasks.push(Math.round(e.duration));
      }).observe({ type: 'longtask', buffered: true });
    } catch (e) { window.__longtasks = null; }
    window.__frames = 0;
    window.__frameStart = performance.now();
    const tick = () => { window.__frames++; requestAnimationFrame(tick); };
    requestAnimationFrame(tick);
    return true;
  })()`);
  await sleep(600);
  const loadMark = await evaluate(`window.__longtasks ? window.__longtasks.length : 0`);

  const scrollHeight = await evaluate(`Math.max(document.body.scrollHeight, document.documentElement.scrollHeight)`);
  const steps = 12;
  for (let i = 1; i <= steps; i++) {
    await evaluate(`window.scrollTo(0, ${Math.round((scrollHeight * i) / steps)})`);
    await sleep(200);
  }
  await sleep(400);

  const perf = await evaluate(`(() => {
    const secs = (performance.now() - window.__frameStart) / 1000;
    const scrollTasks = window.__longtasks ? window.__longtasks.slice(${loadMark}) : null;
    return {
      fps: secs > 0 ? Math.round(window.__frames / secs) : 0,
      longtasks: scrollTasks,
      maxLong: scrollTasks && scrollTasks.length ? Math.max(...scrollTasks) : 0,
    };
  })()`);

  // Media that can start sound without a gesture: autoplay attribute
  // and not muted (headless blocks actual playback, the attribute is
  // the intent and the tell).
  const media = await evaluate(`(() => {
    const els = [...document.querySelectorAll('audio, video')];
    const loud = els.filter(e => e.hasAttribute('autoplay') && !e.muted && !e.hasAttribute('muted'));
    const playing = els.filter(e => !e.paused && !e.muted && e.volume > 0);
    return { total: els.length, loud: loud.length, playing: playing.length };
  })()`);

  await cdp(ws, "Emulation.setCPUThrottlingRate", { rate: 1 }, idRef);

  const findings = [];
  if (consoleErrors.length) findings.push(`console: ${consoleErrors.length} error(s) during load+scroll, first: ${consoleErrors[0]}`);
  const ctxErr = consoleErrors.filter((e) => /WebGL|Context Lost|Too many active/i.test(e));
  if (ctxErr.length) findings.push(`webgl: context error in console: ${ctxErr[0].slice(0, 80)}`);
  if (media.loud > 0 || media.playing > 0) findings.push(`audio: ${media.loud + media.playing} media element(s) can start sound without a gesture`);
  if (perf.longtasks !== null && perf.maxLong > 300) findings.push(`longtask: main thread blocked ${perf.maxLong}ms under ${THROTTLE}x CPU throttle (scroll handlers and animation loops must stay under a frame budget)`);
  if (perf.fps > 0 && perf.fps < 15) findings.push(`fps: ${perf.fps} frames/sec while scrolling under ${THROTTLE}x CPU throttle (motion costs more than the device can pay)`);

  if (findings.length) {
    console.log(`motion qa: ${findings.length} finding(s)`);
    for (const f of findings) console.log(`  - ${f}`);
    process.exit(2);
  }
  console.log(`motion qa: smooth (fps ${perf.fps} @${THROTTLE}x throttle, max long task ${perf.maxLong}ms, console errors 0, media ${media.total} gesture-gated)`);
  process.exit(0);
} catch (e) {
  console.error(`motion qa infra error: ${e.message}`);
  process.exit(1);
} finally {
  await killChrome(proc);
}
