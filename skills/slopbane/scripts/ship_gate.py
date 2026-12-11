#!/usr/bin/env python3
# slopbane-disable long-file: single-file gate orchestrator by design; the 7 steps share one CLI and one ship record.
"""Ship gate: the single hard exit. A build is not done until this passes.

Field lesson (2026-12-01): builds by agents on other machines read as
slop and untidy despite the skill being installed, because each gate
was optional and advisory findings were waved through. This aggregator
makes the whole chain mandatory and binary:

  1. design_gate --strict   (direction + product direction recorded,
                             references actually viewed)
  1b. spec compliance       (builder drift vs DESIGN.md tokens)
  2. detector               (score <= 10, zero hard, zero purpose,
                             no no-imagery finding)
  2b. rendered DOM          (MANDATORY: render_dump captures the DOM
                             the browser actually built plus a
                             computed-style inventory; the detector
                             and deep_scan run on that render, and
                             render_check measures the painted
                             geometry. A build clean on disk that
                             injects slop at runtime fails here.)
  2c. liveliness dials       (declared ENERGY/RHYTHM/MOTION in
                             DESIGN.md, measured on the build: section
                             variety, shipped motion, type hierarchy
                             and accent. Skipped when no dials are
                             declared; MOTION/ENERGY need the render,
                             so a render waiver leaves only RHYTHM.)
  2d. layout check            (starter projects only, full gate
                             only: screen discipline, grid edges, hero
                             fold, nav overflow, section repetition,
                             plan conformance, hero stress test across
                             a 7-width sweep. SKIP with a note when the
                             project is not a starter project; a render
                             waiver SKIPs it too. The fast gate never
                             runs it.)
  3. design_check           (zero findings: spacing, type, contrast,
                             touch targets, hover feedback)
  4. deep_scan              (vibe <= 25, genericness <= 40, no
                             centroid hit, no GENERIC FAIL; the
                             screenshot for the centroid audit is
                             mandatory, not best-effort)
  5. skeleton_gate --band   (follows lead reference grammar without
                             cloning it) and --check (not a clone of a
                             previous registered build)
  5b. zero-tell counterweight (a ~0 detector score must still stand
                              clearly apart from the slop corpus;
                              clean score + barely any divergence is a
                              flat page, not a direction)
  5c. rendered liveness, motion, visual fingerprint, layout grammar
  6. tidiness_check         (rendered neatness: aligned edges, 4px
                             gaps, no overflow, even rows)
  7. stiffness_check        (anti-stack audit, v1.7.0: equal-cells,
                             header-formula, uniform-weight, no-breakout,
                             thread-segmented; FAIL at 3+ findings -
                             a build can pass every earlier step and
                             still read as a linear stack)

The render toolchain is part of the gate, not an optional extra:
a headless browser (Playwright Chromium, chrome-headless-shell, or
a system Chromium) plus node. When either is missing the gate
FAILS with install instructions; it never passes a build it did
not render. --skip-render exists only with an explicit recorded
waiver (--render-waiver <reason>); without one it is rejected.
--max-score/--max-vibe/--max-generic are capped at the defaults
(10/25/40): they may only make the gate stricter, never weaker.

Usage: ship_gate.py <project> [--html <file>] [--shot <png>]
       [--skip-render --render-waiver <reason>]
       [--max-score N] [--max-vibe N] [--max-generic N]
       [--fast] [--json] [--done "<words>"] [--max-rounds N]
Exit 0 = ship, 2 = blocked (reasons printed), 1 = infra error.
Stdlib only; sibling scripts resolved relative to this file.

Stop hook gate: the gate also runs as a tripwire when the agent
stops (--fast runs only the detector on source and render, the
render geometry and the dials, never the full gate) and as a
change-counted round machine (max 3 rounds, waivers in
.slopbane/waivers.json, OPEN when rounds run out, --done closes a
build only on the user's own words). See references/gates.md.
"""
import argparse
import json
import os
import re
import shutil
import signal
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gate_state  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))

BROWSER_INSTALL = ("no headless browser found - install one with: "
                   "npx @puppeteer/browsers install chrome-headless-shell, "
                   "or set CHROME_BIN to a Chromium binary "
                   "(Playwright's chromium cache is found automatically)")
NODE_INSTALL = ("node is required for the render checks - "
                "install Node.js (https://nodejs.org)")

# Detector score weights, mirroring slopbane.py SEVERITY_WEIGHT.
# The gate recomputes the effective score from the kept findings so
# a waived finding stops counting instead of only hiding its line.
SEVERITY_WEIGHT = {"hard": 10, "purpose": 5, "quality": 3, "advisory": 1}

# render_check.mjs prints geometry findings as "[1440px] low
# contrast: ..." - the kind text after the width maps to a waiver id.
GEOMETRY_IDS = (("low contrast", "low-contrast"),
                ("cramped padding", "cramped-padding"),
                ("widow line", "widow-line"),
                ("unbalanced heading", "unbalanced-heading"),
                ("line too long", "long-line"),
                ("heading rhythm", "heading-rhythm"),
                ("first viewport has no visible", "no-action-above-fold"))


def geometry_id(line):
    """Waiver id for one render_check finding line, or
    'render-geometry' when the kind is not in the known map."""
    text = line.strip()
    if text.startswith("["):
        text = text.split("]", 1)[1].strip() if "]" in text else text
    for kind, gid in GEOMETRY_IDS:
        if kind in text:
            return gid
    return "render-geometry"


def step_slug(name):
    """Waiver slug for a gate step name: first token, lowercased,
    so 'liveness_check (rendered)' waives as 'liveness_check' and
    'deep_scan' as 'deep_scan'."""
    first = name.split(" (")[0].strip().split()
    return first[0].lower() if first else name.lower()


def effective_score(findings):
    """Detector score from the kept findings only (capped at 100,
    like the detector itself)."""
    return min(100, sum(SEVERITY_WEIGHT.get(f.get("severity"), 0)
                         for f in findings))


def _kill_group(proc, grace=5.0):
    """SIGTERM a whole process group, then SIGKILL what remains.

    The child runs in its own session (start_new_session), so the
    group is the child plus everything it spawned. SIGTERM first:
    a node step's SIGTERM handler kills its Chrome group and exits
    cleanly (see chrome_spawn.mjs). SIGKILL is only the backstop.
    """
    try:
        os.killpg(proc.pid, signal.SIGTERM)
    except (ProcessLookupError, PermissionError):
        return
    try:
        proc.wait(timeout=grace)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            pass


def run(args, timeout=300):
    """Run a gate step in its own process group.

    Plain subprocess.run only kills the direct child on timeout: the
    node process died instantly, its .finally() never ran, and its
    Chrome was orphaned (PPID 1, holding the debug port). Here the
    child is a session leader, so a timeout kills the whole group
    (SIGTERM, grace, SIGKILL) and the TimeoutExpired contract is
    preserved for callers.
    """
    proc = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            text=True, start_new_session=True)
    try:
        out, err = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        _kill_group(proc)
        out, err = proc.communicate()
        raise subprocess.TimeoutExpired(args, timeout, out, err)
    return subprocess.CompletedProcess(args, proc.returncode, out, err)


def find_chrome():
    env = os.environ.get("CHROME_BIN")
    if env and os.path.isfile(env):
        return env
    for cand in ("chromium", "chromium-browser", "google-chrome", "chrome-headless-shell"):
        p = shutil.which(cand)
        if p:
            return p
    import glob
    # Prefer the light headless shell, then the full chrome binary;
    # the old glob only matched a file literally named "chrome", so a
    # machine with only the headless shell installed looked browserless.
    for name in ("chrome-headless-shell", "headless_shell", "chrome"):
        for pat in (os.path.expanduser("~/workspace/tools/browsers/**/" + name),
                    os.path.expanduser("~/.cache/ms-playwright/**/" + name),
                    os.path.expanduser("~/.cache/puppeteer/**/" + name)):
            for hit in sorted(glob.glob(pat, recursive=True)):
                if os.path.isfile(hit) and os.access(hit, os.X_OK):
                    return hit
    return ""


def capture_shot(html, out):
    """Screenshot the page. Returns (ok, error); error is '' on success."""
    chrome = find_chrome()
    if not chrome or not os.access(chrome, os.X_OK):
        return False, BROWSER_INSTALL
    try:
        run([chrome, "--headless", "--no-sandbox", "--disable-gpu",
             "--force-prefers-reduced-motion", "--virtual-time-budget=8000",
             "--window-size=1440,900", f"--screenshot={out}",
             "file://" + os.path.abspath(html)], timeout=120)
    except Exception as e:
        return False, f"screenshot capture failed: {e}"
    if os.path.isfile(out) and os.path.getsize(out) > 0:
        return True, ""
    return False, "screenshot capture produced no file"


def capture_render(html, outdir):
    """Dump the rendered DOM + computed-style inventory via render_dump.mjs.
    Returns (rendered_html, styles_txt, error); error is '' on success."""
    chrome = find_chrome()
    if not chrome:
        return "", "", BROWSER_INSTALL
    node = shutil.which("node")
    if not node:
        return "", "", NODE_INSTALL
    rendered = os.path.join(outdir, "rendered.html")
    styles = os.path.join(outdir, "rendered-styles.txt")
    r = run([node, os.path.join(HERE, "render_dump.mjs"), html,
             "--out", rendered, "--styles-out", styles], timeout=180)
    if r.returncode != 0:
        detail = (r.stderr or r.stdout or "").strip().splitlines()
        return "", "", "render_dump failed: " + (detail[-1] if detail else f"exit {r.returncode}")
    if not os.path.isfile(rendered):
        return "", "", "render_dump produced no rendered DOM"
    return rendered, styles, ""


def find_html(project, explicit):
    if explicit:
        return explicit
    for name in ("index.html",):
        p = os.path.join(project, name)
        if os.path.isfile(p):
            return p
    for root, _dirs, files in os.walk(project):
        if ".slopbane" in root:
            continue
        for f in sorted(files):
            if f.endswith(".html"):
                return os.path.join(root, f)
    return ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--html", default="")
    ap.add_argument("--shot", default="")
    ap.add_argument("--skip-render", action="store_true",
                    help="skip the render checks; requires --render-waiver")
    ap.add_argument("--render-waiver", default="",
                    help="explicit recorded reason for --skip-render")
    ap.add_argument("--max-score", type=int, default=10)
    ap.add_argument("--max-vibe", type=int, default=25)
    ap.add_argument("--max-generic", type=int, default=40)
    ap.add_argument("--fast", action="store_true",
                    help="fast gate only (detector + render geometry + dials); "
                    "a tripwire, not a ship pass")
    ap.add_argument("--json", action="store_true",
                    help="print one verdict JSON object to stdout, human lines to stderr")
    ap.add_argument("--done", default=None,
                    help="close the build on the user's own words (12+ characters)")
    ap.add_argument("--max-rounds", type=int, default=3,
                    help="max change-counted rounds before the build closes as OPEN (1-10)")
    ap.add_argument("--via-stop", action="store_true",
                    help="record the pass as achieved via the stop phase (used by mode.py stop)")
    args = ap.parse_args()
    real_stdout = sys.stdout
    if args.json:
        # Human lines go to stderr in --json mode so stdout holds
        # exactly one JSON object for the hook to parse.
        sys.stdout = sys.stderr

    def emit_json(obj):
        print(json.dumps(obj), file=real_stdout)

    def verdict_json(verdict, fails, fail_count, round_no, waivers_applied):
        return {"verdict": verdict, "fails": fails, "fail_count": fail_count,
                "round": round_no, "waivers_applied": waivers_applied,
                "mode": "fast" if args.fast else "full"}

    if args.max_rounds < 1 or args.max_rounds > 10:
        clamped = min(10, max(1, args.max_rounds))
        print(f"  note: --max-rounds {args.max_rounds} clamped to {clamped} (range 1-10)")
        args.max_rounds = clamped
    project = args.project
    # --done closes the build on the user's own words without running
    # the gate. Short words are rejected: the agent may not close a
    # build on its own judgment that the page is "good enough".
    if args.done is not None:
        if not os.path.isfile(os.path.join(project, "DESIGN.md")):
            print("GATE: OFF (no build active)")
            return 0
        try:
            done_state = gate_state.arm(project)
        except ValueError:
            done_state = gate_state.default_state(project)
        try:
            gate_state.close_done(done_state, args.done)
        except ValueError as e:
            print(f"GATE: FAIL - {e}")
            return 2
        gate_state.save_state(project, done_state)
        print(f"GATE: DONE \"{args.done.strip()}\" - build closed on the user's words")
        if args.json:
            emit_json(verdict_json("DONE", [], 0, done_state.get("round", 0), 0))
        return 0
    # --skip-render without a recorded reason is a silent bypass, so it
    # is rejected outright; a waiver must be explicit and is printed on
    # the PASS line and stored in ship-record.json.
    if args.skip_render and not args.render_waiver.strip():
        print("SHIP GATE FAIL: --skip-render requires --render-waiver <reason>")
        print("Render checks are mandatory: the gate cannot pass a build it never rendered.")
        print("Record the reason, e.g. --render-waiver 'no browser on this CI runner'.")
        if args.json:
            emit_json(verdict_json("FAIL", [{"step": "usage", "id": "render-waiver-required",
                                             "target": project, "line": None,
                                             "detail": "--skip-render requires --render-waiver <reason>"}],
                                    1, 0, 0))
        return 2
    render_waived = bool(args.skip_render and args.render_waiver.strip())
    # Thresholds may only be tightened, never weakened: a higher --max-*
    # than the default is capped, with a note, instead of letting a
    # build pass on a lowered bar.
    for flag, attr, default in (("--max-score", "max_score", 10),
                                ("--max-vibe", "max_vibe", 25),
                                ("--max-generic", "max_generic", 40)):
        if getattr(args, attr) > default:
            print(f"  note: {flag} {getattr(args, attr)} capped at {default} (thresholds cannot be weakened)")
            setattr(args, attr, default)
    py = sys.executable
    blocked = []
    blocked_detail = {}
    skips = []
    fails = []
    current = {}

    def step(name, ok, detail=""):
        print(f"  {'PASS' if ok else 'FAIL'}  {name}" + (f" - {detail}" if detail else ""))
        if not ok:
            blocked.append(name)
            blocked_detail[name] = detail

    def skip(name):
        print(f"  SKIP  {name}")
        skips.append(name)

    # The HTML entry is found before the checks: the fast gate omits
    # the design gate but still needs the file, and the render waiver
    # entry names it as its target.
    html = find_html(project, args.html)
    if not html:
        print("SHIP GATE FAIL: no HTML file found in project")
        if args.json:
            emit_json(verdict_json("FAIL", [{"step": "usage", "id": "no-html",
                                             "target": project, "line": None,
                                             "detail": "no HTML file found in project"}],
                                    1, 0, 0))
        return 2
    html_rel = os.path.relpath(html, project)

    # Waivers: the file holds per-finding entries; the --render-waiver
    # shortcut counts as one entry (finding 'render-skipped', step
    # 2b) and its old behaviour is unchanged - only its reason is
    # not length-checked, since the shortcut predates the 12-char rule.
    try:
        file_waivers = gate_state.load_waivers(project)
    except ValueError as e:
        print(f"SHIP GATE FAIL: {e}")
        return 2
    waivers = list(file_waivers)
    if render_waived:
        waivers.append({"step": "2b", "finding": "render-skipped",
                        "target": html_rel, "reason": args.render_waiver.strip()})
    waiver_errors = gate_state.validate_waivers(
        file_waivers, project)
    if render_waived and len(waivers) > gate_state.MAX_WAIVERS:
        waiver_errors.append(
            f"too many waivers: {len(waivers)}, max {gate_state.MAX_WAIVERS} - fix instead")
    if waiver_errors:
        for err in waiver_errors:
            print(f"SHIP GATE FAIL: waiver invalid - {err}")
        if args.json:
            emit_json(verdict_json("FAIL", [{"step": "waivers", "id": "waiver-invalid",
                                             "target": html_rel, "line": None,
                                             "detail": waiver_errors[0]}],
                                    len(waiver_errors), 0, 0))
        return 2
    used_waivers = set()

    def waived(step, finding, target):
        """Return the waiver covering one finding, or None. A waiver
        covers every occurrence of the same finding id on the same
        target file; the same id on another target still fails."""
        for i, w in enumerate(waivers):
            if gate_state.waiver_matches(w, step, finding, target):
                used_waivers.add(i)
                return w
        return None

    # Round state: a new round starts when the project, the waivers
    # or the options change. The hook owns the stop machine
    # (free-stop, blocks, OPEN); the gate only advances the round
    # on change and records the PASS. No DESIGN.md means no state.
    state = None
    if os.path.isfile(os.path.join(project, "DESIGN.md")):
        try:
            state = gate_state.arm(project)
        except ValueError as e:
            print(f"  note: gate state unreadable ({e}) - re-arming")
            state = gate_state.default_state(project)
        try:
            project_hash = gate_state.project_hash(project)
            waivers_hash = gate_state.waivers_hash(gate_state.waivers_path(project))
        except (OSError, ValueError) as e:
            # A hash failure leaves the round untracked this run
            # rather than burning one on an unreadable file.
            print(f"  note: gate state hash failed ({e}) - round not advanced")
            project_hash = None
        if project_hash is not None:
            options = gate_state.options_string(args.max_score, args.max_vibe,
                                                args.max_generic, args.fast)
            if render_waived:
                options += f" render-waiver={args.render_waiver.strip()}"
            key = gate_state.round_key(project_hash, waivers_hash, options)
            if key != state.get("round_key", ""):
                state["round"] = state.get("round", 0) + 1
                state["round_key"] = key
                state["project_hash"] = project_hash
                state["waivers_hash"] = waivers_hash
                state["options"] = options
                state["blocks_since_change"] = 0
                state["free_stop_used"] = False
            gate_state.save_state(project, state)

    print(f"SHIP GATE: {project}")

    # 1. design gate (strict) - not part of the fast gate: the
    # direction record does not change between stops.
    if not args.fast:
        r = run([py, os.path.join(HERE, "design_gate.py"), project, "--strict"])
        step("design_gate --strict", r.returncode == 0,
             "" if r.returncode == 0 else "direction record incomplete")

    # 1b. spec compliance (builder drift vs DESIGN.md tokens) - not
    # part of the fast gate either, for the same reason.
    if not args.fast:
        r = run([py, os.path.join(HERE, "spec_compliance.py"), project, "--html", html])
        if r.returncode == 1:
            skip("spec compliance (no DESIGN.md tokens)")
        else:
            m = re.search(r"(\d+) off-token;.*?(\d+) off-token fonts", r.stdout)
            step("spec compliance (tokens vs build)", r.returncode == 0,
                 "on-token" if r.returncode == 0 else "builder drifted from DESIGN.md tokens")

    # 2. detector. Waived findings stop counting: the effective
    # score is recomputed from the kept findings, and hard/purpose
    # counts ignore waived rules. A waiver covers a rule on this
    # file; the same rule on another target still fails.
    r = run([py, os.path.join(HERE, "slopbane.py"), "--json", html])
    src_kept = []
    try:
        data = json.loads(r.stdout)
        findings = [f for res in data.get("results", []) for f in res.get("findings", [])]
        kept = []
        n_waived = 0
        for f in findings:
            if waived("2", f.get("rule", ""), html_rel):
                n_waived += 1
            else:
                kept.append(f)
        src_kept = kept
        score = effective_score(kept)
        hard = sum(1 for f in kept if f.get("severity") == "hard")
        purpose = sum(1 for f in kept if f.get("severity") == "purpose")
        no_imagery = any(f.get("rule") == "no-imagery" for f in kept)
        ok = score <= args.max_score and hard == 0 and purpose == 0 and not no_imagery
        if not ok:
            for f in kept:
                if f.get("severity") in ("hard", "purpose") or f.get("rule") == "no-imagery":
                    fails.append({"step": "2", "name": "detector", "id": f.get("rule", "?"), "target": html_rel,
                                  "line": f.get("line"), "detail": f.get("snippet", "")[:80]})
        step("detector", ok,
             f"score {score} (max {args.max_score}), hard {hard}, purpose {purpose}"
             + (", no-imagery" if no_imagery else "")
             + (f", {n_waived} waived" if n_waived else ""))
    except Exception:
        step("detector", False, "could not parse detector output")

    # 2b. rendered DOM (MANDATORY): the detector and deep_scan run on
    # what the browser actually built, not the source file. Source-only
    # scans miss JS-injected sections, runtime-applied classes, and
    # anything that only lives in stylesheets; a build clean on disk
    # that injects slop at runtime fails here. No browser or no node
    # is a FAIL with install instructions, never a silent pass.
    rendered_html = ""
    rendered_styles = ""
    render_dir = ""
    if render_waived:
        skip(f"rendered DOM check (waived: {args.render_waiver.strip()})")
    else:
        import tempfile
        render_dir = tempfile.mkdtemp(prefix="shipgate-render-")
        rendered_html, rendered_styles, render_err = capture_render(html, render_dir)
        if render_err:
            step("rendered DOM (dump + detector + deep_scan)", False, render_err)
        else:
            r = run([py, os.path.join(HERE, "slopbane.py"), "--json", rendered_html])
            try:
                rdata = json.loads(r.stdout)
                rfindings = [f for res in rdata.get("results", []) for f in res.get("findings", [])]
                rkept = []
                rn_waived = 0
                for f in rfindings:
                    if waived("2b", f.get("rule", ""), html_rel):
                        rn_waived += 1
                    else:
                        rkept.append(f)
                rscore = effective_score(rkept)
                rhard = sum(1 for f in rkept if f.get("severity") == "hard")
                rpurpose = sum(1 for f in rkept if f.get("severity") == "purpose")
                rnoimg = any(f.get("rule") == "no-imagery" for f in rkept)
                src_rules = {f.get("rule") for f in src_kept}
                render_only = sorted({f.get("rule") for f in rkept
                                      if f.get("rule") not in src_rules})
                ok = rscore <= args.max_score and rhard == 0 and rpurpose == 0 and not rnoimg
                if not ok:
                    for f in rkept:
                        if f.get("severity") in ("hard", "purpose") or f.get("rule") == "no-imagery":
                            fails.append({"step": "2b", "name": "rendered DOM (detector on render)", "id": f.get("rule", "?"), "target": html_rel,
                                        "line": f.get("line"), "detail": f.get("snippet", "")[:80]})
                step("rendered DOM (detector on render)", ok,
                     f"rendered score {rscore} (max {args.max_score}), hard {rhard}, purpose {rpurpose}"
                     + (f", render-only: {', '.join(render_only)}" if render_only
                        else ", nothing new vs source")
                     + (f", {rn_waived} waived" if rn_waived else ""))
            except Exception:
                step("rendered DOM (detector on render)", False, "could not parse detector output")
            # deep_scan on the render is a full-gate step: it needs
            # the exemplar analysis and the vibe/genericness bars,
            # which the fast gate does not measure.
            if not args.fast:
                r = run([py, os.path.join(HERE, "deep_scan.py"), rendered_html, rendered_styles,
                         "--json", "--fail-over", "100"])
                try:
                    ddata = json.loads(r.stdout)
                    rvibe = ddata.get("vibe_score", 100)
                    rgeneric = ddata.get("subscores", {}).get("genericness", 0)
                    step("rendered DOM (deep_scan on render)",
                         rvibe <= args.max_vibe and rgeneric <= args.max_generic,
                         f"rendered vibe {rvibe} (max {args.max_vibe}), genericness {rgeneric} (max {args.max_generic})")
                except Exception:
                    step("rendered DOM (deep_scan on render)", False, "could not parse deep_scan output")
            if shutil.which("node"):
                r = run(["node", os.path.join(HERE, "render_check.mjs"), html], timeout=180)
                if r.returncode == 0:
                    step("rendered DOM (render_check geometry)", True,
                         "no widow lines, balanced headings, action above the fold, contrast ok, padding ok")
                elif r.returncode == 2:
                    geo_lines = [ln.strip() for ln in r.stdout.splitlines()
                                 if ln.strip().startswith("[")]
                    kept_geo = []
                    geo_waived = 0
                    for ln in geo_lines:
                        if waived("2b", geometry_id(ln), html_rel):
                            geo_waived += 1
                        else:
                            kept_geo.append(ln)
                    if not kept_geo:
                        step("rendered DOM (render_check geometry)", True,
                             f"geometry findings waived: {geo_waived}")
                    else:
                        for ln in kept_geo[:2]:
                            fails.append({"step": "2b", "name": "rendered DOM (render_check geometry)", "id": geometry_id(ln),
                                        "target": html_rel, "line": None, "detail": ln[:120]})
                        step("rendered DOM (render_check geometry)", False,
                             "; ".join(kept_geo[:2])
                             + (f", {geo_waived} waived" if geo_waived else ""))
                else:
                    err = (r.stderr or r.stdout or "").strip().splitlines()
                    step("rendered DOM (render_check geometry)", False,
                         "render_check infra error: " + (err[-1] if err else f"exit {r.returncode}"))
            else:
                step("rendered DOM (render_check geometry)", False, NODE_INSTALL)

    # 2d. layout check (starter projects only, full gate only). The fast
    # gate never runs it and its log must not mention 2d at all, so the
    # whole block is guarded by `not args.fast`. A render waiver SKIPs
    # it with a note (without a render nothing can be measured).
    # Non-starter projects SKIP with a note (no Starter marker and no
    # starter.css link). Waivers use step "2d" and the §6.2 rule id
    # (e.g. nav-overflow); one waiver covers one finding on this file.
    # Initialised here (outside the guard) so the ship record can read
    # them in fast mode too, where they stay empty.
    layout_info = {}
    starter_info = {}
    stiffness_findings = []
    if not args.fast:
        if render_waived:
            skip(f"layout check (render waived: {args.render_waiver.strip()})")
        else:
            design_path = os.path.join(project, "DESIGN.md")
            design_text = ""
            if os.path.isfile(design_path):
                design_text = open(design_path, encoding="utf-8", errors="replace").read()
            html_text = open(html, encoding="utf-8", errors="replace").read()
            starter_match = re.search(r"Starter:\s*(.+)", design_text, re.I)
            is_starter = bool(starter_match) or "starter.css" in html_text
            if not is_starter:
                skip("layout check (not a starter project - no Starter marker, no starter.css link)")
            else:
                starter_info = {"name": starter_match.group(1).strip()[:60]
                                if starter_match else "slopbane-starter v1"}
                if shutil.which("node"):
                    r = run(["node", os.path.join(HERE, "layout_check.mjs"), html,
                             "--project", project, "--json"], timeout=180)
                    try:
                        ldata = json.loads(r.stdout)
                        lfindings = ldata.get("findings", [])
                        layout_info = {"widths": ldata.get("widths", []),
                                       "findings": [f.get("id") for f in lfindings],
                                       "plan_match": ldata.get("plan_match")}
                        starter_info["plan_match"] = ldata.get("plan_match")
                    except Exception:
                        lfindings = None
                    if lfindings is None:
                        step("layout check", False,
                             "layout_check output unreadable: " + (r.stderr or r.stdout or "").strip().splitlines()[-1]
                             if (r.stderr or r.stdout or "").strip() else "layout_check infra error")
                    elif r.returncode == 0:
                        n_warn = sum(1 for f in lfindings if f.get("severity") == "WARN")
                        step("layout check", True,
                             f"clean at {'/'.join(str(w) for w in layout_info['widths'])}px"
                             + (f", {n_warn} WARN" if n_warn else ""))
                    elif r.returncode == 2:
                        kept_l = []
                        l_waived = 0
                        for f in lfindings:
                            if f.get("severity") == "WARN":
                                continue  # WARN-only findings never fail the gate
                            if waived("2d", f.get("id", ""), html_rel):
                                l_waived += 1
                            else:
                                kept_l.append(f)
                        if not kept_l:
                            step("layout check", True,
                                 f"layout findings waived: {l_waived}")
                        else:
                            for f in kept_l[:2]:
                                fails.append({"step": "2d", "name": "layout check", "id": f.get("id", "?"),
                                            "target": html_rel, "line": None,
                                            "detail": f"[{f.get('width')}px] {f.get('detail', '')}"[:120]})
                            step("layout check", False,
                                 "; ".join(f"[{f.get('width')}px] {f.get('id')}: {f.get('detail', '')}"[:100]
                                           for f in kept_l[:2])
                                 + (f", {l_waived} waived" if l_waived else ""))
                    else:
                        err = (r.stderr or r.stdout or "").strip().splitlines()
                        step("layout check", False,
                             "layout_check infra error: " + (err[-1] if err else f"exit {r.returncode}"))
                else:
                    step("layout check", False, NODE_INSTALL)

    # 2c. liveliness dials: ENERGY/RHYTHM/MOTION declared in DESIGN.md,
    # measured on the build (section variety from the rendered DOM,
    # shipped motion from dial_motion.mjs, type hierarchy and accent
    # from the rendered styles inventory), plus the Lever lines
    # (self-chosen strictness on the same signals). No Dial line means
    # the step is SKIPped, never defaulted. A render waiver leaves only
    # RHYTHM (source-only); MOTION and ENERGY are skipped with a note.
    # dial_check.py runs with --json: the measured values are parsed
    # for the step detail line, for the ship record, and for the 5b1
    # dial leg (all three dials declared AND all PASS, no lever FAIL).
    dial_measured = {}
    dial_levers = {}
    dial_leg_ok = False
    counterweight_leg = None
    dial_args = [py, os.path.join(HERE, "dial_check.py"), project, "--html", html, "--json"]
    if not render_waived and rendered_html:
        dial_args += ["--rendered", rendered_html, "--styles", rendered_styles]
        if shutil.which("node"):
            motion_json = os.path.join(render_dir, "motion.json")
            r_motion = run(["node", os.path.join(HERE, "dial_motion.mjs"), html,
                            "--out", motion_json], timeout=180)
            if r_motion.returncode == 0 and os.path.isfile(motion_json):
                dial_args += ["--motion", motion_json]
            else:
                err = (r_motion.stderr or r_motion.stdout or "").strip().splitlines()
                step("liveliness dials", False,
                     "dial motion probe infra error: " + (err[-1] if err else f"exit {r_motion.returncode}"))
                dial_args = None
        else:
            step("liveliness dials", False, NODE_INSTALL)
            dial_args = None
    if dial_args is not None:
        r = run(dial_args)
        summary = re.search(r"dial check: (.+)", r.stdout)
        detail = summary.group(1) if summary else ""
        # The --json blob (printed after the human verdict lines, taken
        # from the first "{") carries the measured values per dial and
        # the lever statuses; the step detail line reports them so the
        # builder sees why a dial warned, not just the label. Absent
        # (no dials declared, malformed line, infra error) the detail
        # stays the "dial check: ..." summary, or empty.
        dial_json = {}
        idx = r.stdout.find("{")
        if idx >= 0:
            try:
                dial_json = json.loads(r.stdout[idx:])
            except Exception:
                dial_json = {}
        if dial_json:
            dres = dial_json.get("results", {}) or {}
            for dname in ("ENERGY", "RHYTHM", "MOTION"):
                m = (dres.get(dname) or {}).get("measured")
                if m is not None:
                    dial_measured[dname] = m
            dial_levers = dres.get("levers", {}) or {}
            parts = []
            for dname in ("ENERGY", "RHYTHM", "MOTION"):
                entry = dres.get(dname) or {}
                if not entry:
                    continue
                status = entry.get("status", "?")
                m = entry.get("measured") or {}
                if dname == "ENERGY" and m:
                    vals = (f"ratio {m.get('ratio')}, steps {m.get('steps')}, "
                            f"focal {m.get('focal_count')}, hues {m.get('accent_hues')}")
                elif dname == "RHYTHM" and m:
                    vals = (f"{m.get('distinct_kinds')} kinds, "
                            f"{len(m.get('uniformity') or [])} uniformity, "
                            f"{m.get('padding_buckets')} padding buckets, "
                            f"{m.get('display_mix')} displays, {m.get('full_bleed')} full-bleed")
                elif dname == "MOTION" and m:
                    vals = (f"animated {m.get('animated')}, animations {m.get('animations')}, "
                            f"scroll-driven {m.get('scrollDriven')}, pins {m.get('pins')}, "
                            f"names {m.get('animationNames')}")
                else:
                    vals = ""
                parts.append(f"{dname} {dial_json.get('dials', {}).get(dname, '')} {status}"
                             + (f" ({vals})" if vals else ""))
            if dial_levers:
                parts.append("levers: " + ", ".join(
                    f"{k} {(v or {}).get('status', '?')}" for k, v in dial_levers.items()))
            if parts:
                detail = "; ".join(parts)
            # Dial leg for 5b1: all three dials declared AND all PASS,
            # no lever FAIL. A held MOTION 1 warning leaves MOTION at
            # WARN, not PASS, so it cannot claim the leg either.
            declared = dial_json.get("dials", {}) or {}
            dial_leg_ok = (
                all(d in declared for d in ("ENERGY", "RHYTHM", "MOTION"))
                and all((dres.get(d) or {}).get("status") == "PASS"
                        for d in ("ENERGY", "RHYTHM", "MOTION"))
                and not any((v or {}).get("status") == "FAIL"
                            for v in dial_levers.values()))
        if r.returncode == 0:
            if "no dials declared" in r.stdout or "no DESIGN.md" in r.stdout:
                skip("liveliness dials (no dials declared in DESIGN.md)")
            elif re.search(r"(?m)^\s*WARN\s+MOTION 1\b", r.stdout):
                # Held warning: MOTION 1 WARN (declared hover-only,
                # nothing transitions) is the one warning the gate
                # holds as a FAIL - a declared motion that ships
                # zero motion is a broken promise, not a warning.
                if waived("2c", "MOTION-1", html_rel):
                    step("liveliness dials", True, detail + " (MOTION 1 held warning waived)")
                else:
                    fails.append({"step": "2c", "name": "liveliness dials", "id": "MOTION-1", "target": html_rel,
                                  "line": None,
                                  "detail": "declared hover-only, nothing transitions"})
                    step("liveliness dials", False,
                         "held warning: MOTION 1 WARN (declared hover-only, "
                         "nothing transitions) is held as FAIL")
            else:
                step("liveliness dials", True, detail)
        elif r.returncode == 2:
            failed_dials = re.findall(r"(?m)^\s*FAIL\s+(RHYTHM|MOTION|ENERGY)\s+(\d)\b", r.stdout)
            failed_levers = re.findall(r"(?m)^\s*FAIL\s+(LEVER-[A-Z]+)\b", r.stdout)
            unwaived = []
            for dial_name, dial_num in failed_dials:
                dial_id = f"{dial_name}-{dial_num}"
                if not waived("2c", dial_id, html_rel):
                    unwaived.append(dial_id)
            for lever_id in failed_levers:
                if not waived("2c", lever_id, html_rel):
                    unwaived.append(lever_id)
            waived_names = ([f"{d[0]}-{d[1]}" for d in failed_dials]
                            + failed_levers)
            if (failed_dials or failed_levers) and not unwaived:
                step("liveliness dials", True,
                     detail + f" (dial findings waived: {', '.join(waived_names)})")
            else:
                for dial_id in unwaived:
                    fails.append({"step": "2c", "name": "liveliness dials", "id": dial_id, "target": html_rel,
                                  "line": None, "detail": detail[:120]})
                step("liveliness dials", False, detail)
        else:
            err = (r.stderr or r.stdout or "").strip().splitlines()
            step("liveliness dials", False,
                 "dial check infra error: " + (err[-1] if err else f"exit {r.returncode}"))

    if not args.fast:
        # 3. design_check
        r = run([py, os.path.join(HERE, "design_check.py"), html])
        step("design_check", r.returncode == 0 and "clean" in r.stdout,
             "" if "clean" in r.stdout else r.stdout.strip().splitlines()[-1] if r.stdout.strip() else "findings present")

        # 4. deep scan. The screenshot for the centroid audit is mandatory:
        # without a render there is no centroid audit, and a gate that never
        # looked at the render must not pass. Only an explicit --render-waiver
        # means the gate runs source-only, and the waiver is on the record.
        shot = args.shot
        shot_failed = False
        shot_err_detail = ""
        if not shot and not render_waived:
            import tempfile
            cand = os.path.join(tempfile.mkdtemp(prefix="shipgate-shot-"), "shot.png")
            ok_shot, shot_err_detail = capture_shot(html, cand)
            if ok_shot:
                shot = cand
            else:
                shot_failed = True
        if shot_failed:
            step("deep_scan", False,
                 "no screenshot: centroid unchecked - " + shot_err_detail)
        else:
            deep_args = [py, os.path.join(HERE, "deep_scan.py"), html, "--json", "--fail-over", "100"]
            if shot:
                deep_args += ["--shot", shot]
            r = run(deep_args)
            try:
                data = json.loads(r.stdout)
                vibe = data.get("vibe_score", 100)
                generic = data.get("subscores", {}).get("genericness", 0)
                centroid = (data.get("shot_meta") or {}).get("centroid")
                rigid = sum(1 for f in data.get("findings", {}).get("structure", []) if "rigid -" in f)
                ok = vibe <= args.max_vibe and generic <= args.max_generic and not centroid and rigid < 3
                step("deep_scan", ok,
                     f"vibe {vibe} (max {args.max_vibe}), genericness {generic} (max {args.max_generic}), rigidity {rigid}/3"
                     + (f", centroid {centroid}" if centroid else "")
                     + ("" if shot else ", no screenshot (centroid unchecked - render waived)"))
            except Exception:
                step("deep_scan", False, "could not parse deep_scan output")
            if not shot:
                skip(f"centroid unchecked (render waived: {args.render_waiver.strip()})")

        # 4e. measured vs promised (render keeps the DESIGN.md ground/accent)
        if shot:
            r = run([py, os.path.join(HERE, "promise_check.py"), project, "--shot", shot])
            if r.returncode == 1:
                skip("promise check (no ground/accent token to measure)")
            else:
                step("promise check (measured vs DESIGN.md)", r.returncode == 0,
                     "render keeps the promise" if r.returncode == 0 else "render broke the DESIGN.md promise")
        elif render_waived:
            skip("promise check (render waived)")
        else:
            step("promise check (measured vs DESIGN.md)", False, "no screenshot: render unavailable")

        # 4b. data realism (placeholder demo data shipped as content)
        r = run([py, os.path.join(HERE, "data_realism.py"), html])
        m = re.search(r"(\d+) finding", r.stdout)
        n = int(m.group(1)) if m else -1
        step("data_realism", r.returncode == 0 and n == 0,
             "no placeholder data" if n == 0 else f"{n} placeholder-data findings")

        # 4c. taste conflict: build must not land in a REJECTED-BEFORE family
        taste_path = os.path.join(
            os.environ.get("SLOPBANE_HOME") or os.path.expanduser("~/.slopbane"),
            "taste-profile.json")
        if os.path.isfile(taste_path):
            try:
                taste = json.load(open(taste_path, encoding="utf-8"))
                fams = {}
                for v in taste.get("verdicts", []):
                    fams.setdefault(v.get("family", ""), {"accepted": 0, "rejected": 0})
                    fams[v.get("family", "")][v.get("verdict", "rejected")] += 1
                rejected = [f for f, t in fams.items() if t["rejected"] > t["accepted"] and f]
                hay = ""
                design = os.path.join(project, "DESIGN.md")
                if os.path.isfile(design):
                    # drop refusal/rejection record lines: naming a family to
                    # refuse it is compliance, not a conflict
                    lines = open(design, encoding="utf-8", errors="replace").read().lower().splitlines()
                    keep = [ln for ln in lines if not any(
                        k in ln for k in ("refus", "reject", "ditolak", "avoid", "never", "no soft", "no dark"))]
                    hay += "\n".join(keep)
                hay += "\n" + open(html, encoding="utf-8", errors="replace").read().lower()
                hits = []
                for fam in rejected:
                    words = [w for w in re.split(r"[^a-z0-9]+", fam.lower()) if len(w) > 3]
                    if fam.lower() in hay:
                        hits.append(fam)
                    elif len(words) >= 3 and any(
                            all(w in ln for w in words) for ln in hay.splitlines()):
                        hits.append(fam)
                step("taste conflict (rejected families)", not hits,
                     "no rejected family matched" if not hits else f"matches rejected: {', '.join(hits)}")
            except Exception:
                skip("taste conflict (profile unreadable)")
        else:
            skip("taste conflict (no taste profile on this machine)")

        # 4d. reference clone distance (phash vs viewed references)
        refs_dir = os.path.join(project, ".slopbane", "refs")
        if not shot:
            if render_waived:
                skip("reference clone distance (render waived)")
            else:
                step("reference clone distance", False, "no screenshot: render unavailable")
        elif not (os.path.isdir(refs_dir) and os.listdir(refs_dir)):
            skip("reference clone distance (no refs)")
        else:
            r = run([py, os.path.join(HERE, "reference_analyze.py"), project,
                     "--distance", shot], timeout=600)
            m = re.search(r"build is (\d+) bits", r.stdout)
            bits = int(m.group(1)) if m else 64
            # <=2 bits = near-identical render; 3-8 bits on tall refs vs a
            # viewport shot is mostly shared whitespace, not a clone
            step("reference clone distance", bits > 2,
                 f"nearest reference {bits} bits away" if bits > 2 else "build is a near-identical clone of a reference")

        # 5. skeleton band + clone check (stage DESIGN.md + html together
        # when the build output lives outside the project dir, e.g. an
        # artifact export)
        skel_dir = project
        if not os.path.isfile(os.path.join(project, "index.html")):
            import tempfile
            skel_dir = tempfile.mkdtemp(prefix="shipgate-")
            design = os.path.join(project, "DESIGN.md")
            if os.path.isfile(design):
                shutil.copy(design, os.path.join(skel_dir, "DESIGN.md"))
            shutil.copy(html, os.path.join(skel_dir, "index.html"))
        r = run([py, os.path.join(HERE, "skeleton_gate.py"), "--band", skel_dir])
        step("skeleton band vs lead reference", r.returncode == 0,
             "" if r.returncode == 0 else "reference ignored or cloned")
        r = run([py, os.path.join(HERE, "skeleton_gate.py"), "--check", skel_dir])
        step("skeleton clone check vs previous builds", r.returncode == 0,
             "" if r.returncode == 0 else "too similar to a registered build")

        # 5b. divergence from the slop corpus + convergence vs own builds
        r = run([py, os.path.join(HERE, "divergence.py"), skel_dir, "--json"])
        try:
            div = json.loads(r.stdout)
            dist = div.get("distance_from_slop")
        except Exception:
            div = {}
            dist = None
        step("divergence from slop corpus", r.returncode == 0,
             f"distance from slop {dist:.2f}" if dist is not None
             else ("" if r.returncode == 0 else "too close to a known template exemplar"))
        r = run([py, os.path.join(HERE, "convergence.py"), "--check", skel_dir])
        step("convergence vs previous builds", r.returncode == 0,
             "" if r.returncode == 0 else "material fingerprint converges with a previous build")

        # 5b1. zero-tell counterweight: a clean detector score is not proof
        # of direction. A build that reaches score ~0 by stripping
        # everything is a flat page, not a design - so when the score is
        # very low the build must carry observable identity of its own.
        # Since 2026-12-04 (similarity fix) shared emptiness is no longer
        # similarity, distance from slop alone cannot catch a flat trap:
        # tidiness-messy measures distance 1.00 and zero-tell-midband
        # 0.78, both inside/above the clean range 0.70-1.00 - the old
        # distance-only bar (0.60, calibrated 2026-12-03: clean 0.67-0.76,
        # traps 0.35) was using the bug as its signal. The counterweight
        # now has two legs: distance from slop >= 0.60 (guards against
        # near-slop builds) AND evidence mass >= 0.50, the sum of axis
        # weights on which the build itself carries observable signal
        # (palette, fonts, skeleton, observed material traits; see
        # evidence_mass() in convergence.py - intrinsic, not vs an
        # exemplar, or the exemplar side would supply the signal).
        # Measured 2026-12-04: tidiness-messy mass 0.00 vs clean builds
        # >= 0.70 (clean-sample 0.70, clean-modern 1.00, vibe-fixed 1.00,
        # dark-instrument 0.85, midband 1.00, saas-2026 1.00) and
        # render-only-slop 0.55. The 0.50 bar sits inside the gap
        # (0.00-0.55) and is NOT calibrated - no fixture falls between
        # 0.00 and 0.55, so its exact position is a judgment call, not a
        # measurement.
        det_score = locals().get("score")
        if dist is None or det_score is None:
            skip("zero-tell counterweight (no divergence data or no detector score)")
        elif det_score <= 5:
            mass = div.get("evidence_mass")
            axes = div.get("evidence_axes") or []
            if mass is None:
                skip("zero-tell counterweight (no evidence-mass data)")
            else:
                # Dial leg (2026-12-06, dials as counterweight): a
                # build whose three dials are all declared AND all
                # PASS, with no lever FAIL, may use that as an
                # alternative leg for the evidence-mass requirement.
                # Distance from slop stays mandatory, and no bar
                # moves: mass >= 0.50 is still the primary leg and
                # is recorded first when both hold. A build with no
                # dials, a SKIPped dial, or a lever FAIL cannot claim
                # the leg (dial_leg_ok is False then).
                if dist >= 0.6 and mass >= 0.5:
                    ok, leg = True, "evidence-mass"
                elif dist >= 0.6 and dial_leg_ok:
                    ok, leg = True, "dials"
                else:
                    ok, leg = False, None
                counterweight_leg = leg
                detail = (f"detector score {det_score}, distance from slop {dist:.2f} (min 0.60), "
                          f"evidence mass {mass:.2f} (min 0.50; axes: {', '.join(axes) or 'none'})")
                if leg == "dials":
                    detail += " (counterweight via dials: all dials PASS)"
                step("zero-tell counterweight (clean score needs divergence)",
                     ok, detail)
        else:
            print("  SKIP  zero-tell counterweight (detector score above 5)")

        # 5c. liveness on the rendered page (hover/click/focus)
        if render_waived:
            skip("liveness_check (render waived)")
        elif not shutil.which("node"):
            step("liveness_check (rendered)", False, NODE_INSTALL)
        else:
            r = run(["node", os.path.join(HERE, "liveness_check.mjs"), html], timeout=180)
            if r.returncode == 1:
                err = (r.stderr or r.stdout or "").strip().splitlines()
                step("liveness_check (rendered)", False,
                     "liveness infra error: " + (err[-1] if err else "exit 1"))
            else:
                m = re.search(r"(\d+) finding", r.stdout)
                n = int(m.group(1)) if m else 0
                step("liveness_check (rendered)", r.returncode == 0 or n < 2,
                     "alive" if r.returncode == 0 else f"{n} liveness findings (gate fails at 2+)")

        # 5c1. motion QA under CPU throttle (long tasks, fps, console, sound)
        if render_waived:
            skip("motion_qa (render waived)")
        elif not shutil.which("node"):
            step("motion_qa (throttled scroll)", False, NODE_INSTALL)
        else:
            r = run(["node", os.path.join(HERE, "motion_qa.mjs"), html], timeout=180)
            if r.returncode == 1:
                err = (r.stderr or r.stdout or "").strip().splitlines()
                step("motion_qa (throttled scroll)", False,
                     "motion_qa infra error: " + (err[-1] if err else "exit 1"))
            else:
                m = re.search(r"(\d+) finding", r.stdout)
                n = int(m.group(1)) if m else 0
                step("motion_qa (throttled scroll)", r.returncode == 0 or n < 2,
                     "smooth" if r.returncode == 0 else f"{n} motion findings (gate fails at 2+)")

        # 5c2. voice fingerprint (generated-sounding copy)
        r = run([py, os.path.join(HERE, "voice_check.py"), html])
        m = re.search(r"(\d+) finding", r.stdout)
        n = int(m.group(1)) if m else 0
        step("voice_check (copy fingerprint)", r.returncode == 0 or n < 2,
             "clean" if r.returncode == 0 else f"{n} voice findings (gate fails at 2+)")

        # 5c2b. copy lint (copy catalog + budgets, 2026-12-05). One device
        # at failAt FAILs the step (no 2+ threshold like voice_check);
        # WARNs never block. Full gate only, like 5c2.
        r = run([py, os.path.join(HERE, "copy_lint.py"), html])
        m = re.search(r"(\d+) finding", r.stdout)
        n = int(m.group(1)) if m else 0
        if r.returncode == 1:
            err = (r.stderr or r.stdout or "").strip().splitlines()
            step("copy_lint (copy catalog + budgets)", False,
                 "copy_lint infra error: " + (err[-1] if err else "exit 1"))
        elif r.returncode == 2:
            fail_ids = re.findall(r"^  FAIL (\S+)", r.stdout, re.M)
            step("copy_lint (copy catalog + budgets)", False,
                 "copy-lint FAIL: " + ", ".join(fail_ids))
        else:
            mw = re.search(r"\((\d+) FAIL, (\d+) WARN\)", r.stdout)
            w = int(mw.group(2)) if mw else 0
            step("copy_lint (copy catalog + budgets)", True,
                 "clean" if n == 0 else f"{w} WARN, 0 FAIL")

        # 5c3. visual fingerprint + layout grammar (rendered distance)
        if render_waived:
            skip("visual fingerprint + grammar (render waived)")
        else:
            r = run([py, os.path.join(HERE, "visual_fingerprint.py"), html], timeout=600)
            if r.returncode == 1:
                err = (r.stderr or r.stdout or "").strip().splitlines()
                step("visual fingerprint (render vs templates)", False,
                     "visual fingerprint infra error: " + (err[-1] if err else "exit 1"))
            else:
                step("visual fingerprint (render vs templates)", r.returncode == 0,
                     "" if r.returncode == 0 else "render sits next to a template")
            if shutil.which("node"):
                r = run(["node", os.path.join(HERE, "grammar_check.mjs"), html], timeout=300)
                if r.returncode == 1:
                    err = (r.stderr or r.stdout or "").strip().splitlines()
                    step("layout grammar (box tree vs templates)", False,
                         "grammar check infra error: " + (err[-1] if err else "exit 1"))
                else:
                    step("layout grammar (box tree vs templates)", r.returncode == 0,
                         "" if r.returncode == 0 else "layout grammar matches a template")
            else:
                step("layout grammar (box tree vs templates)", False, NODE_INSTALL)

        # 5d. regression vs last shipped baseline for this project
        base_path = os.path.join(project, ".slopbane", "ship-baseline.json")
        current = {}
        try:
            current = {"detector": score, "vibe": vibe, "genericness": generic}
        except NameError:
            current = {}
        if current and os.path.isfile(base_path):
            try:
                prev = json.load(open(base_path, encoding="utf-8"))
                worse = [k for k in current if current[k] > prev.get(k, 0) + 5]
                step("regression vs shipped baseline", not worse,
                     "no regression" if not worse else f"worse than baseline: {', '.join(worse)}")
            except Exception:
                skip("regression (baseline unreadable)")
        elif current:
            skip("regression (no baseline yet; written on PASS)")

        # 6. tidiness (rendered neatness)
        if render_waived:
            skip("tidiness_check (render waived)")
        elif shutil.which("node"):
            r = run(["node", os.path.join(HERE, "tidiness_check.mjs"), html], timeout=180)
            if r.returncode == 1:
                err = (r.stderr or r.stdout or "").strip().splitlines()
                step("tidiness_check (rendered neatness)", False,
                     "tidiness infra error: " + (err[-1] if err else "exit 1"))
            else:
                step("tidiness_check (rendered neatness)", r.returncode == 0,
                     "" if r.returncode == 0 else "rendered layout is untidy")
        else:
            step("tidiness_check (rendered neatness)", False, NODE_INSTALL)

        # 7. stiffness audit (anti-stack composition, v1.7.0). The gate
        # measures stiffness, not just slop: a build can pass every
        # earlier step and still read as a linear stack of full-width
        # sections in stock order. Source-only, so a render waiver
        # does not skip it; full gate only. FAIL at 3+ findings -
        # fix the composition, not the pixels.
        r = run([py, os.path.join(HERE, "stiffness_check.py"), html, "--json"])
        try:
            sdata = json.loads(r.stdout)
            stiffness_findings = [f.get("id", "?") for f in sdata.get("findings", [])]
        except Exception:
            stiffness_findings = None
        if stiffness_findings is None:
            step("stiffness_check (anti-stack audit)", False,
                 "stiffness_check output unreadable")
        elif r.returncode == 1:
            step("stiffness_check (anti-stack audit)", False,
                 "stiffness_check infra error")
        else:
            step("stiffness_check (anti-stack audit)", r.returncode == 0,
                 "no stiffness findings" if not stiffness_findings
                 else f"{len(stiffness_findings)} stiffness findings: "
                      f"{', '.join(stiffness_findings)} (FAIL at 3+)")

    # Generic step waivers (full gate only): a waiver naming a step
    # slug waives that whole step on this build. Detector, render
    # and dial steps are excluded here - their waivers are per
    # finding and applied inline above.
    special_steps = {"detector", "rendered DOM (detector on render)",
                     "rendered DOM (deep_scan on render)",
                     "rendered DOM (render_check geometry)", "liveliness dials"}
    if not args.fast:
        for name in list(blocked):
            if name in special_steps:
                continue
            slug = step_slug(name)
            for i, w in enumerate(waivers):
                if i in used_waivers:
                    continue
                if (gate_state.normalize_finding_id(w.get("finding", "")) ==
                        gate_state.normalize_finding_id(slug)
                        and gate_state.target_matches(w.get("target", ""), html_rel)):
                    used_waivers.add(i)
                    blocked.remove(name)
                    print(f"  WAIVED  {name} - waiver: {w.get('finding')} "
                          f"({str(w.get('reason', ''))[:60]})")
                    skips.append(f"{name} (waived: {w.get('finding')})")
                    break
    if blocked:
        # The hook reports the inline finding entries first, then
        # one generic entry per remaining blocked step (a step with
        # inline entries gets no second entry).
        covered_names = {f.get("name") for f in fails}
        all_fails = list(fails)
        for name in blocked:
            if name in covered_names:
                continue
            all_fails.append({"step": name, "name": name, "id": step_slug(name),
                              "target": html_rel, "line": None,
                              "detail": blocked_detail.get(name, "")[:120]})
        fail_count = len(all_fails)
        shown = all_fails[:gate_state.TOP_FAILS]
        if skips:
            print(f"SHIP GATE SKIPPED: {'; '.join(skips)}")
        print(f"SHIP GATE FAIL: blocked by {', '.join(blocked)}")
        print("Fix the direction or the build; do not lower the thresholds to pass.")
        if state is not None and state.get("status") == "pass":
            # A FAIL clears a stale PASS: the build changed since
            # the pass (or the pass was a fast tripwire and this is
            # the full gate). A recorded PASS must never outlive the
            # run that failed after it.
            state["status"] = "armed"
            state["closed_at"] = None
            state["closed_by"] = None
            gate_state.save_state(project, state)
        if args.json:
            emit_json(verdict_json("FAIL", shown, fail_count,
                                   state.get("round", 0) if state else 0,
                                   len(used_waivers)))
        return 2
    if args.fast:
        skips.append("full-gate steps (fast gate: tripwire only)")
    if current:
        os.makedirs(os.path.dirname(base_path), exist_ok=True)
        with open(base_path, "w", encoding="utf-8") as fh:
            json.dump(current, fh, indent=2)
        record = dict(current)
        record["skips"] = skips
        if render_waived:
            record["render_waiver"] = args.render_waiver.strip()
        design = os.path.join(project, "DESIGN.md")
        if os.path.isfile(design):
            text = open(design, encoding="utf-8", errors="replace").read()
            moves = [m for m in ("The Breakout", "Hard Offset", "Sticker Tag",
                                 "Ledger Line", "Marquee Band", "Vending Shelf",
                                 "Numbered Steps", "Type-as-Hero",
                                 "Single-Hue Field", "Tactile Surface",
                                 "Kinetic Headline", "Barely-There Hairline",
                                 "Dark-First Depth", "Dominant Object",
                                 "The Overlap", "Scroll Choreography")
                     if m.lower() in text.lower()]
            record["signature_moves"] = moves
            m = re.search(r"direction decision:\s*(.+)", text, re.I)
            if m:
                record["direction_decision"] = m.group(1).strip()[:80]
            m = re.search(r"dial:\s*(.+)", text, re.I)
            if m:
                record["dials"] = m.group(1).strip()[:80]
        record["rounds_used"] = state.get("round", 0) if state else 0
        record["waivers"] = [waivers[i] for i in sorted(used_waivers)]
        record["gate"] = "stop-hook" if (args.fast or args.via_stop) else "manual"
        # Measured dials + levers + the counterweight leg used (2026-12-06,
        # dials as counterweight). Only the full gate writes these: 5b1
        # does not run in fast mode, so a fast record never claims a leg.
        if dial_measured:
            record["dials_measured"] = dial_measured
        if dial_levers:
            record["levers"] = {k: (v or {}).get("status") for k, v in dial_levers.items()}
        if layout_info:
            record["layout"] = layout_info
        if stiffness_findings:
            record["stiffness"] = stiffness_findings
        if starter_info:
            record["starter"] = starter_info
        if counterweight_leg:
            record["counterweight_leg"] = counterweight_leg
        with open(os.path.join(project, ".slopbane", "ship-record.json"), "w", encoding="utf-8") as fh:
            json.dump(record, fh, indent=2)
    elif args.fast:
        # A fast PASS is a tripwire pass, not a ship pass: the record
        # says so in its own fields and must never be read as a
        # full-gate PASS. The full gate still has to run before ship.
        record = {"detector": score, "mode": "fast", "tripwire_only": True,
                  "skips": skips,
                  "rounds_used": state.get("round", 0) if state else 0,
                  "waivers": [waivers[i] for i in sorted(used_waivers)],
                  "gate": "stop-hook"}
        if render_waived:
            record["render_waiver"] = args.render_waiver.strip()
        os.makedirs(os.path.join(project, ".slopbane"), exist_ok=True)
        with open(os.path.join(project, ".slopbane", "ship-record.json"), "w", encoding="utf-8") as fh:
            json.dump(record, fh, indent=2)
    if state is not None:
        gate_state.close_pass(state)
        gate_state.save_state(project, state)
    if skips:
        print(f"SHIP GATE SKIPPED: {'; '.join(skips)}")
    if args.fast:
        print("FAST GATE PASS (tripwire only - full ship_gate still required before ship)")
        if args.json:
            emit_json(verdict_json("PASS", [], 0,
                                   state.get("round", 0) if state else 0,
                                   len(used_waivers)))
    elif render_waived:
        print(f"SHIP GATE PASS (render waived: {args.render_waiver.strip()}): build may ship - render checks were not run")
        if args.json:
            emit_json(verdict_json("PASS", [], 0,
                                   state.get("round", 0) if state else 0,
                                   len(used_waivers)))
    else:
        print("SHIP GATE PASS: build may ship")
        if args.json:
            emit_json(verdict_json("PASS", [], 0,
                                   state.get("round", 0) if state else 0,
                                   len(used_waivers)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
