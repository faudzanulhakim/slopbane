#!/usr/bin/env node
// Rendered-truth check: measures the painted page, not the source.
// Catches defects only visible after layout: widow lines (a paragraph
// whose last line holds one word), unbalanced headings, heading rhythm
// (space above <= space below), over-long rendered lines, text whose
// measured contrast against its effective background falls below the
// WCAG AA bar (computed color + background, not authored CSS), a block
// box that draws its own background or border but gives its direct
// text less than 4px of breathing room, and a first viewport with no
// visible action. Geometry comes from Range rects in a real Chromium, so line breaks are the browser's own.
//
// Contrast calibration (deliberate, see the probe): a text element
// fails only when its ratio is below the bar against EVERY background
// it sits on. On a gradient, part of the text may sit on a dark
// enough stop - condemning that repeats the error of condemning a
// deliberate cream background or a distinctive font. A gradient the
// text is unreadable across in full, a solid too-pale background, or
// a translucent colour over a light ground all still fail.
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
  const out = { stragglers: [], unbalanced: [], longLines: [], rhythmBad: 0, rhythmTotal: 0, firstViewportActions: 0, lowContrast: [], lowContrastTotal: 0, cramped: [] };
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
  // --- computed contrast (WCAG 2.1 AA 1.4.3) ---------------------------------
  // Measured from the rendered page: computed color against the
  // effective background - ancestor background-colors composited for
  // translucency, linear-gradient stops as candidate backgrounds.
  // A photo, radial/conic gradient, or multi-layer background-image
  // cannot be reduced to a colour, so that text is skipped rather
  // than guessed at: an unmeasurable background is never a finding.
  const parseRGB = (s) => {
    const m = s && s.match(/rgba?\\(([^)]+)\\)/);
    if (!m) return null;
    const p = m[1].split(",").map((x) => parseFloat(x));
    if (p.length < 3 || p.some((v) => isNaN(v))) return null;
    return { r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1 };
  };
  const parseHex = (s) => {
    const m = s && s.match(/^#([0-9a-f]{3}|[0-9a-f]{6})$/i);
    if (!m) return null;
    let h = m[1];
    if (h.length === 3) h = h.split("").map((c) => c + c).join("");
    return { r: parseInt(h.slice(0, 2), 16), g: parseInt(h.slice(2, 4), 16), b: parseInt(h.slice(4, 6), 16), a: 1 };
  };
  const parseColor = (s) => parseRGB(s) || parseHex(s);
  const lin = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
  const luminance = (c) => 0.2126 * lin(c.r) + 0.7152 * lin(c.g) + 0.0722 * lin(c.b);
  const over = (fg, bg) => {
    const a = fg.a + bg.a * (1 - fg.a);
    if (a <= 0) return { r: 0, g: 0, b: 0, a: 0 };
    return {
      r: (fg.r * fg.a + bg.r * bg.a * (1 - fg.a)) / a,
      g: (fg.g * fg.a + bg.g * bg.a * (1 - fg.a)) / a,
      b: (fg.b * fg.a + bg.b * bg.a * (1 - fg.a)) / a,
      a: a,
    };
  };
  const contrastRatio = (a, b) => {
    const la = luminance(a), lb = luminance(b);
    return (Math.max(la, lb) + 0.05) / (Math.min(la, lb) + 0.05);
  };
  const gradientStops = (img) => {
    if (!img || img === "none" || img.indexOf("linear-gradient(") !== 0) return null;
    const colors = [];
    const re = /rgba?\\([^)]+\\)|#[0-9a-f]{3,6}\\b/gi;
    let m;
    while ((m = re.exec(img))) {
      const c = parseColor(m[0]);
      if (!c) return null;
      colors.push(c);
    }
    return colors.length ? colors : null;
  };
  const bgCandidates = (el) => {
    let node = el;
    let overlay = null;
    while (node && node !== document.documentElement) {
      const cs = getComputedStyle(node);
      const img = cs.backgroundImage;
      if (img && img !== "none") {
        const stops = gradientStops(img);
        if (!stops) return null;
        if (stops.some((s) => s.a < 1)) return null;
        let cands = stops.map((s) => ({ r: s.r, g: s.g, b: s.b, a: 1 }));
        if (overlay) cands = cands.map((c) => over(overlay, c));
        return cands;
      }
      const bg = parseColor(cs.backgroundColor);
      if (bg) {
        if (bg.a >= 1) {
          let cands = [{ r: bg.r, g: bg.g, b: bg.b, a: 1 }];
          if (overlay) cands = cands.map((c) => over(overlay, c));
          return cands;
        }
        if (bg.a > 0) overlay = overlay ? over(bg, overlay) : bg;
      }
      node = node.parentElement;
    }
    let cands = [{ r: 255, g: 255, b: 255, a: 1 }];
    if (overlay) cands = cands.map((c) => over(overlay, c));
    return cands;
  };
  const rgbStr = (c) => "rgb(" + Math.round(c.r) + ", " + Math.round(c.g) + ", " + Math.round(c.b) + ")";
  const textEls = new Set();
  if (document.body) {
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    let tn;
    while ((tn = walker.nextNode())) {
      if (!tn.textContent || !tn.textContent.trim()) continue;
      if (tn.parentElement) textEls.add(tn.parentElement);
    }
  }
  const seenContrast = new Set();
  for (const el of textEls) {
    if (el.closest("svg,script,style,noscript,template")) continue;
    const r = el.getBoundingClientRect();
    if (r.width <= 1 || r.height <= 1 || r.right <= 0 || r.left >= window.innerWidth || r.bottom <= 0) continue;
    const cs = getComputedStyle(el);
    if (cs.display === "none" || cs.visibility === "hidden") continue;
    let op = 1, n = el;
    while (n && n !== document.documentElement) {
      op *= parseFloat(getComputedStyle(n).opacity);
      if (!(op > 0)) break;
      n = n.parentElement;
    }
    if (!(op > 0)) continue;
    const fg = parseColor(cs.color);
    if (!fg || fg.a <= 0) continue;
    const size = parseFloat(cs.fontSize) || 16;
    const weight = parseInt(cs.fontWeight, 10) || 400;
    const large = size >= 24 || (size >= 18.66 && weight >= 700);
    const bar = large ? 3 : 4.5;
    const cands = bgCandidates(el);
    if (!cands) continue;
    const fgEff = { r: fg.r, g: fg.g, b: fg.b, a: fg.a * op };
    let worst = Infinity, best = -Infinity, worstBg = null;
    for (const bg of cands) {
      const ratio = contrastRatio(over(fgEff, bg), bg);
      if (ratio < worst) { worst = ratio; worstBg = bg; }
      if (ratio > best) best = ratio;
    }
    if (best < bar) {
      out.lowContrastTotal++;
      const key = cs.color + "|" + rgbStr(worstBg) + "|" + worst.toFixed(1);
      if (seenContrast.has(key)) continue;
      seenContrast.add(key);
      out.lowContrast.push(label(el) + " " + Math.round(size) + "px" + (large ? " large" : "") + ": " + worst.toFixed(1) + ":1 (needs " + bar + ":1) - " + cs.color + " on " + rgbStr(worstBg));
    }
  }
  // --- cramped padding ------------------------------------------------------
  // A block-level box that draws its own background or border but gives
  // its direct text less than 4px of breathing room on some side: the
  // text touches the box edge. Direct text only - text inside a nested
  // padded wrapper, or centred by flex, does not count, so a header
  // whose inner wrapper carries the padding never fires. A pill or a
  // button (inline-block, 4px+ padding) is not a block box either.
  const hasDirectText = (el) => {
    for (const n of el.childNodes) if (n.nodeType === 3 && n.textContent.trim()) return true;
    return false;
  };
  for (const el of document.querySelectorAll("body *")) {
    if (!visible(el) || !hasDirectText(el)) continue;
    const cs = getComputedStyle(el);
    const disp = cs.display;
    const blockish = disp === "block" || disp === "flex" || disp === "grid" || disp === "table" || disp === "table-cell" || disp === "list-item" || disp === "flow-root";
    if (!blockish) continue;
    const bgc = parseColor(cs.backgroundColor);
    const hasBg = (bgc && bgc.a > 0) || cs.backgroundImage !== "none";
    const bw = parseFloat(cs.borderTopWidth) || 0;
    const bc = parseColor(cs.borderTopColor);
    const hasBorder = bw >= 1 && bc && bc.a > 0;
    if (!hasBg && !hasBorder) continue;
    const pads = [parseFloat(cs.paddingTop) || 0, parseFloat(cs.paddingRight) || 0, parseFloat(cs.paddingBottom) || 0, parseFloat(cs.paddingLeft) || 0];
    const minPad = Math.min(pads[0], pads[1], pads[2], pads[3]);
    if (minPad < 4) out.cramped.push(label(el) + ": text touches the box edge (min padding " + minPad + "px)");
  }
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
      for (const s of v.lowContrast.slice(0, 4)) findings.push(`[${w}px] low contrast: ${s}`);
      if (v.lowContrastTotal > v.lowContrast.length) findings.push(`[${w}px] low contrast: ... and ${v.lowContrastTotal - v.lowContrast.length} more text element(s) below the bar`);
      for (const s of v.cramped.slice(0, 4)) findings.push(`[${w}px] cramped padding: ${s}`);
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
  console.log(`render check: clean at ${widths.join("/")}px (no widow lines, balanced headings, rhythm ok, action above the fold, contrast ok, padding ok)`);
}

main().catch((e) => { console.error("render_check infra error:", e.message); process.exit(1); });
