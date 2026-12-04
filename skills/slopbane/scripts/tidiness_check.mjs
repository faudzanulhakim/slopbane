#!/usr/bin/env node
// Rendered tidiness audit: measures whether the painted page is neat,
// not whether the source looks tidy. Field lesson (2026-11-30): builds
// passed every source gate while the eye read them as messy - edges
// that do not line up, gaps off the 4px grid, rows of uneven height,
// content clipped or spilling past the viewport. Geometry comes from
// getBoundingClientRect in a real Chromium.
//
// Usage: node tidiness_check.mjs <url-or-file> [--widths 1440,390]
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
  const out = { leftClusters: 0, leftSamples: 0, gapOff: 0, gapTotal: 0, overflowX: [], rowSpread: [], rowAlign: [], clipped: [] };
  const visible = (el) => {
    const r = el.getBoundingClientRect();
    const cs = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && cs.visibility !== "hidden" && cs.display !== "none";
  };
  const label = (el) => el.tagName.toLowerCase() + (el.className && typeof el.className === "string" ? "." + el.className.split(" ")[0] : "");
  // 1. Left-edge clusters among wide layout blocks: a neat page reuses a
  // handful of left edges; a messy one invents a new edge per block.
  const blocks = [];
  for (const el of document.querySelectorAll("section, article, table, ul, ol, form, div[class], main, aside")) {
    if (!visible(el)) continue;
    const r = el.getBoundingClientRect();
    if (r.width >= 240 && r.height >= 24) blocks.push(el);
  }
  // Only top-level blocks count: nested padding legitimately indents,
  // but sibling-level blocks should share edges.
  const blockSet = new Set(blocks);
  const topBlocks = blocks.filter((el) => {
    let p = el.parentElement;
    while (p) { if (blockSet.has(p)) return false; p = p.parentElement; }
    return true;
  });
  const edges = [];
  for (const el of topBlocks) {
    const left = Math.round(el.getBoundingClientRect().left);
    if (!edges.some((e) => Math.abs(e - left) <= 2)) edges.push(left);
  }
  out.leftClusters = edges.length;
  out.leftSamples = topBlocks.length;
  // 2. Vertical gap rhythm between sibling blocks: gaps should land on
  // the 4px grid (within 1px for sub-pixel rounding).
  const parents = new Set(blocks.map((el) => el.parentElement).filter(Boolean));
  for (const p of parents) {
    const kids = [...p.children].filter((c) => visible(c));
    for (let i = 1; i < kids.length; i++) {
      const prev = kids[i - 1].getBoundingClientRect();
      const cur = kids[i].getBoundingClientRect();
      const gap = cur.top - prev.bottom;
      if (gap < 0 || gap > 200) continue;
      out.gapTotal++;
      const mod = ((gap % 4) + 4) % 4;
      if (mod > 1 && mod < 3) out.gapOff++;
    }
  }
  // 3. Horizontal overflow past the viewport. Elements clipped by an
  // overflow:hidden ancestor (marquee tracks, carousels) are intentional
  // and do not count - only unclipped spill is a finding.
  const vw = window.innerWidth;
  const clippedByAncestor = (el) => {
    let p = el.parentElement;
    while (p && p !== document.body) {
      const cs = getComputedStyle(p);
      if (cs.overflowX === "hidden" || cs.overflow === "hidden") return true;
      p = p.parentElement;
    }
    return false;
  };
  for (const el of document.querySelectorAll("body *")) {
    if (!visible(el)) continue;
    const r = el.getBoundingClientRect();
    if (r.right > vw + 1 && r.width > 40 && !clippedByAncestor(el)) {
      out.overflowX.push(label(el) + " right=" + Math.round(r.right) + " > viewport " + vw);
      if (out.overflowX.length >= 3) break;
    }
  }
  // 4. Row height spread: SIBLINGS sharing a top edge should share a
  // height. Grouping is per-parent - unrelated blocks that happen to
  // share a top across the page are not a row.
  const byTop = new Map();
  const parentIds = new Map();
  let parentSeq = 0;
  for (const el of blocks) {
    const r = el.getBoundingClientRect();
    if (!parentIds.has(el.parentElement)) parentIds.set(el.parentElement, parentSeq++);
    const key = parentIds.get(el.parentElement) + ":" + Math.round(r.top / 2) * 2;
    if (!byTop.has(key)) byTop.set(key, []);
    byTop.get(key).push({ el, h: r.height, w: r.width });
  }
  for (const [top, group] of byTop) {
    if (group.length < 3) continue;
    // Only equal-width siblings read as a card row; layout columns of
    // different widths legitimately differ in height.
    const ws = group.map((g) => g.w);
    if (Math.max(...ws) / Math.min(...ws) > 1.25) continue;
    const hs = group.map((g) => g.h);
    const max = Math.max(...hs), min = Math.min(...hs);
    if (max - min > 10 && (max - min) / max > 0.18) {
      out.rowSpread.push("row at top=" + top + ": heights " + hs.map((h) => Math.round(h)).join("/") + "px");
    }
    // 4b. Inside a card row, headings should share a baseline and CTAs
    // should share a bottom edge. Ragged inner alignment is what the
    // eye reads as messy even when the cards themselves line up; a
    // subgrid or a fixed card anatomy fixes it at the source.
    const headOffs = [], ctaOffs = [];
    for (const g of group) {
      const cardTop = g.el.getBoundingClientRect().top;
      const cardBottom = g.el.getBoundingClientRect().bottom;
      const head = g.el.querySelector("h1,h2,h3,h4,h5,h6");
      if (head && visible(head)) headOffs.push(head.getBoundingClientRect().top - cardTop);
      const ctas = [...g.el.querySelectorAll("a,button")].filter((c) => visible(c));
      if (ctas.length) ctaOffs.push(cardBottom - ctas[ctas.length - 1].getBoundingClientRect().bottom);
    }
    if (headOffs.length >= 3 && Math.max(...headOffs) - Math.min(...headOffs) > 4) {
      out.rowAlign.push("row at top=" + top + ": card headings off one baseline by " + Math.round(Math.max(...headOffs) - Math.min(...headOffs)) + "px");
    }
    if (ctaOffs.length >= 3 && Math.max(...ctaOffs) - Math.min(...ctaOffs) > 4) {
      out.rowAlign.push("row at top=" + top + ": card CTAs off one bottom edge by " + Math.round(Math.max(...ctaOffs) - Math.min(...ctaOffs)) + "px");
    }
  }
  // 5. Clipped content: scrollable content taller than its box, hidden.
  for (const el of document.querySelectorAll("div, section, article, li, td, p")) {
    if (!visible(el)) continue;
    const cs = getComputedStyle(el);
    if ((cs.overflowY === "hidden" || cs.overflow === "hidden") && el.scrollHeight > el.clientHeight + 4 && el.clientHeight > 0) {
      out.clipped.push(label(el) + " scrollHeight=" + el.scrollHeight + " clientHeight=" + el.clientHeight);
      if (out.clipped.length >= 3) break;
    }
  }
  // 6. Hero void: share of the first viewport covered by NO content
  // element (text, media, controls, cards). A large contiguous void
  // reads as an unfinished template hero even when every other
  // measurement is neat (field lesson: Saku r1 empty navy half).
  const vh = window.innerHeight;
  const contentRects = [];
  for (const el of document.querySelectorAll("h1,h2,h3,h4,h5,h6,p,a,button,img,input,select,textarea,li,td,th,svg,canvas,video,[class*=card],[class*=panel],[class*=phone]")) {
    if (!visible(el)) continue;
    const r = el.getBoundingClientRect();
    if (r.bottom < 0 || r.top > vh) continue;
    contentRects.push(r);
  }
  const cell = 60;
  let total = 0, covered = 0;
  const quad = [0, 0, 0, 0], quadTotal = [0, 0, 0, 0];
  for (let y = cell / 2; y < vh; y += cell) {
    for (let x = cell / 2; x < vw; x += cell) {
      total++;
      const q = (y < vh / 2 ? 0 : 2) + (x < vw / 2 ? 0 : 1);
      quadTotal[q]++;
      if (contentRects.some((r) => x >= r.left && x <= r.right && y >= r.top && y <= r.bottom)) {
        covered++;
        quad[q]++;
      }
    }
  }
  out.voidRatio = total ? 1 - covered / total : 0;
  out.quadMin = Math.min(...quad.map((c, i) => (quadTotal[i] ? c / quadTotal[i] : 1)));
  return out;
})()`;

async function main() {
  const args = process.argv.slice(2);
  const target = args.find((a) => !a.startsWith("--"));
  const widthsIdx = args.indexOf("--widths");
  const widths = widthsIdx >= 0 ? args[widthsIdx + 1].split(",").map(Number) : [1440, 390];
  if (!target) { console.error("usage: tidiness_check.mjs <url-or-file> [--widths a,b]"); process.exit(1); }
  const url = target.startsWith("http") || target.startsWith("file://") ? target : "file://" + (target.startsWith("/") ? target : join(process.cwd(), target));
  const chrome = findChrome();
  if (!chrome) {
    console.error("tidiness_check: no Chromium found. Install: npx @puppeteer/browsers install chrome-headless-shell, or set CHROME_BIN.");
    process.exit(1);
  }
  const port = 9342;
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
      if (v.leftClusters > 4) {
        findings.push(`[${w}px] left edges: ${v.leftClusters} distinct alignment edges across ${v.leftSamples} top-level blocks (a neat page reuses a handful; >4 reads messy)`);
      }
      if (v.gapTotal >= 6 && v.gapOff / v.gapTotal > 0.35) {
        findings.push(`[${w}px] gap rhythm: ${v.gapOff}/${v.gapTotal} sibling gaps off the 4px grid (snap spacing to the grid)`);
      }
      for (const s of v.overflowX) findings.push(`[${w}px] horizontal overflow: ${s}`);
      for (const s of v.rowSpread.slice(0, 3)) findings.push(`[${w}px] uneven row heights: ${s}`);
      for (const s of (v.rowAlign || []).slice(0, 3)) findings.push(`[${w}px] ragged card alignment: ${s}`);
      if (v.clipped.length >= 2) {
        for (const s of v.clipped) findings.push(`[${w}px] clipped content: ${s}`);
      }
      if (w >= 1000 && typeof v.voidRatio === "number" && v.voidRatio > 0.80) {
        findings.push(`[${w}px] hero void: ${Math.round(v.voidRatio * 100)}% of the first viewport is empty of content (an unfinished-template tell; fill it with the product object or shrink the hero)`);
      }
      if (w >= 1000 && typeof v.quadMin === "number" && v.quadMin < 0.03 && v.voidRatio > 0.55) {
        findings.push(`[${w}px] hero void quadrant: one viewport quadrant is under 3% covered while overall void is ${Math.round(v.voidRatio * 100)}% (dead corner in the hero)`);
      }
    }
    ws.close();
  } finally {
    await killChrome(proc);
  }
  if (findings.length) {
    console.log(`tidiness check: ${findings.length} finding(s)`);
    for (const f of findings) console.log("  " + f);
    process.exit(2);
  }
  console.log(`tidiness check: clean at ${widths.join("/")}px (edges aligned, gaps on grid, no overflow, even rows)`);
}

main().catch((e) => { console.error("tidiness_check infra error:", e.message); process.exit(1); });
