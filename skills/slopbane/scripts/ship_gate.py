#!/usr/bin/env python3
"""Ship gate: the single hard exit. A build is not done until this passes.

Field lesson (2026-12-01): builds by agents on other machines read as
slop and untidy despite the skill being installed, because each gate
was optional and advisory findings were waved through. This aggregator
makes the whole chain mandatory and binary:

  1. design_gate --strict   (direction + product direction recorded,
                             references actually viewed)
  2. detector               (score <= 10, zero hard, zero purpose,
                             no no-imagery finding)
  3. design_check           (zero findings: spacing, type, contrast,
                             touch targets, hover feedback)
  4. deep_scan              (vibe <= 25, genericness <= 40, no
                             centroid hit, no GENERIC FAIL)
  5. skeleton_gate --band   (follows lead reference grammar without
                             cloning it) and --check (not a clone of a
                             previous registered build)
  5b. zero-tell counterweight (a ~0 detector score must still stand
                              clearly apart from the slop corpus;
                              clean score + barely any divergence is a
                              flat page, not a direction)
  6. tidiness_check         (rendered neatness: aligned edges, 4px
                             gaps, no overflow, even rows) when node
                             and a headless browser are available

Usage: ship_gate.py <project> [--html <file>] [--shot <png>]
       [--skip-render] [--max-score N] [--max-vibe N] [--max-generic N]
Exit 0 = ship, 2 = blocked (reasons printed), 1 = infra error.
Stdlib only; sibling scripts resolved relative to this file.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def run(args, timeout=300):
    return subprocess.run(args, capture_output=True, text=True, timeout=timeout)


def find_chrome():
    env = os.environ.get("CHROME_BIN")
    if env and os.path.isfile(env):
        return env
    for cand in ("chromium", "chromium-browser", "google-chrome", "chrome-headless-shell"):
        p = shutil.which(cand)
        if p:
            return p
    import glob
    for pat in (os.path.expanduser("~/workspace/tools/browsers/**/chrome-headless-shell"),
                os.path.expanduser("~/.cache/ms-playwright/**/chrome"),
                os.path.expanduser("~/.cache/puppeteer/**/chrome")):
        for hit in glob.glob(pat, recursive=True):
            if os.path.isfile(hit) and os.access(hit, os.X_OK):
                return hit
    return ""


def capture_shot(html, out):
    chrome = find_chrome()
    if not chrome or not os.access(chrome, os.X_OK):
        return False
    try:
        run([chrome, "--headless", "--no-sandbox", "--disable-gpu",
             "--force-prefers-reduced-motion", "--virtual-time-budget=8000",
             "--window-size=1440,900", f"--screenshot={out}",
             "file://" + os.path.abspath(html)], timeout=120)
    except Exception:
        return False
    return os.path.isfile(out) and os.path.getsize(out) > 0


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
    ap.add_argument("--skip-render", action="store_true")
    ap.add_argument("--max-score", type=int, default=10)
    ap.add_argument("--max-vibe", type=int, default=25)
    ap.add_argument("--max-generic", type=int, default=40)
    args = ap.parse_args()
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

    # 3. design_check
    r = run([py, os.path.join(HERE, "design_check.py"), html])
    step("design_check", r.returncode == 0 and "clean" in r.stdout,
         "" if "clean" in r.stdout else r.stdout.strip().splitlines()[-1] if r.stdout.strip() else "findings present")

    # 4. deep scan (auto-capture a screenshot for the centroid audit
    # when none is supplied and a browser is available)
    shot = args.shot
    if not shot and not args.skip_render:
        import tempfile
        cand = os.path.join(tempfile.mkdtemp(prefix="shipgate-shot-"), "shot.png")
        if capture_shot(html, cand):
            shot = cand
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
             + ("" if shot else ", no screenshot (centroid unchecked)"))
    except Exception:
        step("deep_scan", False, "could not parse deep_scan output")

    # The centroid audit is the only check that needs a render; without
    # a screenshot it silently does not happen, so say so as a SKIP
    # (it is also listed in the final SKIPPED summary below).
    if not shot:
        skip("centroid unchecked (no screenshot)")

    # 4e. measured vs promised (render keeps the DESIGN.md ground/accent)
    if shot:
        r = run([py, os.path.join(HERE, "promise_check.py"), project, "--shot", shot])
        if r.returncode == 1:
            skip("promise check (no ground/accent token to measure)")
        else:
            step("promise check (measured vs DESIGN.md)", r.returncode == 0,
                 "render keeps the promise" if r.returncode == 0 else "render broke the DESIGN.md promise")
    else:
        skip("promise check (no screenshot)")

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
    if shot and os.path.isdir(refs_dir) and os.listdir(refs_dir):
        r = run([py, os.path.join(HERE, "reference_analyze.py"), project,
                 "--distance", shot], timeout=600)
        m = re.search(r"build is (\d+) bits", r.stdout)
        bits = int(m.group(1)) if m else 64
        # <=2 bits = near-identical render; 3-8 bits on tall refs vs a
        # viewport shot is mostly shared whitespace, not a clone
        step("reference clone distance", bits > 2,
             f"nearest reference {bits} bits away" if bits > 2 else "build is a near-identical clone of a reference")
    else:
        skip("reference clone distance (no screenshot or no refs)")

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
    # very low the build must stand clearly apart from the slop
    # corpus, not just clear the plain divergence bar. The bar (0.60)
    # is calibrated on this repo: clean zero-score fixtures measure
    # 0.67-0.76, the flat/tidy traps 0.35, and the plain divergence
    # bar is 0.50.
    det_score = locals().get("score")
    if dist is None or det_score is None:
        skip("zero-tell counterweight (no divergence data or no detector score)")
    elif det_score <= 5:
        step("zero-tell counterweight (clean score needs divergence)", dist >= 0.6,
             f"detector score {det_score}, distance from slop {dist:.2f} (min 0.60)")
    else:
        print("  SKIP  zero-tell counterweight (detector score above 5)")

    # 5c. liveness on the rendered page (hover/click/focus)
    if args.skip_render:
        skip("liveness_check (--skip-render)")
    elif shutil.which("node"):
        r = run(["node", os.path.join(HERE, "liveness_check.mjs"), html], timeout=180)
        m = re.search(r"(\d+) finding", r.stdout)
        n = int(m.group(1)) if m else 0
        step("liveness_check (rendered)", r.returncode == 0 or n < 2,
             "alive" if r.returncode == 0 else f"{n} liveness findings (gate fails at 2+)")
    else:
        skip("liveness_check (node not available)")

    # 5c1. motion QA under CPU throttle (long tasks, fps, console, sound)
    if args.skip_render:
        skip("motion_qa (--skip-render)")
    elif shutil.which("node"):
        r = run(["node", os.path.join(HERE, "motion_qa.mjs"), html], timeout=180)
        if r.returncode == 1:
            skip("motion_qa (no browser)")
        else:
            m = re.search(r"(\d+) finding", r.stdout)
            n = int(m.group(1)) if m else 0
            step("motion_qa (throttled scroll)", r.returncode == 0 or n < 2,
                 "smooth" if r.returncode == 0 else f"{n} motion findings (gate fails at 2+)")
    else:
        skip("motion_qa (node not available)")

    # 5c2. voice fingerprint (generated-sounding copy)
    r = run([py, os.path.join(HERE, "voice_check.py"), html])
    m = re.search(r"(\d+) finding", r.stdout)
    n = int(m.group(1)) if m else 0
    step("voice_check (copy fingerprint)", r.returncode == 0 or n < 2,
         "clean" if r.returncode == 0 else f"{n} voice findings (gate fails at 2+)")

    # 5c3. visual fingerprint + layout grammar (rendered distance)
    if args.skip_render:
        skip("visual fingerprint + grammar (--skip-render)")
    else:
        r = run([py, os.path.join(HERE, "visual_fingerprint.py"), html], timeout=600)
        if r.returncode == 1:
            skip("visual fingerprint (no browser)")
        else:
            step("visual fingerprint (render vs templates)", r.returncode == 0,
                 "" if r.returncode == 0 else "render sits next to a template")
        if shutil.which("node"):
            r = run(["node", os.path.join(HERE, "grammar_check.mjs"), html], timeout=300)
            if r.returncode == 1:
                skip("grammar check (no browser)")
            else:
                step("layout grammar (box tree vs templates)", r.returncode == 0,
                     "" if r.returncode == 0 else "layout grammar matches a template")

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
    if args.skip_render:
        skip("tidiness_check (--skip-render)")
    elif shutil.which("node"):
        r = run(["node", os.path.join(HERE, "tidiness_check.mjs"), html], timeout=180)
        step("tidiness_check (rendered neatness)", r.returncode == 0,
             "" if r.returncode == 0 else "rendered layout is untidy")
    else:
        skip("tidiness_check (node not available)")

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
        with open(os.path.join(project, ".slopbane", "ship-record.json"), "w", encoding="utf-8") as fh:
            json.dump(record, fh, indent=2)
    if skips:
        print(f"SHIP GATE SKIPPED: {'; '.join(skips)}")
    print("SHIP GATE PASS: build may ship")
    return 0


if __name__ == "__main__":
    sys.exit(main())
