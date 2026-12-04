#!/usr/bin/env node
// Rendered-truth check: measures the painted page, not the source.
// Catches defects only visible after layout: widow lines (a paragraph
// whose last line holds one word), unbalanced headings, heading rhythm
// (space above <= space below), over-long rendered lines, and a first
// viewport with no visible action. Geometry comes from Range rects in
// a real Chromium, so line breaks are the browser's own.
//
// Usage: node render_check.mjs <url-or-file> [--widths 1440,390]
// Exit 0 clean, 2 findings, 1 infra error (no Chromium found).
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
  const out = { stragglers: [], unbalanced: [], longLines: [], rhythmBad: 0, rhythmTotal: 0, firstViewportActions: 0 };
  const visible = (el) => {
    const r = el.getBoundingClientRect();
    const cs = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && cs.visibility !== "hidden" && cs.display !== "none";
  };
  const linesOf = (el) => {
    // Group the element's words into rendered lines by their rect tops.
    const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    const words = [];
    let node;
    while ((node = walker.nextNode())) {
      const text = node.textContent;
      let i = 0;
      for (const m of text.matchAll(/\\S+/g)) {
        const range = document.createRange();
        range.setStart(node, m.index);
        range.setEnd(node, m.index + m[0].length);
        const rects = range.getClientRects();
        if (rects.length) words.push({ word: m[0], top: Math.round(rects[0].top), width: rects[0].width, left: rects[0].left, right: rects[0].right });
        i++;
      }
    }
    const lines = [];
    for (const w of words) {
      const line = lines.find((l) => Math.abs(l.top - w.top) < 3);
      if (line) { line.words.push(w); line.right = Math.max(line.right, w.right); line.left = Math.min(line.left, w.left); }
      else lines.push({ top: w.top, words: [w], left: w.left, right: w.right });
    }
    return lines.sort((a, b) => a.top - b.top);
  };
  const label = (el) => el.tagName.toLowerCase() + (el.className && typeof el.className === "string" ? "." + el.className.split(" ")[0] : "");
  for (const p of document.querySelectorAll("p")) {
    if (!visible(p) || p.textContent.trim().length < 40) continue;
    const lines = linesOf(p);
    if (lines.length >= 3 && lines[lines.length - 1].words.length === 1) {
      out.stragglers.push(label(p) + ": last line is the single word '" + lines[lines.length - 1].words[0].word + "'");
    }
    for (const l of lines) {
      const chars = l.words.reduce((n, w) => n + w.word.length + 1, 0);
      if (chars > 85) { out.longLines.push(label(p) + ": rendered line of " + chars + " chars"); break; }
    }
  }
  for (const h of document.querySelectorAll("h1,h2,h3")) {
    if (!visible(h) || h.textContent.trim().length < 12) continue;
    const lines = linesOf(h);
    if (lines.length >= 2) {
      const widths = lines.map((l) => l.right - l.left);
      const widest = Math.max(...widths);
      const last = widths[widths.length - 1];
      if (widest > 0 && last / widest < 0.35) {
        out.unbalanced.push(label(h) + ": last line is " + Math.round(100 * last / widest) + "% of the widest line");
      }
    }
    const cs = getComputedStyle(h);
    const above = parseFloat(cs.marginTop) || 0;
    const below = parseFloat(cs.marginBottom) || 0;
    if (above + below > 0) {
      out.rhythmTotal++;
      if (above <= below) out.rhythmBad++;
    }
  }
  const vh = window.innerHeight;
  for (const el of document.querySelectorAll("a,button")) {
    const r = el.getBoundingClientRect();
    if (r.top >= 0 && r.top < vh && r.width > 0 && visible(el)) out.firstViewportActions++;
  }
  return out;
})()`;

async function main() {
  const args = process.argv.slice(2);
  const target = args.find((a) => !a.startsWith("--"));
  const widthsIdx = args.indexOf("--widths");
  const widths = widthsIdx >= 0 ? args[widthsIdx + 1].split(",").map(Number) : [1440, 390];
  if (!target) { console.error("usage: render_check.mjs <url-or-file> [--widths a,b]"); process.exit(1); }
  const url = target.startsWith("http") || target.startsWith("file://") ? target : "file://" + (target.startsWith("/") ? target : join(process.cwd(), target));
  const chrome = findChrome();
  if (!chrome) {
    console.error("render_check: no Chromium found. Install: npx @puppeteer/browsers install chrome-headless-shell, or set CHROME_BIN.");
    process.exit(1);
  }
  const port = 9341;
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
    for (const w of widths) {
      await S("Emulation.setDeviceMetricsOverride", { width: w, height: 900, deviceScaleFactor: 1, mobile: w < 500 });
      await S("Page.navigate", { url });
      await sleep(1600);
      const r = await S("Runtime.evaluate", { expression: PROBE, returnByValue: true });
      const v = r.result?.result?.value;
      if (!v) { findings.push(`[${w}px] probe returned nothing (page may have failed to load)`); continue; }
      for (const s of v.stragglers.slice(0, 4)) findings.push(`[${w}px] widow line: ${s}`);
      for (const s of v.unbalanced.slice(0, 4)) findings.push(`[${w}px] unbalanced heading: ${s}`);
      for (const s of v.longLines.slice(0, 4)) findings.push(`[${w}px] line too long: ${s}`);
      if (v.rhythmTotal >= 3 && v.rhythmBad / v.rhythmTotal > 0.6) {
        findings.push(`[${w}px] heading rhythm: space above <= space below on ${v.rhythmBad}/${v.rhythmTotal} headings (headings should sit closer to their own text)`);
      }
      if (w >= 1000 && v.firstViewportActions === 0) {
        findings.push(`[${w}px] first viewport has no visible link or button (the primary action is below the fold)`);
      }
    }
    ws.close();
  } finally {
    await killChrome(proc);
  }
  if (findings.length) {
    console.log(`render check: ${findings.length} finding(s)`);
    for (const f of findings) console.log("  " + f);
    process.exit(2);
  }
  console.log(`render check: clean at ${widths.join("/")}px (no widow lines, balanced headings, rhythm ok, action above the fold)`);
}

main().catch((e) => { console.error("render_check infra error:", e.message); process.exit(1); });
