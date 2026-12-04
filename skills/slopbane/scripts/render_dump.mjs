#!/usr/bin/env node
// Rendered-DOM dump: captures what the browser actually built, not the
// source file. Loads the page in headless Chromium, waits for the DOM
// to settle (scripts run, classes applied, content injected), then
// writes two artifacts:
//
//   --out <rendered.html>        documentElement.outerHTML after JS
//   --styles-out <styles.txt>    computed-style inventory as plain
//                                text (font families, colors, radii,
//                                shadows with element counts) so the
//                                token scans can read the applied
//                                styles, not just the authored CSS.
//
// Why: source-only scans miss everything that only exists after
// render — JS-injected sections, classes applied at runtime, and
// styles that live in stylesheets (a flowbite.com audit found 4
// occurrences of a pattern in markup vs 3,970 in the stylesheet).
// The ship gate runs the detector and deep_scan on the dumped DOM,
// so a build that is clean on disk but slop in the browser fails.
//
// Usage: node render_dump.mjs <url-or-file> --out rendered.html
//        [--styles-out rendered-styles.txt] [--width 1440]
// Exit 0 dumped, 1 infra error (no Chromium, chrome did not start,
// page never produced a body, probe empty). Chromium discovery:
// $CHROME_BIN, puppeteer/playwright caches, system paths.
// Install one with: npx @puppeteer/browsers install chrome-headless-shell
import { spawnChrome, killChrome, installChromeCleanup } from "./chrome_spawn.mjs";
import { existsSync, readdirSync, writeFileSync } from "node:fs";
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
  for (const p of ["/usr/bin/chromium", "/usr/bin/chromium-browser", "/usr/bin/google-chrome", "/usr/bin/google-chrome-stable"]) {
    if (existsSync(p)) return p;
  }
  return null;
}

const PROBE = `(() => {
  if (!document.body) return null;
  const html = document.documentElement.outerHTML;
  const inv = { fonts: {}, sizes: {}, colors: {}, backgrounds: {}, radii: {}, shadows: {} };
  const bump = (bucket, key) => { if (key) inv[bucket][key] = (inv[bucket][key] || 0) + 1; };
  let n = 0;
  for (const el of document.querySelectorAll("*")) {
    n++;
    const cs = getComputedStyle(el);
    bump("fonts", cs.fontFamily);
    bump("sizes", cs.fontSize);
    bump("colors", cs.color);
    bump("backgrounds", cs.backgroundColor);
    bump("radii", cs.borderRadius);
    bump("shadows", cs.boxShadow);
  }
  return { html, elements: n, inv };
})()`;

function stylesText(url, width, data) {
  const lines = [`rendered styles inventory — ${url} at ${width}px, ${data.elements} elements`];
  const order = [["font-family", "fonts"], ["font-size", "sizes"], ["color", "colors"],
                 ["background-color", "backgrounds"], ["border-radius", "radii"], ["box-shadow", "shadows"]];
  for (const [label, key] of order) {
    const entries = Object.entries(data.inv[key]).sort((a, b) => b[1] - a[1]).slice(0, 40);
    for (const [value, count] of entries) lines.push(`${label}: ${value} — ${count} element${count === 1 ? "" : "s"}`);
  }
  return lines.join("\n") + "\n";
}

async function main() {
  const args = process.argv.slice(2);
  const target = args.find((a) => !a.startsWith("--"));
  const outIdx = args.indexOf("--out");
  const stylesIdx = args.indexOf("--styles-out");
  const widthIdx = args.indexOf("--width");
  const out = outIdx >= 0 ? args[outIdx + 1] : "";
  const stylesOut = stylesIdx >= 0 ? args[stylesIdx + 1] : "";
  const width = widthIdx >= 0 ? Number(args[widthIdx + 1]) || 1440 : 1440;
  if (!target || !out) {
    console.error("usage: render_dump.mjs <url-or-file> --out <rendered.html> [--styles-out <styles.txt>] [--width 1440]");
    process.exit(1);
  }
  const url = target.startsWith("http") || target.startsWith("file://") ? target : "file://" + (target.startsWith("/") ? target : join(process.cwd(), target));
  const chrome = findChrome();
  if (!chrome) {
    console.error("render_dump: no Chromium found. Install: npx @puppeteer/browsers install chrome-headless-shell, or set CHROME_BIN.");
    process.exit(1);
  }
  const port = 9345;
  const proc = spawnChrome(chrome, [
    "--headless", "--no-sandbox", "--disable-gpu", `--remote-debugging-port=${port}`,
    "--remote-debugging-address=127.0.0.1", `--window-size=${width},900`, "about:blank",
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
    await S("Emulation.setDeviceMetricsOverride", { width, height: 900, deviceScaleFactor: 1, mobile: width < 500 });
    await S("Page.navigate", { url });
    // A page with a slow render-blocking script in <head> has no body
    // yet when the parser stalls there; wait for a body, then settle.
    let body = false;
    for (let i = 0; i < 40; i++) {
      const r = await S("Runtime.evaluate", { expression: "!!document.body", returnByValue: true });
      if (r.result?.result?.value) { body = true; break; }
      await sleep(250);
    }
    if (!body) throw new Error("page never produced a body (blocked script or failed load?)");
    await sleep(800);
    const r = await S("Runtime.evaluate", { expression: PROBE, returnByValue: true });
    const v = r.result?.result?.value;
    if (!v || !v.html) throw new Error("render probe returned nothing (page may have failed to load)");
    writeFileSync(out, v.html);
    if (stylesOut) writeFileSync(stylesOut, stylesText(url, width, v));
    ws.close();
    console.log(`render dump: ${v.elements} elements, rendered DOM -> ${out}` + (stylesOut ? `, styles -> ${stylesOut}` : ""));
  } finally {
    await killChrome(proc);
  }
}

main().catch((e) => { console.error("render_dump infra error:", e.message); process.exit(1); });
