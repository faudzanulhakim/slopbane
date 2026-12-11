#!/usr/bin/env node
// layout_check.mjs - structural layout gate for starter-built pages.
//
// Measures the page in a real Chromium across a width sweep: screen
// discipline (one section per screen on Persuade), grid edges, hero
// fold, nav overflow, section repetition, plan conformance, and a hero
// headline stress test. Follows render_check.mjs: CDP via
// chrome_spawn.mjs (process-group kill, no leaked Chrome), no
// dependencies, page served over local HTTP (127.0.0.1, not file://).
//
// Usage: node layout_check.mjs <page> [--widths 1440,1024,820,768,700,390,320]
//        [--project <dir>] [--starter] [--no-stress] [--json]
// Exit 0 clean (WARN-only findings do not fail), 2 FAIL findings,
// 1 infra error. The exit scheme follows the repo convention
// (render_check.mjs, dial_check.py: 0 clean / 2 findings / 1 infra);
// the design doc §6.1 lists 1=findings, 2=infra, which is inverted
// against the repo convention and would break ship_gate handling.
// Deviation D-0: this file uses 0/2/1.
//
// Starter mode (section-untagged, plan-mismatch) is on when the page
// links starter.css, when the project DESIGN.md declares `Starter:`,
// or when --starter is passed. Non-starter pages still get the
// structural rules, minus the starter-only ones.
//
// Deviations from the design doc, recorded here so they are not
// mistaken for drift:
//   D-2 section-repeat carve-out: neighbouring product-dossier
//   sections pass only when the plan names a different product for
//   each (page plan (b) needs three consecutive dossiers; without
//   the carve-out the plan could never pass its own gate).
//   D-3 hero-fold is checked only at >=1024px. The one-screen
//   discipline (and the starter CSS min-height) applies only there;
//   below it a content-height hero necessarily shows the next
//   section in the first viewport, so enforcing hero-fold there
//   would fail the starter page itself and every real phone hero.
//   The hero stress test still runs at 1440 and 390 as specified.
//   D-4 imageless-adjacency (§3.4 prose: two imageless sections
//   never sit next to each other) is NOT enforced in v1. It has no
//   row in the §6.2 rule table, and page plan (a) puts
//   features-steps next to close-statement, both imageless by
//   construction — enforcing it would fail the plan's own kit-clean.
//   It stays a reviewer guideline in sections-library.md.
//   D-5 section-sparse skips empty sections (no visible content
//   descendants): an empty starter slot has no fill to measure.
//   D-6 position:fixed elements are excluded from edge checks:
//   they are chrome (badges, chat buttons), not grid content.
import { spawnChrome, killChrome, installChromeCleanup } from "./chrome_spawn.mjs";
import { createServer } from "node:http";
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { join, dirname, basename, extname, resolve } from "node:path";
import { homedir } from "node:os";

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// Enforced numbers. These MUST equal the numbers in
// skills/slopbane/sections/sections-library.md (table "Enforced
// numbers"); a selftest consistency probe compares the two and fails
// on drift. Values marked proposal awal are confirmed or moved by
// calibration (design §8.2).
const WRAP_MAX = 1120;
const WRAP_GUTTER_DESKTOP = 64; // padding-inline at >=1024px
const WRAP_GUTTER_MID = 32; // 700-1023px
const WRAP_GUTTER_PHONE = 24; // below 700px
const EDGE_TOL = 2;
const SPARSE_MIN = 0.5;
const FINDINGS_CAP = 8;
const SWEEP = [1440, 1024, 820, 768, 700, 390, 320];
const HERO_LIMITS = {
  "hero-split": { maxChars: 60, maxLines: 3 },
  "hero-product": { maxChars: 48, maxLines: 2 },
  "hero-statement": { maxChars: 40, maxLines: 2 },
  "hero-kinetic": { maxChars: 48, maxLines: 2 },
  "hero-object": { maxChars: 48, maxLines: 2 },
};
const CARD_RECIPES = new Set(["features-2x2", "features-bento"]);
const NAV_RECIPES = new Set(["nav-fixed", "nav-split"]);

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

// --- plan parsing (DESIGN.md ## Starter / Section plan:) ---------------
function parsePlan(designText) {
  if (!designText || !/Starter:/i.test(designText)) return null;
  const lines = designText.split("\n");
  let inStarter = false, inPlan = false;
  const plan = [];
  for (const line of lines) {
    if (/^##\s+Starter\b/i.test(line)) { inStarter = true; continue; }
    if (inStarter && /^##\s+/.test(line)) break;
    if (!inStarter) continue;
    if (/^\s*Section plan:/i.test(line)) { inPlan = true; continue; }
    if (!inPlan) continue;
    const m = line.match(/^\s*-\s*([a-z0-9-]+)\s*:\s*(.+?)\s*$/);
    if (m && m[1].toLowerCase() !== "todo" && !m[1].includes("<") && m[2] && !m[2].includes("<")) {
      plan.push({ recipe: m[1], job: m[2] });
    }
  }
  return plan.length ? plan : null;
}

// --- in-page probe: geometry per width ----------------------------------
// The requested width (reqW) is baked in: when content overflows, the
// mobile layout viewport expands (window.innerWidth grows past the
// requested width), so width-gated rules must use reqW, never
// innerWidth. innerW is still reported for diagnostics.
const PROBE = (reqW) => `(() => {
  const vw = ${reqW}, vh = window.innerHeight;
  const out = { vw, vh, innerW: window.innerWidth, scrollW: document.documentElement.scrollWidth,
    nav: null, grid: null, sections: [], footer: null, edges: [] };
  const rect = (el) => { const r = el.getBoundingClientRect();
    return { top: Math.round(r.top), bottom: Math.round(r.bottom),
      left: Math.round(r.left), right: Math.round(r.right),
      width: Math.round(r.width), height: Math.round(r.height) }; };
  const visible = (el) => { const r = el.getBoundingClientRect();
    const cs = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && cs.visibility !== "hidden" && cs.display !== "none"; };
  const label = (el) => el.tagName.toLowerCase()
    + (el.className && typeof el.className === "string" && el.className.split(" ")[0]
      ? "." + el.className.split(" ")[0] : "");
  // nav: the sticky bar. scrollWidth > clientWidth at <=700px is the
  // mining-v1 defect (links cut off in a scrollable strip).
  const navEl = document.querySelector(".site-nav") || document.querySelector("header");
  if (navEl) {
    const r = rect(navEl);
    out.nav = { ...r, scrollWidth: navEl.scrollWidth, clientWidth: navEl.clientWidth,
      position: getComputedStyle(navEl).position };
  }
  // grid lines: content-box of the first .wrap; fallback is the starter
  // wrap numbers (1120 max, gutters 64/32/24) so a page without .wrap
  // still gets a grid to measure against.
  const wrapEl = document.querySelector(".wrap");
  if (wrapEl) {
    const r = wrapEl.getBoundingClientRect();
    const cs = getComputedStyle(wrapEl);
    out.grid = { left: Math.round(r.left + parseFloat(cs.paddingLeft || 0)),
      right: Math.round(r.right - parseFloat(cs.paddingRight || 0)) };
  } else {
    const gutter = vw >= 1024 ? ${WRAP_GUTTER_DESKTOP} : vw < 700 ? ${WRAP_GUTTER_PHONE} : ${WRAP_GUTTER_MID};
    const bl = vw > ${WRAP_MAX} ? Math.round((vw - ${WRAP_MAX}) / 2) : 0;
    out.grid = { left: bl + gutter, right: vw - bl - gutter };
  }
  // sections: main > section, else top-level sections.
  let secEls = [...document.querySelectorAll("main > section")];
  if (!secEls.length) secEls = [...document.querySelectorAll("body > section")];
  for (const sec of secEls) {
    const r = rect(sec);
    const h1 = sec.querySelector("h1");
    // content fill: bounding box of descendants that carry direct text
    // or media, over the section area. Structural wrappers (.wrap,
    // empty divs) carry no content and do not count.
    let minL = Infinity, minT = Infinity, maxR = -Infinity, maxB = -Infinity, hasContent = false;
    const descs = sec.querySelectorAll("*");
    for (const el of descs) {
      if (!visible(el)) continue;
      const tag = el.tagName.toLowerCase();
      const isMedia = tag === "img" || tag === "svg" || tag === "video" || tag === "picture";
      const hasBg = getComputedStyle(el).backgroundImage !== "none";
      let hasDirectText = false;
      if (!isMedia && !hasBg) {
        for (const n of el.childNodes) {
          if (n.nodeType === 3 && n.textContent.trim()) { hasDirectText = true; break; }
        }
      }
      if (!isMedia && !hasBg && !hasDirectText) continue;
      const b = el.getBoundingClientRect();
      hasContent = true;
      minL = Math.min(minL, b.left); minT = Math.min(minT, b.top);
      maxR = Math.max(maxR, b.right); maxB = Math.max(maxB, b.bottom);
    }
    const fill = hasContent && r.width > 0 && r.height > 0
      ? ((maxR - minL) * (maxB - minT)) / (r.width * r.height) : null;
    out.sections.push({ recipe: sec.dataset.section || null, ...r,
      hasText: sec.textContent.trim().length > 0,
      hasImg: !!sec.querySelector("img, svg, video, picture")
        || getComputedStyle(sec).backgroundImage !== "none",
      fill: fill === null ? null : Math.round(fill * 100) / 100,
      h1: h1 ? { text: h1.textContent.trim(), chars: h1.textContent.trim().length } : null });
  }
  // footer: exactly two children (close + links) by design; their
  // recipes join the built sequence for plan-mismatch.
  const foot = document.querySelector("footer.closing") || document.querySelector("footer");
  if (foot) {
    out.footer = { ...rect(foot), children: [...foot.children].map((c) => ({
      recipe: c.dataset.section || null, ...rect(c),
      hasText: c.textContent.trim().length > 0 })) };
  }
  // edge walk: every visible descendant of the sections and the footer
  // children, against the grid lines. Structural boxes (the section
  // itself, footer children, .wrap) and declared full-bleed subtrees
  // are not content; fixed chrome is not grid content (D-6). Only the
  // worst offender per container per side is reported.
  const isBleed = (el) => el.closest(".full-bleed, [data-bleed]") !== null;
  const containers = [...secEls];
  if (foot) containers.push(...foot.children);
  for (const cont of containers) {
    let worstL = null, worstR = null;
    const walk = (el) => {
      for (const child of el.children) {
        if (child.tagName === "SCRIPT" || child.tagName === "STYLE") continue;
        if (child.classList.contains("wrap")) { walk(child); continue; }
        if (isBleed(child)) continue;
        if (visible(child) && getComputedStyle(child).position !== "fixed") {
          const b = child.getBoundingClientRect();
          if (b.left < out.grid.left - ${EDGE_TOL}
              && (!worstL || b.left < worstL.left)) {
            worstL = { left: Math.round(b.left), right: Math.round(b.right), el: label(child) };
          }
          if (b.right > out.grid.right + ${EDGE_TOL}
              && (!worstR || b.right > worstR.right)) {
            worstR = { left: Math.round(b.left), right: Math.round(b.right), el: label(child) };
          }
        }
        walk(child);
      }
    };
    walk(cont);
    out.edges.push({ container: cont.dataset.section || label(cont), worstL, worstR });
  }
  return out;
})()`;

// --- stress probe: lengthen the hero h1 to maxChars, re-measure --------
const STRESS_PROBE = (maxChars) => `(() => {
  const hero = document.querySelector("main > section, body > section");
  if (!hero) return null;
  const h1 = hero.querySelector("h1");
  if (!h1) return null;
  const lead = hero.querySelector("p") || document.querySelector("p");
  const words = ((lead ? lead.textContent : "") + " " + h1.textContent)
    .split(/\\s+/).filter(Boolean);
  if (!words.length) return null;
  let text = "";
  let i = 0;
  while (text.length < ${maxChars}) { text += (text ? " " : "") + words[i % words.length]; i++; }
  text = text.slice(0, ${maxChars});
  h1.textContent = text;
  const linesOf = (el) => {
    const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    const tops = new Set();
    let node;
    while ((node = walker.nextNode())) {
      for (const m of node.textContent.matchAll(/\\S+/g)) {
        const range = document.createRange();
        range.setStart(node, m.index);
        range.setEnd(node, m.index + m[0].length);
        const rects = range.getClientRects();
        if (rects.length) tops.add(Math.round(rects[0].top));
      }
    }
    return tops.size;
  };
  const r = hero.getBoundingClientRect();
  return { heroBottom: Math.round(r.bottom),
    h1Lines: linesOf(h1),
    scrollW: document.documentElement.scrollWidth,
    innerW: window.innerWidth };
})()`;

// --- rule evaluation (Node side, from probe data) -----------------------
function evaluate(v, ctx) {
  const { starter, plan } = ctx;
  const findings = [];
  const fail = (id, detail) => findings.push({ width: v.vw, id, severity: "FAIL", detail });
  const warn = (id, detail) => findings.push({ width: v.vw, id, severity: "WARN", detail });
  const built = [...v.sections.map((s) => s.recipe),
    ...(v.footer ? v.footer.children.map((c) => c.recipe) : [])];
  const tagged = built.filter(Boolean);

  // section-untagged (starter only)
  if (starter) {
    v.sections.forEach((s, i) => {
      if (!s.recipe) fail("section-untagged", `main section #${i + 1} (top ${s.top}px) has no data-section`);
    });
    if (v.footer) v.footer.children.forEach((c, i) => {
      if (!c.recipe) fail("section-untagged", `footer child #${i + 1} (top ${c.top}px) has no data-section`);
    });
  }

  // edges: worst offender per container per side, banded 2-24px (edge),
  // >24px (spill), touching one viewport edge (bleed).
  for (const e of v.edges) {
    if (e.worstL) {
      const over = v.grid.left - e.worstL.left;
      if (over > EDGE_TOL && over <= 24) {
        fail("edge-left", `${e.container}: ${e.worstL.el} starts ${over}px left of the grid line`);
      } else if (over > 24) {
        if (e.worstL.left <= EDGE_TOL && e.worstL.right >= v.vw - EDGE_TOL) {
          fail("layout-bleed", `${e.container}: ${e.worstL.el} spans both viewport edges without a full-bleed declaration`);
        } else if (e.worstL.left <= EDGE_TOL) {
          fail("layout-bleed", `${e.container}: ${e.worstL.el} bleeds to the left viewport edge (${over}px past the grid line)`);
        } else {
          fail("layout-spill", `${e.container}: ${e.worstL.el} spills ${over}px past the left grid line without reaching the viewport edge`);
        }
      }
    }
    if (e.worstR) {
      const over = e.worstR.right - v.grid.right;
      if (over > EDGE_TOL && over <= 24) {
        fail("edge-right", `${e.container}: ${e.worstR.el} ends ${over}px right of the grid line`);
      } else if (over > 24) {
        if (e.worstR.right >= v.vw - EDGE_TOL && e.worstR.left <= EDGE_TOL) {
          fail("layout-bleed", `${e.container}: ${e.worstR.el} spans both viewport edges without a full-bleed declaration`);
        } else if (e.worstR.right >= v.vw - EDGE_TOL) {
          fail("layout-bleed", `${e.container}: ${e.worstR.el} bleeds to the right viewport edge (${over}px past the grid line)`);
        } else {
          fail("layout-spill", `${e.container}: ${e.worstR.el} spills ${over}px past the right grid line without reaching the viewport edge`);
        }
      }
    }
  }

  // screens: <1 screen short, >2 screens tall. Short only at >=1024px
  // (below that a section grows to its content); tall at all widths.
  const navH = v.nav && (v.nav.position === "sticky" || v.nav.position === "fixed") ? v.nav.height : 0;
  const blocks = [...v.sections.map((s) => ({ ...s, kind: "section" }))];
  if (v.footer) blocks.push({ ...v.footer, kind: "footer", recipe: "footer" });
  for (const b of blocks) {
    const label = b.recipe || b.kind;
    if (v.vw >= 1024 && b.height < (v.vh - navH) - EDGE_TOL) {
      fail("screen-short", `${label}: ${b.height}px tall, less than one screen (${v.vh - navH}px)`);
    }
    if (b.height > 2 * v.vh + EDGE_TOL) {
      fail("screen-height", `${label}: ${b.height}px tall, more than two screens (${2 * v.vh}px)`);
    }
  }

  // hero-fold (D-3: >=1024px only): hero starts below the nav, ends at
  // the fold, next section not visible in the first viewport.
  const hero = v.sections[0];
  if (hero && hero.recipe && hero.recipe.startsWith("hero-") && v.vw >= 1024) {
    const navBottom = v.nav ? v.nav.bottom : 0;
    if (hero.top < navBottom - EDGE_TOL) {
      fail("hero-fold", `hero starts at ${hero.top}px, above the nav bottom (${navBottom}px)`);
    }
    if (hero.bottom < v.vh - 4) {
      fail("hero-fold", `hero ends at ${hero.bottom}px, above the fold (${v.vh}px)`);
    } else if (hero.bottom > v.vh + 4) {
      fail("hero-fold", `hero ends at ${hero.bottom}px, below the fold (${v.vh}px)`);
    }
    const next = v.sections[1] || v.footer;
    if (next && next.top < v.vh - 4) {
      fail("hero-fold", `next section starts at ${next.top}px, visible in the first viewport`);
    }
  }

  // nav-overflow (<=700px only)
  if (v.nav && v.vw <= 700 && v.nav.scrollWidth > v.nav.clientWidth) {
    fail("nav-overflow", `nav scrollWidth ${v.nav.scrollWidth}px > clientWidth ${v.nav.clientWidth}px (links cut off)`);
  }

  // section-repeat: neighbours never share a recipe (D-2 carve-out for
  // product-dossier with distinct plan jobs); card layouts max 2x.
  const sectionPlan = plan ? plan.filter((p) => !NAV_RECIPES.has(p.recipe)) : null;
  const planMatches = sectionPlan && sectionPlan.length === tagged.length
    && sectionPlan.every((p, i) => p.recipe === tagged[i]);
  for (let i = 0; i + 1 < tagged.length; i++) {
    if (tagged[i] === tagged[i + 1]) {
      let exempt = false;
      if (tagged[i] === "product-dossier" && planMatches) {
        exempt = sectionPlan[i].job !== sectionPlan[i + 1].job;
      }
      if (!exempt) fail("section-repeat", `neighbouring sections share recipe ${tagged[i]} (positions ${i + 1} and ${i + 2})`);
    }
  }
  const cardCount = tagged.filter((r) => CARD_RECIPES.has(r)).length;
  if (cardCount > 2) {
    fail("section-repeat", `card layout used ${cardCount}x per page (max 2)`);
  }

  // plan-mismatch (starter only, plan present)
  if (starter && sectionPlan) {
    const same = sectionPlan.length === tagged.length
      && sectionPlan.every((p, i) => p.recipe === tagged[i]);
    if (!same) {
      fail("plan-mismatch", `built [${tagged.join(", ")}] != plan [${sectionPlan.map((p) => p.recipe).join(", ")}]`);
    }
  }

  // section-sparse (WARN-only v1; empty sections skipped, D-5)
  for (const s of v.sections) {
    if (s.fill !== null && s.fill < SPARSE_MIN) {
      warn("section-sparse", `${s.recipe || "section"}: content fills ${Math.round(s.fill * 100)}% of the section (<50%)`);
    }
  }
  return findings;
}

function evaluateStress(v, stress, ctx) {
  const findings = [];
  if (!stress) return findings;
  const hero = ctx.heroRecipe;
  const limits = HERO_LIMITS[hero];
  if (!limits) return findings;
  if (stress.heroBottom > ctx.vh + 4) {
    findings.push({ width: ctx.vw, id: "hero-maxchars", severity: "FAIL",
      detail: `hero ends at ${stress.heroBottom}px after lengthening the h1 to ${limits.maxChars} chars (fold ${ctx.vh}px)` });
  }
  if (stress.h1Lines > limits.maxLines) {
    findings.push({ width: ctx.vw, id: "hero-lines", severity: "FAIL",
      detail: `h1 wraps to ${stress.h1Lines} lines at ${limits.maxChars} chars (max ${limits.maxLines} for ${hero})` });
  }
  if (stress.scrollW > ctx.vw + EDGE_TOL) {
    findings.push({ width: ctx.vw, id: "hero-maxchars", severity: "FAIL",
      detail: `page scrolls sideways under stress (scrollWidth ${stress.scrollW}px > viewport ${ctx.vw}px)` });
  }
  return findings;
}

// --- main -----------------------------------------------------------------
async function main() {
  const args = process.argv.slice(2);
  const target = args.find((a) => !a.startsWith("--"));
  const widthsIdx = args.indexOf("--widths");
  const projectIdx = args.indexOf("--project");
  const jsonOut = args.includes("--json");
  const noStress = args.includes("--no-stress");
  const forceStarter = args.includes("--starter");
  if (!target) { console.error("usage: layout_check.mjs <page> [--widths a,b] [--project dir] [--starter] [--no-stress] [--json]"); process.exit(1); }

  const pagePath = resolve(target);
  const isUrl = target.startsWith("http://") || target.startsWith("https://");
  const pageDir = isUrl ? null : dirname(pagePath);
  const projectDir = projectIdx >= 0 ? resolve(args[projectIdx + 1]) : pageDir;

  // starter detection: --starter, starter.css link, or Starter: in DESIGN.md
  let starter = forceStarter;
  let plan = null;
  let designText = "";
  const designPath = projectDir ? join(projectDir, "DESIGN.md") : null;
  if (designPath && existsSync(designPath)) {
    designText = readFileSync(designPath, "utf-8");
    if (/Starter:/i.test(designText)) starter = true;
    plan = parsePlan(designText);
  }
  if (!isUrl && existsSync(pagePath)) {
    const pageText = readFileSync(pagePath, "utf-8");
    if (/starter\.css/i.test(pageText)) starter = true;
  }
  const widths = widthsIdx >= 0
    ? args[widthsIdx + 1].split(",").map(Number)
    : (starter ? SWEEP : [1440, 390]);

  const chrome = findChrome();
  if (!chrome) {
    console.error("layout_check: no Chromium found. Install: npx @puppeteer/browsers install chrome-headless-shell, or set CHROME_BIN.");
    process.exit(1);
  }

  // Serve the page dir over local HTTP (relative CSS must resolve the
  // way a real server resolves it, not file://).
  let server = null;
  let url = target;
  if (!isUrl) {
    const MIME = { ".html": "text/html", ".css": "text/css", ".js": "text/javascript",
      ".mjs": "text/javascript", ".json": "application/json", ".svg": "image/svg+xml",
      ".png": "image/png", ".jpg": "image/jpeg", ".webp": "image/webp" };
    server = createServer((req, res) => {
      const path = join(pageDir, decodeURIComponent(req.url.split("?")[0]).replace(/^\/+/, "") || basename(pagePath));
      if (!existsSync(path) || !path.startsWith(pageDir)) { res.writeHead(404); res.end(); return; }
      res.writeHead(200, { "Content-Type": MIME[extname(path)] || "application/octet-stream" });
      res.end(readFileSync(path));
    });
    await new Promise((res) => server.listen(0, "127.0.0.1", res));
    url = `http://127.0.0.1:${server.address().port}/${basename(pagePath)}`;
  }

  const port = 9348;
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
      const r = await S("Runtime.evaluate", { expression: PROBE(w), returnByValue: true });
      const v = r.result?.result?.value;
      if (!v) { findings.push({ width: w, id: "probe", severity: "FAIL", detail: "probe returned nothing (page may have failed to load)" }); continue; }
      const perWidth = evaluate(v, { starter, plan });
      // hero stress test at 1440 and 390 (§6.3): lengthen the h1 to the
      // recipe maxChars with words from the page's own lead, re-measure.
      if (!noStress && (w === 1440 || w === 390) && v.sections[0]?.recipe
          && HERO_LIMITS[v.sections[0].recipe] && v.sections[0].h1) {
        const maxChars = HERO_LIMITS[v.sections[0].recipe].maxChars;
        const sr = await S("Runtime.evaluate", { expression: STRESS_PROBE(maxChars), returnByValue: true });
        const stress = sr.result?.result?.value;
        if (stress) {
          perWidth.push(...evaluateStress(v, stress, { vw: w, vh: v.vh, heroRecipe: v.sections[0].recipe }));
        }
      }
      // cap 8 per width, FAIL first.
      perWidth.sort((a, b) => (a.severity === "FAIL" ? 0 : 1) - (b.severity === "FAIL" ? 0 : 1));
      findings.push(...perWidth.slice(0, FINDINGS_CAP));
    }
    ws.close();
  } finally {
    await killChrome(proc);
    if (server) await new Promise((res) => server.close(res));
  }

  const fails = findings.filter((f) => f.severity === "FAIL");
  // plan_match: null when no plan exists to compare against, true when
  // a plan exists and no plan-mismatch fired, false when it fired.
  const plan_match = plan === null ? null
    : !findings.some((f) => f.id === "plan-mismatch" && f.severity === "FAIL");
  if (jsonOut) {
    console.log(JSON.stringify({ page: target, starter, widths,
      plan_match, findings }, null, 2));
  } else if (findings.length) {
    console.log(`layout check: ${findings.length} finding(s) (${fails.length} FAIL)`);
    for (const f of findings) {
      console.log(`  [${f.width}px] ${f.severity === "WARN" ? "WARN " : ""}${f.id}: ${f.detail}`);
    }
  } else {
    console.log(`layout check: clean at ${widths.join("/")}px${starter ? " (starter)" : ""}`);
  }
  process.exit(fails.length ? 2 : 0);
}

main().catch((e) => { console.error("layout_check infra error:", e.message); process.exit(1); });
