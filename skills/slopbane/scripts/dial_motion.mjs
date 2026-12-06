#!/usr/bin/env node
// dial_motion.mjs - motion probe for the liveliness dials.
//
// Counts, on the RENDERED page, how much motion the build actually
// ships: elements with transitions, elements with animations, and
// scroll-driven motion (animation-timeline: scroll()/view() or
// background-attachment: fixed). The dial checker compares these
// counts against the MOTION dial declared in DESIGN.md: a page
// declared MOTION 1 (hover only) that ships parallax fails, a page
// declared MOTION 3 (choreography) that ships nothing fails.
//
// What is NOT measured (documented, not guessed): parallax/pin
// driven by JS scroll listeners - computed style cannot see them,
// so a page whose motion lives only in JS scores the same as a
// static page here. liveness_check.mjs is NOT reused: its motion
// count mixes hover transitions with animations and never separates
// scroll-driven motion.
//
// Since 2026-12-06 (dials as counterweight): the probe also returns
// pins (position: sticky), snapContainers (scroll-snap-type set),
// animationNames (distinct animation-name values, not element count),
// scrollLinked (scrollDriven + pins + snapContainers, reported only),
// and a per-section layout summary (display, padding, width, bg,
// hasConstrainedChild) for the RHYTHM spacing/layout signals.
// Sticky is deliberately NOT scrollDriven: a sticky header alone is
// not choreography.
//
// Usage: node dial_motion.mjs <file.html> [--out motion.json] [--port N]
// Exit 0 = probe ok (JSON on stdout), 1 = infra error. Chrome via
// chrome_spawn.mjs (whole process group killed on exit/timeout).
import { spawnChrome, killChrome, installChromeCleanup } from "./chrome_spawn.mjs";
import { existsSync, readdirSync, writeFileSync } from "node:fs";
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

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const file = process.argv[2];
const outIdx = process.argv.indexOf("--out");
const out = outIdx >= 0 ? process.argv[outIdx + 1] : "";
const portArg = process.argv.indexOf("--port");
const PORT = portArg > 0 ? Number(process.argv[portArg + 1]) || 9347 : 9347;
if (!file || !existsSync(file)) { console.error("usage: dial_motion.mjs <file.html> [--out motion.json]"); process.exit(1); }
const chrome = findChrome();
if (!chrome) { console.error("dial_motion: no chromium found (set CHROME_BIN)"); process.exit(1); }

const proc = spawnChrome(chrome, ["--headless", "--no-sandbox", "--disable-gpu",
  `--remote-debugging-port=${PORT}`, "--window-size=1440,900", "about:blank"]);
installChromeCleanup(proc);

const PROBE = `(() => {
  if (!document.body) return null;
  const els = [...document.querySelectorAll('*')].slice(0, 400);
  let animated = 0, transitions = 0, animations = 0, scrollDriven = 0;
  let pins = 0, snapContainers = 0;
  const names = new Set();
  for (const e of els) {
    const cs = getComputedStyle(e);
    const hasT = cs.transitionDuration !== '0s';
    const hasA = cs.animationName !== 'none';
    if (hasT) transitions++;
    if (hasA) { animations++; for (const n of cs.animationName.split(',')) { const t = n.trim(); if (t && t !== 'none') names.add(t); } }
    if (hasT || hasA) animated++;
    const tl = (cs.animationTimeline || '').toLowerCase();
    if (tl.includes('scroll') || tl.includes('view') || cs.backgroundAttachment === 'fixed') scrollDriven++;
    // A sticky position is the visible form of pinning: counted in
    // pins, NOT in scrollDriven - a sticky header alone is not
    // choreography, and letting it rescue the MOTION 3 FAIL bar
    // would weaken the bar (design 2026-12-06 section 3.2).
    if (cs.position === 'sticky') pins++;
    if (cs.scrollSnapType !== 'none') snapContainers++;
  }
  // Per-section layout summary (cap 20): the RHYTHM dial reads
  // spacing/layout variety from here, not from the styles inventory.
  // width is px at the probe viewport; hasConstrainedChild is true
  // when some descendant carries a max-width narrower than the
  // section itself (the breakout signal for full-bleed).
  const vw = window.innerWidth;
  const sections = [...document.querySelectorAll('section')].slice(0, 20).map((s) => {
    const cs = getComputedStyle(s);
    const w = s.getBoundingClientRect().width;
    let constrained = false;
    const kids = s.querySelectorAll('*');
    for (let i = 0; i < Math.min(kids.length, 100) && !constrained; i++) {
      const mw = getComputedStyle(kids[i]).maxWidth;
      if (mw && mw !== 'none') {
        const px = parseFloat(mw);
        if (!Number.isNaN(px) && px < w) constrained = true;
      }
    }
    return { display: cs.display, paddingTop: cs.paddingTop, paddingBottom: cs.paddingBottom,
             width: Math.round(w), bg: cs.backgroundColor, hasConstrainedChild: constrained };
  });
  const scrollLinked = scrollDriven + pins + snapContainers;
  return { animated, transitions, animations, scrollDriven, elements: els.length,
           pins, snapContainers, animationNames: names.size, scrollLinked,
           viewportWidth: vw, sections };
})()`;

try {
  let targets = null;
  for (let i = 0; i < 40; i++) {
    try { targets = await (await fetch(`http://127.0.0.1:${PORT}/json`)).json(); break; } catch { await sleep(250); }
  }
  if (!targets) throw new Error("chrome did not start");
  const page = targets.find((t) => t.type === "page");
  const ws = new WebSocket(page.webSocketDebuggerUrl);
  await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
  let id = 0;
  const pending = new Map();
  ws.onmessage = (m) => {
    const msg = JSON.parse(m.data);
    if (msg.id && pending.has(msg.id)) { pending.get(msg.id)(msg); pending.delete(msg.id); }
  };
  const send = (method, params = {}) => new Promise((res) => {
    const mid = ++id;
    pending.set(mid, res);
    ws.send(JSON.stringify({ id: mid, method, params }));
  });
  await send("Page.enable");
  await send("Runtime.enable");
  await send("Page.navigate", { url: "file://" + (file.startsWith("/") ? file : join(process.cwd(), file)) });
  let body = false;
  for (let i = 0; i < 40; i++) {
    const r = await send("Runtime.evaluate", { expression: "!!document.body", returnByValue: true });
    if (r.result?.result?.value) { body = true; break; }
    await sleep(250);
  }
  if (!body) throw new Error("page never produced a body (blocked script or failed load?)");
  await sleep(800);
  const evaluate = async (expr) => {
    const r = await send("Runtime.evaluate", { expression: expr, returnByValue: true });
    return r.result?.result?.value;
  };
  const probe = await evaluate(PROBE);
  if (!probe) throw new Error("motion probe returned nothing");
  let reducedHonored = "n/a";
  if (probe.animated > 0) {
    await send("Emulation.setEmulatedMedia", { features: [{ name: "prefers-reduced-motion", value: "reduce" }] });
    await sleep(300);
    const after = await evaluate(PROBE);
    reducedHonored = after && after.animated < probe.animated ? "yes" : "no";
    await send("Emulation.setEmulatedMedia", { features: [] });
  }
  const result = { ...probe, reducedHonored };
  const text = JSON.stringify(result);
  if (out) writeFileSync(out, text + "\n");
  console.log(text);
  ws.close();
} catch (e) {
  console.error(`dial_motion infra error: ${e.message}`);
  process.exit(1);
} finally {
  await killChrome(proc);
}
