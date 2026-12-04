#!/usr/bin/env python3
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
Exit 0 = ship, 2 = blocked (reasons printed), 1 = infra error.
Stdlib only; sibling scripts resolved relative to this file.
"""
import argparse
import json
import os
import re
import shutil
import signal
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

BROWSER_INSTALL = ("no headless browser found - install one with: "
                   "npx @puppeteer/browsers install chrome-headless-shell, "
                   "or set CHROME_BIN to a Chromium binary "
                   "(Playwright's chromium cache is found automatically)")
NODE_INSTALL = ("node is required for the render checks - "
                "install Node.js (https://nodejs.org)")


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
    args = ap.parse_args()
    # --skip-render without a recorded reason is a silent bypass, so it
    # is rejected outright; a waiver must be explicit and is printed on
    # the PASS line and stored in ship-record.json.
    if args.skip_render and not args.render_waiver.strip():
        print("SHIP GATE FAIL: --skip-render requires --render-waiver <reason>")
        print("Render checks are mandatory: the gate cannot pass a build it never rendered.")
        print("Record the reason, e.g. --render-waiver 'no browser on this CI runner'.")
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
    project = args.project
    py = sys.executable
    blocked = []
    skips = []

    def step(name, ok, detail=""):
        print(f"  {'PASS' if ok else 'FAIL'}  {name}" + (f" - {detail}" if detail else ""))
        if not ok:
            blocked.append(name)

    def skip(name):
        print(f"  SKIP  {name}")
        skips.append(name)

    print(f"SHIP GATE: {project}")

    # 1. design gate (strict)
    r = run([py, os.path.join(HERE, "design_gate.py"), project, "--strict"])
    step("design_gate --strict", r.returncode == 0,
         "" if r.returncode == 0 else "direction record incomplete")

    html = find_html(project, args.html)
    if not html:
        print("SHIP GATE FAIL: no HTML file found in project")
        return 2

    # 1b. spec compliance (builder drift vs DESIGN.md tokens)
    r = run([py, os.path.join(HERE, "spec_compliance.py"), project, "--html", html])
    if r.returncode == 1:
        skip("spec compliance (no DESIGN.md tokens)")
    else:
        m = re.search(r"(\d+) off-token;.*?(\d+) off-token fonts", r.stdout)
        step("spec compliance (tokens vs build)", r.returncode == 0,
             "on-token" if r.returncode == 0 else "builder drifted from DESIGN.md tokens")

    # 2. detector
    r = run([py, os.path.join(HERE, "slopbane.py"), "--json", html])
    try:
        data = json.loads(r.stdout)
        findings = [f for res in data.get("results", []) for f in res.get("findings", [])]
        score = data.get("score", 100)
        hard = sum(1 for f in findings if f.get("severity") == "hard")
        purpose = sum(1 for f in findings if f.get("severity") == "purpose")
        no_imagery = any(f.get("rule") == "no-imagery" for f in findings)
        ok = score <= args.max_score and hard == 0 and purpose == 0 and not no_imagery
        step("detector", ok,
             f"score {score} (max {args.max_score}), hard {hard}, purpose {purpose}"
             + (", no-imagery" if no_imagery else ""))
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
                rscore = rdata.get("score", 100)
                rhard = sum(1 for f in rfindings if f.get("severity") == "hard")
                rpurpose = sum(1 for f in rfindings if f.get("severity") == "purpose")
                rnoimg = any(f.get("rule") == "no-imagery" for f in rfindings)
                src_rules = {f.get("rule") for f in locals().get("findings", [])}
                render_only = sorted({f.get("rule") for f in rfindings
                                      if f.get("rule") not in src_rules})
                ok = rscore <= args.max_score and rhard == 0 and rpurpose == 0 and not rnoimg
                step("rendered DOM (detector on render)", ok,
                     f"rendered score {rscore} (max {args.max_score}), hard {rhard}, purpose {rpurpose}"
                     + (f", render-only: {', '.join(render_only)}" if render_only
                        else ", nothing new vs source"))
            except Exception:
                step("rendered DOM (detector on render)", False, "could not parse detector output")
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
                    first = [ln.strip() for ln in r.stdout.splitlines()
                             if ln.strip().startswith("[")][:2]
                    step("rendered DOM (render_check geometry)", False,
                         "; ".join(first) if first else "rendered geometry findings")
                else:
                    err = (r.stderr or r.stdout or "").strip().splitlines()
                    step("rendered DOM (render_check geometry)", False,
                         "render_check infra error: " + (err[-1] if err else f"exit {r.returncode}"))
            else:
                step("rendered DOM (render_check geometry)", False, NODE_INSTALL)

    # 2c. liveliness dials: ENERGY/RHYTHM/MOTION declared in DESIGN.md,
    # measured on the build (section variety from the rendered DOM,
    # shipped motion from dial_motion.mjs, type hierarchy and accent
    # from the rendered styles inventory). No Dial line means the step
    # is SKIPped, never defaulted. A render waiver leaves only RHYTHM
    # (source-only); MOTION and ENERGY are skipped with a note.
    dial_args = [py, os.path.join(HERE, "dial_check.py"), project, "--html", html]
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
        if r.returncode == 0:
            if "no dials declared" in r.stdout or "no DESIGN.md" in r.stdout:
                skip("liveliness dials (no dials declared in DESIGN.md)")
            else:
                step("liveliness dials", True, detail)
        elif r.returncode == 2:
            step("liveliness dials", False, detail)
        else:
            err = (r.stderr or r.stdout or "").strip().splitlines()
            step("liveliness dials", False,
                 "dial check infra error: " + (err[-1] if err else f"exit {r.returncode}"))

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
            ok = dist >= 0.6 and mass >= 0.5
            step("zero-tell counterweight (clean score needs divergence)",
                 ok,
                 f"detector score {det_score}, distance from slop {dist:.2f} (min 0.60), "
                 f"evidence mass {mass:.2f} (min 0.50; axes: {', '.join(axes) or 'none'})")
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

    if blocked:
        if skips:
            print(f"SHIP GATE SKIPPED: {'; '.join(skips)}")
        print(f"SHIP GATE FAIL: blocked by {', '.join(blocked)}")
        print("Fix the direction or the build; do not lower the thresholds to pass.")
        return 2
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
                                 "Numbered Steps") if m.lower() in text.lower()]
            record["signature_moves"] = moves
            m = re.search(r"direction decision:\s*(.+)", text, re.I)
            if m:
                record["direction_decision"] = m.group(1).strip()[:80]
            m = re.search(r"dial:\s*(.+)", text, re.I)
            if m:
                record["dials"] = m.group(1).strip()[:80]
        with open(os.path.join(project, ".slopbane", "ship-record.json"), "w", encoding="utf-8") as fh:
            json.dump(record, fh, indent=2)
    if skips:
        print(f"SHIP GATE SKIPPED: {'; '.join(skips)}")
    if render_waived:
        print(f"SHIP GATE PASS (render waived: {args.render_waiver.strip()}): build may ship - render checks were not run")
    else:
        print("SHIP GATE PASS: build may ship")
    return 0


if __name__ == "__main__":
    sys.exit(main())
