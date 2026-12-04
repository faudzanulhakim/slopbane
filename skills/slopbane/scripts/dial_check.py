#!/usr/bin/env python3
"""dial_check.py - liveliness dials declared in DESIGN.md, measured on the build.

A DESIGN.md may declare three dials, each 1-3:

    Dial: ENERGY 2 / RHYTHM 3 / MOTION 1

The dials are a direction record, not a vibe: the gate measures the
build against what was declared, per dial, with the same tools the
other gates already use:

  RHYTHM - section variety, reused from deep_scan.analyze_structure:
           the four uniformity findings (metronome sections, uniform
           section rhythm, stamped section headers, flat background)
           plus the count of distinct section kinds.
  MOTION  - motion actually shipped, from dial_motion.mjs on the
           rendered page: transitions, animations, scroll-driven
           motion (animation-timeline scroll/view or fixed
           background). Parallax/pin driven by JS scroll listeners
           cannot be counted from computed style and is NOT measured.
  ENERGY  - type hierarchy and deliberate accent, from the rendered
           styles inventory (render_dump.mjs): max/modal font-size
           ratio, focal singleness (elements at the max size), and
           saturated colors used on 1-5 elements.

Only declared dials are checked; an undeclared dial is SKIPped
per-dial, never defaulted. No Dial line at all means the whole step
is SKIPped with a note - a build without declared dials is not
failed for it, and no silent default is invented. A malformed Dial
line (value outside 1-3, or not a number) is a FAIL: a broken
direction record is an error, like a wrong token.

Calibration (measured 2026-12-05, 15 fixtures, rendered path; see
references/gates.md for the full table):
  RHYTHM distinct kinds / uniformity findings: uniform 2/4, varied 5/0,
  saas-2026 3/0, vibe-fixed 4/0, midband 6/0, everything else 0-2/0.
  Bar "any uniformity finding OR kinds <= 2 FAILs at RHYTHM 3" sits
  in the gaps (kinds 2-3; findings 0-1).
  RHYTHM 2 FAILs only on metronome + flat background together (only
  the uniform fixture has both).
  MOTION animated/animations/scrollDriven: rich 9/7/2, static 0/0/0,
  clean-modern 8/0/0, modern-popular 7/0/0, everything else 0/0/0.
  Bar "scroll 0 AND animations < 5 FAILs at MOTION 3" sits in the gap
  (animations 0 vs 7); MOTION 2 "animated 0 FAILs" sits in the gap 0-7.
  ENERGY ratio/focal/accent: flat 1.50/1/0, bold 3.50/1/1, uniform
  2.00/1/0, varied 2.75/1/0, rich 2.50/1/0, clean-modern 2.27/1/0,
  vibe-fixed 2.59/1/3, saas-2026 3.25/1/1, modern-popular 3.25/2/3,
  midband 2.59/1/3, tidiness-messy 1.00/11/0. Bar "ratio < 2.5 FAILs
  at ENERGY 3" sits in the gap 2.27-2.50; ENERGY 2 WARN "ratio < 1.8"
  sits in the gap 1.50-2.00; ENERGY 1 WARN "ratio >= 3.0" sits in the
  gap 2.75-3.25. ENERGY is the weakest measurement of the three (a
  size ratio and an accent count are proxies, not "energy" itself),
  so ENERGY 3 FAILs only on a flat ratio and otherwise warns.
  vibe-sample could not be rendered (Tailwind CDN stall, known flake);
  its RHYTHM was measured source-only: 6 kinds, 0 uniformity.

Usage: dial_check.py <project> [--html <source.html>]
       [--rendered <rendered.html>] [--styles <rendered-styles.txt>]
       [--motion <motion.json>] [--json]
Exit 0 = pass (warnings do not fail), 2 = a declared dial mismatches
the build (or the Dial line is malformed), 1 = infra error.
Stdlib only.
"""
import argparse
import colorsys
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from deep_scan import analyze_structure, section_kinds

DIAL_RX = re.compile(r"(?im)^\s*[-*]?\s*dial:\s*(.+)$")
DIAL_VALUE_RX = re.compile(r"(ENERGY|RHYTHM|MOTION)\s+(\S+)", re.I)
UNIFORMITY_KEYS = ("metronome sections", "uniform section rhythm",
                   "stamped section headers", "flat background")
SIZE_RX = re.compile(r"^font-size:\s*([\d.]+)px\s*[—–-]\s*(\d+)\s+elements?", re.M)
COLOR_RX = re.compile(r"^color:\s*(.+?)\s*[—–-]\s*(\d+)\s+elements?", re.M)
RGB_RX = re.compile(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)")
BG_RX = re.compile(r"^background-color:\s*(.+?)\s*[—–-]\s*(\d+)\s+elements?", re.M)
HEX_RX = re.compile(r"#([0-9a-f]{3}|[0-9a-f]{6})\b", re.I)


def parse_dials(text):
    """Return (dials, malformed). dials maps ENERGY/RHYTHM/MOTION to 1-3;
    malformed is an error string, or '' when the line is fine."""
    m = DIAL_RX.search(text)
    if not m:
        return {}, ""
    dials = {}
    for name, val in DIAL_VALUE_RX.findall(m.group(1)):
        name = name.upper()
        try:
            n = int(val)
        except ValueError:
            return {}, f"malformed Dial line: {name} value {val!r} is not a number (want 1-3)"
        if not 1 <= n <= 3:
            return {}, f"malformed Dial line: {name} value {n} is out of range 1-3"
        dials[name] = n
    if not dials:
        return {}, "malformed Dial line: no ENERGY/RHYTHM/MOTION value found"
    return dials, ""


def measure_rhythm(html_text):
    kinds = section_kinds(html_text)
    _, findings = analyze_structure([("build.html", html_text)])
    uni = {k for k in UNIFORMITY_KEYS if any(k in f for f in findings)}
    return len(set(kinds)), uni


def _parse_color(value):
    m = RGB_RX.search(value)
    if m:
        return tuple(int(v) for v in m.groups())
    m = HEX_RX.search(value)
    if m:
        h = m.group(1)
        if len(h) == 3:
            h = "".join(c * 2 for c in h)
        return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
    return None


def measure_energy(styles_text):
    """Return (ratio, focal_count, accent_count) from a rendered-styles
    inventory, or None when the inventory has no font-size data."""
    sizes = {}
    for m in SIZE_RX.finditer(styles_text):
        sizes[float(m.group(1))] = int(m.group(2))
    if not sizes:
        return None
    modal = max(sizes, key=lambda s: sizes[s])
    top = max(sizes)
    ratio = top / modal if modal else 0.0
    focal = sizes[top]
    colors = []
    for m in COLOR_RX.finditer(styles_text):
        rgb = _parse_color(m.group(1))
        if rgb is not None:
            colors.append((m.group(1).strip(), int(m.group(2)), rgb))
    backgrounds = []
    for m in BG_RX.finditer(styles_text):
        rgb = _parse_color(m.group(1))
        if rgb is not None:
            backgrounds.append((m.group(1).strip(), int(m.group(2)), rgb))
    # An accent is a saturated color used on a few elements (1-5) as
    # text OR as a background block, excluding the dominant text color
    # and the dominant ground color. A single accent button is an
    # accent; a page whose only saturated color is its ground is not.
    modal_color = max(colors, key=lambda c: c[1])[0] if colors else None
    modal_bg = max(backgrounds, key=lambda c: c[1])[0] if backgrounds else None
    accents = 0
    for value, count, (r, g, b) in colors + backgrounds:
        if value in (modal_color, modal_bg) or not 1 <= count <= 5:
            continue
        _, sat, _ = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
        if sat > 0.35:
            accents += 1
    return ratio, focal, accents


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--html", default="")
    ap.add_argument("--rendered", default="")
    ap.add_argument("--styles", default="")
    ap.add_argument("--motion", default="")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    design = os.path.join(args.project, "DESIGN.md")
    results = {}

    def fail(msg):
        print(f"dial check: FAIL - {msg}")
        return 2

    if not os.path.isfile(design):
        print("dial check: no DESIGN.md - dial check skipped (declare "
              "`Dial: ENERGY n / RHYTHM n / MOTION n` to enable it)")
        return 0
    text = open(design, encoding="utf-8", errors="replace").read()
    dials, malformed = parse_dials(text)
    if malformed:
        return fail(malformed)
    if not dials:
        print("dial check: no dials declared in DESIGN.md - dial check skipped "
              "(declare `Dial: ENERGY n / RHYTHM n / MOTION n` to enable it)")
        return 0

    html_path = ""
    for cand in (args.rendered, args.html):
        if cand and os.path.isfile(cand):
            html_path = cand
            break
    html_text = ""
    if html_path:
        html_text = open(html_path, encoding="utf-8", errors="replace").read()

    motion = None
    if args.motion:
        if not os.path.isfile(args.motion):
            print(f"dial check: infra error - motion file not found: {args.motion}")
            return 1
        try:
            motion = json.load(open(args.motion, encoding="utf-8"))
        except (json.JSONDecodeError, ValueError):
            print(f"dial check: infra error - motion file is not JSON: {args.motion}")
            return 1

    styles_text = ""
    if args.styles:
        if not os.path.isfile(args.styles):
            print(f"dial check: infra error - styles file not found: {args.styles}")
            return 1
        styles_text = open(args.styles, encoding="utf-8", errors="replace").read()

    failed = []
    warned = []
    skipped = []

    def verdict(dial, status, detail):
        print(f"  {status}  {dial} - {detail}")
        results[dial.split()[0]] = {"status": status, "detail": detail}
        if status == "FAIL":
            failed.append(dial)
        elif status == "WARN":
            warned.append(dial)
        elif status == "SKIP":
            skipped.append(dial)

    # RHYTHM: section variety on the rendered DOM when available,
    # otherwise on the source (JS-injected sections are missed there).
    if "RHYTHM" in dials:
        n = dials["RHYTHM"]
        if not html_text:
            verdict(f"RHYTHM {n}", "SKIP", "no HTML to measure (pass --html or --rendered)")
        else:
            distinct, uni = measure_rhythm(html_text)
            results["rhythm"] = {"distinct_kinds": distinct,
                                 "uniformity": sorted(uni)}
            uni_txt = f"{len(uni)} uniformity findings" if uni else "no uniformity findings"
            if n == 3:
                if uni or distinct <= 2:
                    verdict(f"RHYTHM {n}", "FAIL",
                            f"declared varied, built uniform: {distinct} distinct kinds, {uni_txt}")
                else:
                    verdict(f"RHYTHM {n}", "PASS",
                            f"{distinct} distinct kinds, {uni_txt}")
            elif n == 2:
                if "metronome sections" in uni and "flat background" in uni:
                    verdict(f"RHYTHM {n}", "FAIL",
                            f"declared varied-with-pauses, built fully uniform: {uni_txt}")
                elif uni:
                    verdict(f"RHYTHM {n}", "WARN",
                            f"one uniformity finding on a dial-2 build: {', '.join(sorted(uni))}")
                else:
                    verdict(f"RHYTHM {n}", "PASS",
                            f"{distinct} distinct kinds, {uni_txt}")
            else:
                if distinct >= 6 and not uni:
                    verdict(f"RHYTHM {n}", "WARN",
                            f"declared calm, built varied: {distinct} distinct kinds")
                else:
                    verdict(f"RHYTHM {n}", "PASS",
                            f"{distinct} distinct kinds, {uni_txt}")

    # MOTION: counts from the rendered page only. Without a motion
    # probe (source-only mode) the dial cannot be measured, so it is
    # skipped with a note, never guessed from source.
    if "MOTION" in dials:
        n = dials["MOTION"]
        if motion is None:
            verdict(f"MOTION {n}", "SKIP", "no motion probe (render required)")
        else:
            animated = motion.get("animated", 0)
            animations = motion.get("animations", 0)
            scroll = motion.get("scrollDriven", 0)
            results["motion"] = {"animated": animated, "animations": animations,
                                 "scrollDriven": scroll,
                                 "reducedHonored": motion.get("reducedHonored")}
            counts = f"animated {animated}, animations {animations}, scroll-driven {scroll}"
            if n == 1:
                if scroll >= 1:
                    verdict(f"MOTION {n}", "FAIL",
                            f"declared hover-only, built scroll-driven motion: {counts}")
                elif animated == 0:
                    verdict(f"MOTION {n}", "WARN",
                            f"declared hover-only, nothing transitions: {counts}")
                else:
                    verdict(f"MOTION {n}", "PASS", counts)
            elif n == 2:
                if animated == 0:
                    verdict(f"MOTION {n}", "FAIL",
                            f"declared scroll-reveal/transitions, built static: {counts}")
                elif animations == 0:
                    verdict(f"MOTION {n}", "WARN",
                            f"transitions only, no animations: {counts}")
                else:
                    verdict(f"MOTION {n}", "PASS", counts)
            else:
                if scroll == 0 and animations < 5:
                    verdict(f"MOTION {n}", "FAIL",
                            f"declared choreography, built near-static: {counts}")
                else:
                    verdict(f"MOTION {n}", "PASS", counts)

    # ENERGY: type hierarchy + deliberate accent from the rendered
    # styles inventory. Without it (source-only mode) the dial cannot
    # be measured, so it is skipped with a note.
    if "ENERGY" in dials:
        n = dials["ENERGY"]
        if not styles_text:
            verdict(f"ENERGY {n}", "SKIP", "no styles inventory (render required)")
        else:
            measured = measure_energy(styles_text)
            if measured is None:
                verdict(f"ENERGY {n}", "SKIP", "styles inventory has no font-size data")
            else:
                ratio, focal, accents = measured
                results["energy"] = {"ratio": round(ratio, 2), "focal_count": focal,
                                     "accent_count": accents}
                detail = (f"type ratio {ratio:.2f}, focal {focal} element(s) at max size, "
                          f"{accents} deliberate accent(s)")
                if n == 3:
                    if ratio < 2.5:
                        verdict(f"ENERGY {n}", "FAIL",
                                f"declared bold, built flat: {detail}")
                    elif focal > 2 or accents == 0:
                        verdict(f"ENERGY {n}", "WARN",
                                f"bold ratio but no single focal or no accent: {detail}")
                    else:
                        verdict(f"ENERGY {n}", "PASS", detail)
                elif n == 2:
                    if ratio < 1.8:
                        verdict(f"ENERGY {n}", "WARN",
                                f"flat hierarchy for a dial-2 build: {detail}")
                    else:
                        verdict(f"ENERGY {n}", "PASS", detail)
                else:
                    if ratio >= 3.0:
                        verdict(f"ENERGY {n}", "WARN",
                                f"declared calm, built loud: {detail}")
                    else:
                        verdict(f"ENERGY {n}", "PASS", detail)

    for name in ("RHYTHM", "MOTION", "ENERGY"):
        if name not in dials:
            verdict(f"{name}", "SKIP", "not declared in DESIGN.md")

    if args.json:
        print(json.dumps({"dials": dials, "results": results,
                          "failed": failed, "warned": warned,
                          "skipped": skipped}, indent=2))
    else:
        parts = []
        if failed:
            parts.append(f"{len(failed)} failed ({', '.join(failed)})")
        if warned:
            parts.append(f"{len(warned)} warned ({', '.join(warned)})")
        if skipped:
            parts.append(f"{len(skipped)} skipped ({', '.join(skipped)})")
        print("dial check: " + ("; ".join(parts) if parts else "all declared dials pass"))
    return 2 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
