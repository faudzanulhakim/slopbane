#!/usr/bin/env node
// Liveness audit on the RENDERED page, not the source: hover must
// change computed style, a click must mutate the DOM or navigate,
// keyboard focus must be visible. Source-level checks can be fooled
// by dead CSS; the browser cannot.
//
// Usage: node liveness_check.mjs <file.html> [--port N]
// Exit 0 = alive, 2 = findings, 1 = infra error. Stdlib + CDP only.
import { spawnChrome, killChrome, installChromeCleanup } from "./chrome_spawn.mjs";
import { existsSync, readdirSync, statSync } from "node:fs";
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
const PORT = portArg > 0 ? Number(process.argv[portArg + 1]) : 9344;
if (!file || !existsSync(file)) { console.error("usage: liveness_check.mjs <file.html>"); process.exit(1); }
const chrome = findChrome();
if (!chrome) { console.error("liveness check: no chromium found (set CHROME_BIN)"); process.exit(1); }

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
  await cdp(ws, "Page.enable", {}, idRef);
  await cdp(ws, "Runtime.enable", {}, idRef);
  await cdp(ws, "Page.navigate", { url: "file://" + (file.startsWith("/") ? file : join(process.cwd(), file)) }, idRef);
  await sleep(2500);

  const evaluate = async (expr) => {
    const r = await cdp(ws, "Runtime.evaluate", { expression: expr, returnByValue: true }, idRef);
    return r.result ? r.result.value : undefined;
  };

  // 1. hover feedback: computed style diff on up to 10 interactives
  const hover = await evaluate(`(() => {
    const els = [...document.querySelectorAll('button, a, input, select, [role=button]')].filter(e => e.offsetParent !== null).slice(0, 10);
    window.__live = els.map(e => {
      const cs = getComputedStyle(e);
      return { el: e, before: cs.backgroundColor + '|' + cs.color + '|' + cs.transform + '|' + cs.boxShadow + '|' + cs.borderColor + '|' + cs.opacity };
    });
    return els.length;
  })()`);
  let hoverChanged = 0;
  if (hover > 0) {
    // dispatch real mouse moves over each element center
    const boxes = await evaluate(`window.__live.map(o => { const r = o.el.getBoundingClientRect(); return [r.x + r.width/2, r.y + r.height/2]; })`);
    for (let i = 0; i < boxes.length; i++) {
      await cdp(ws, "Input.dispatchMouseEvent", { type: "mouseMoved", x: boxes[i][0], y: boxes[i][1] }, idRef);
      await sleep(120);
      const changed = await evaluate(`(() => { const o = window.__live[${i}]; const cs = getComputedStyle(o.el); return (cs.backgroundColor + '|' + cs.color + '|' + cs.transform + '|' + cs.boxShadow + '|' + cs.borderColor + '|' + cs.opacity) !== o.before; })()`);
      if (changed) hoverChanged++;
    }
  }

  // 2. click mutates DOM (or navigates)
  const clickResult = await evaluate(`(() => {
    window.__mut = 0;
    new MutationObserver(() => window.__mut++).observe(document.body, { subtree: true, childList: true, attributes: true, characterData: true });
    const b = document.querySelector('button:not([disabled]), [role=button]');
    if (!b) return 'no-button';
    b.click();
    return 'clicked';
  })()`);
  await sleep(800);
  const mutations = clickResult === "clicked" ? await evaluate(`window.__mut`) : -1;

  // 3. focus visible: tab to first focusable, outline or shadow present
  await cdp(ws, "Input.dispatchKeyEvent", { type: "keyDown", key: "Tab", code: "Tab", windowsVirtualKeyCode: 9 }, idRef);
  await cdp(ws, "Input.dispatchKeyEvent", { type: "keyUp", key: "Tab", code: "Tab", windowsVirtualKeyCode: 9 }, idRef);
  await sleep(200);
  const focus = await evaluate(`(() => { const e = document.activeElement; if (!e || e === document.body) return 'none'; const cs = getComputedStyle(e); const ok = (cs.outlineStyle !== 'none' && cs.outlineWidth !== '0px') || cs.boxShadow !== 'none'; return ok ? 'visible' : 'invisible'; })()`);

  // 4. motion: transitions/animations exist, and reduced-motion is honored
  const motion = await evaluate(`(() => {
    const els = [...document.querySelectorAll('*')].slice(0, 400);
    let animated = 0;
    for (const e of els) { const cs = getComputedStyle(e); if (cs.animationName !== 'none' || cs.transitionDuration !== '0s') animated++; }
    return animated;
  })()`);
  let reducedHonored = "n/a";
  if (motion > 0) {
    await cdp(ws, "Emulation.setEmulatedMedia", { features: [{ name: "prefers-reduced-motion", value: "reduce" }] }, idRef);
    await sleep(300);
    const after = await evaluate(`(() => {
      const els = [...document.querySelectorAll('*')].slice(0, 400);
      let animated = 0;
      for (const e of els) { const cs = getComputedStyle(e); if (cs.animationName !== 'none' || cs.transitionDuration !== '0s') animated++; }
      return animated;
    })()`);
    reducedHonored = after < motion ? "yes" : "no";
    await cdp(ws, "Emulation.setEmulatedMedia", { features: [] }, idRef);
  }

  // 5. accessibility structure: landmarks, alt coverage, named controls
  const a11y = await evaluate(`(() => {
    const landmarks = document.querySelectorAll('header, nav, main, footer, [role=main], [role=navigation]').length;
    const imgs = [...document.querySelectorAll('img')];
    const noAlt = imgs.filter(i => !i.hasAttribute('alt')).length;
    const controls = [...document.querySelectorAll('button, a[href], input, select, textarea')];
    const unnamed = controls.filter(c => !(c.getAttribute('aria-label') || c.innerText?.trim() || c.value || c.getAttribute('placeholder'))).length;
    return { landmarks, imgs: imgs.length, noAlt, controls: controls.length, unnamed };
  })()`);

  // 6. menu/dialog states: a disclosure trigger must actually disclose.
  // Click the first aria-expanded / aria-haspopup / popovertarget
  // control and verify a state change (expanded flips, a dialog or
  // popover opens, or the DOM mutates).
  const trigger = await evaluate(`(() => {
    const t = document.querySelector('[aria-expanded], [aria-haspopup], [popovertarget]');
    if (!t) return 'none';
    window.__trigger = t;
    window.__expandedBefore = t.getAttribute('aria-expanded');
    window.__openBefore = document.querySelectorAll('dialog[open], [popover]:popover-open').length;
    window.__mut = 0;
    new MutationObserver(() => window.__mut++).observe(document.body, { subtree: true, childList: true, attributes: true });
    t.click();
    return 'clicked';
  })()`);
  let stateChanged = "n/a";
  if (trigger === "clicked") {
    await sleep(500);
    stateChanged = await evaluate(`(() => {
      const t = window.__trigger;
      const expandedNow = t.getAttribute('aria-expanded');
      const openNow = document.querySelectorAll('dialog[open], [popover]:popover-open').length;
      if (expandedNow !== window.__expandedBefore) return 'expanded';
      if (openNow > window.__openBefore) return 'opened';
      if (window.__mut > 0) return 'mutated';
      return 'dead';
    })()`);
  }

  // 7. tab path: keyboard focus must travel between controls, not
  // vanish. Tab three times and record where focus lands.
  const tabStops = [];
  for (let i = 0; i < 3; i++) {
    await cdp(ws, "Input.dispatchKeyEvent", { type: "keyDown", key: "Tab", code: "Tab", windowsVirtualKeyCode: 9 }, idRef);
    await cdp(ws, "Input.dispatchKeyEvent", { type: "keyUp", key: "Tab", code: "Tab", windowsVirtualKeyCode: 9 }, idRef);
    await sleep(150);
    tabStops.push(await evaluate(`(() => { const e = document.activeElement; return e && e !== document.body ? e.tagName : 'body'; })()`));
  }

  const findings = [];
  if (hover > 0 && hoverChanged === 0) findings.push(`hover: 0/${hover} interactive elements change style on hover`);
  if (clickResult === "clicked" && mutations === 0) findings.push("click: primary button click produced no DOM change");
  if (focus === "invisible") findings.push("focus: keyboard focus has no visible outline or shadow");
  if (motion === 0) findings.push("motion: no element transitions or animates; state changes snap");
  if (reducedHonored === "no") findings.push("motion: prefers-reduced-motion is not honored");
  if (a11y.landmarks === 0) findings.push("a11y: no landmarks (header/nav/main/footer) - div soup");
  if (a11y.noAlt > 0) findings.push(`a11y: ${a11y.noAlt}/${a11y.imgs} images without alt`);
  if (a11y.unnamed > 0) findings.push(`a11y: ${a11y.unnamed}/${a11y.controls} controls without an accessible name`);
  if (stateChanged === "dead") findings.push("states: disclosure trigger (aria-expanded/haspopup) clicked but nothing opened or changed");
  if (a11y.controls > 0 && tabStops.every((s) => s === "body")) findings.push("keyboard: Tab never lands on a control; the keyboard path is broken");

  if (findings.length) {
    console.log(`liveness check: ${findings.length} finding(s)`);
    for (const f of findings) console.log(`  - ${f}`);
    process.exit(2);
  }
  console.log(`liveness check: alive (hover ${hoverChanged}/${hover} respond, click mutations ${mutations}, focus ${focus}, motion ${motion} animated/reduced-motion ${reducedHonored}, landmarks ${a11y.landmarks})`);
  process.exit(0);
} catch (e) {
  console.error(`liveness check infra error: ${e.message}`);
  process.exit(1);
} finally {
  await killChrome(proc);
}
