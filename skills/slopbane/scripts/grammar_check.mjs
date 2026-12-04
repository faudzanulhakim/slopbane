#!/usr/bin/env node
// Layout grammar from the rendered box tree: classify the page's
// top-level blocks (hero, grid, cards, table, band, form...) from
// real geometry, then Dice-compare the sequence against the slop
// exemplar corpus rendered in the same browser. Token skeletons can
// be renamed away; geometry cannot.
//
// Usage: node grammar_check.mjs <file.html> [--threshold 0.7]
// Exit 0 distinct, 2 template grammar, 1 infra error.
import { spawnChrome, killChrome, installChromeCleanup } from "./chrome_spawn.mjs";
import { existsSync, readdirSync } from "node:fs";
import { join, dirname } from "node:path";
import { homedir } from "node:os";
import { fileURLToPath } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const EXAMPLES = join(HERE, "..", "examples");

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
const thArg = process.argv.indexOf("--threshold");
const THRESHOLD = thArg > 0 ? Number(process.argv[thArg + 1]) : 0.7;
if (!file || !existsSync(file)) { console.error("usage: grammar_check.mjs <file.html>"); process.exit(1); }
const chrome = findChrome();
if (!chrome) { console.error("grammar check: no chromium found (set CHROME_BIN)"); process.exit(1); }

const PORT = 9346;
const proc = spawnChrome(chrome, ["--headless", "--no-sandbox", "--disable-gpu",
  `--remote-debugging-port=${PORT}`, "--window-size=1440,900", "about:blank"]);
installChromeCleanup(proc);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function main() {
  let targets = null;
  for (let i = 0; i < 40; i++) {
    try { targets = await (await fetch(`http://127.0.0.1:${PORT}/json`)).json(); break; } catch { await sleep(250); }
  }
  if (!targets) throw new Error("chrome did not start");
  const page = targets.find((t) => t.type === "page");
  const ws = new WebSocket(page.webSocketDebuggerUrl);
  await new Promise((r) => ws.addEventListener("open", r, { once: true }));
  let n = 0;
  const cdp = (method, params = {}) => new Promise((resolve) => {
    const id = ++n;
    const on = (ev) => { const m = JSON.parse(ev.data); if (m.id === id) { ws.removeEventListener("message", on); resolve(m.result || {}); } };
    ws.addEventListener("message", on);
    ws.send(JSON.stringify({ id, method, params }));
  });
  await cdp("Page.enable");
  await cdp("Runtime.enable");

  const grammarOf = async (path) => {
    await cdp("Page.navigate", { url: "file://" + (path.startsWith("/") ? path : join(process.cwd(), path)) });
    // A page with a slow render-blocking script in <head> has no body
    // yet while the parser stalls there (vibe-sample.html loads the
    // Tailwind CDN in <head>); wait for one before probing, or the
    // walk below throws on null and the whole check dies as infra.
    let body = false;
    for (let i = 0; i < 40; i++) {
      // cdp() resolves with the CDP result object itself, so the probe
      // value sits at b.result.value (one level, not two).
      const b = await cdp("Runtime.evaluate", { expression: "!!document.body", returnByValue: true });
      if (b.result?.value) { body = true; break; }
      await sleep(250);
    }
    if (!body) return [];
    await sleep(800);
    const r = await cdp("Runtime.evaluate", {
      expression: `(() => {
        const classify = (el) => {
          const tag = el.tagName.toLowerCase();
          const cls = (el.className && el.className.baseVal !== undefined ? '' : String(el.className || '')).toLowerCase();
          const r = el.getBoundingClientRect();
          if (r.width < 40 || r.height < 20) return null;
          if (tag === 'header' || tag === 'nav') return 'nav';
          if (tag === 'footer') return 'footer';
          if (tag === 'table') return 'table';
          if (tag === 'form') return 'form';
          if (/hero|banner|masthead/.test(cls)) return 'hero';
          if (/grid|features|cards|products|catalog|katalog/.test(cls)) return 'grid';
          if (/pricing|price|plan/.test(cls)) return 'pricing';
          if (/testimonial|review|quote/.test(cls)) return 'testimonials';
          if (/faq|accordion/.test(cls)) return 'faq';
          if (/cta|call-to-action/.test(cls)) return 'cta';
          if (/logos|trusted|partners/.test(cls)) return 'logos';
          if (/stats|metrics|numbers/.test(cls)) return 'stats';
          if (/steps|how|process|cara/.test(cls)) return 'steps';
          if (/strip|band|marquee/.test(cls)) return 'band';
          if (/sidebar|aside/.test(cls) || tag === 'aside') return 'sidebar';
          if (tag === 'section') return 'section';
          if (tag === 'main') return 'main';
          return 'block';
        };
        const out = [];
        const walk = (el, depth) => {
          for (const child of el.children) {
            const k = classify(child);
            if (k) out.push(k);
            if (depth < 1 && (k === 'main' || k === 'block' || k === 'section')) walk(child, depth + 1);
          }
        };
        if (!document.body) return [];
        walk(document.body, 0);
        return out;
      })()`, returnByValue: true });
    return Array.isArray(r.result?.value) ? r.result.value : [];
  };

  const dice = (a, b) => {
    if (!a.length || !b.length) return 0;
    const bag = (s) => { const m = new Map(); for (const x of s) m.set(x, (m.get(x) || 0) + 1); return m; };
    const ma = bag(a), mb = bag(b);
    let inter = 0;
    for (const [k, v] of ma) inter += Math.min(v, mb.get(k) || 0);
    return (2 * inter) / (a.length + b.length);
  };

  const build = await grammarOf(file);
  const corpusDir = join(EXAMPLES, "exemplars");
  const files = ["slop-sample.html", "vibe-sample.html"].map((f) => join(EXAMPLES, f)).filter(existsSync);
  if (existsSync(corpusDir)) for (const f of readdirSync(corpusDir).filter((f) => f.endsWith(".html")).sort()) files.push(join(corpusDir, f));

  let nearest = [null, 0];
  for (const f of files) {
    const g = await grammarOf(f);
    const d = dice(build, g);
    if (d > nearest[1]) nearest = [f.split("/").pop(), d];
  }
  console.log(`grammar: build [${build.join(" > ")}]`);
  if (nearest[1] >= THRESHOLD) {
    console.log(`GRAMMAR FAIL: layout grammar ${nearest[1].toFixed(2)} similar to template exemplar ${nearest[0]} (threshold ${THRESHOLD})`);
    process.exit(2);
  }
  console.log(`grammar check: nearest template grammar ${nearest[0]} at ${nearest[1].toFixed(2)} (threshold ${THRESHOLD})`);
  process.exit(0);
}

main().catch((e) => { console.error(`grammar check infra error: ${e.message}`); process.exit(1); }).finally(() => killChrome(proc));
