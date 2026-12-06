#!/usr/bin/env python3
"""dial_check.py - liveliness dials declared in DESIGN.md, measured on the build.

A DESIGN.md may declare three dials, each 1-3:

    Dial: ENERGY 2 / RHYTHM 3 / MOTION 1

and any of five levers, one per line:

    Lever: one focal point per screen
    Lever: one deliberate accent
    Lever: whitespace as structure
    Lever: hierarchical contrast
    Lever: identity motif

The dials are a direction record, not a vibe: the gate measures the
build against what was declared, per dial, with the same tools the
other gates already use:

  RHYTHM - section variety, reused from deep_scan.analyze_structure:
           the four uniformity findings (metronome sections, uniform
           section rhythm, stamped section headers, flat background)
           plus the count of distinct section kinds, plus spacing and
           layout variety from the dial_motion.mjs section summary
           (distinct padding-top values, distinct display values,
           full-bleed sections with a constrained child).
  MOTION  - motion actually shipped, from dial_motion.mjs on the
           rendered page: transitions, animations, scroll-driven
           motion (animation-timeline scroll/view or fixed
           background), sticky pins, scroll-snap containers, and
           distinct animation names. Parallax/pin driven by JS scroll
           listeners cannot be counted from computed style and is NOT
           measured.
  ENERGY  - type hierarchy and deliberate accent, from the rendered
           styles inventory (render_dump.mjs): max/modal font-size
           ratio, hierarchy steps (distinct sizes above the modal
           size), focal singleness (elements at the max size), and
           accent discipline (distinct hues among saturated colors
           used on 1-5 elements).

Only declared dials are checked; an undeclared dial is SKIPped
per-dial, never defaulted. No Dial line at all means the whole step
is SKIPped with a note - a build without declared dials is not
failed for it, and no silent default is invented. A malformed Dial
line (value outside 1-3, or not a number) is a FAIL: a broken
direction record is an error, like a wrong token.

Levers are self-chosen strictness: declaring a lever opts into a
tighter check on that signal, and a declared lever that is broken
is a broken promise, like a dial mismatch. focal and accent FAIL
in v1; whitespace and hierarchy are WARN-only in v1; motif is a
declared direction with no measurement and is never failed. An
unknown lever is recorded in the output, never failed. A lever
whose signal cannot be measured (no render) is SKIPped, never
failed. Lever findings waive as LEVER-FOCAL / LEVER-ACCENT /
LEVER-WHITESPACE / LEVER-HIERARCHY (step 2c).

Dials as counterweight (2026-12-06): a build whose three dials are
all declared AND all PASS (not SKIP) with no lever FAIL may use
that as an alternative leg for the evidence-mass requirement in
ship_gate step 5b1 - the only credit dials give, and it never moves
any detector/deep_scan/divergence/convergence bar. See
references/gates.md and ship_gate.py block 5b1.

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
Calibration 2026-12-06 (dials as counterweight; measured
2026-12-06, 35-file corpus, render path; dials declared 3/3/3 on
every fixture so each bar is measured on both sides; see
references/gates.md for the full table). ENERGY 3 ratio bar 2.5:
FAIL side flat 1.50, tidiness-messy 1.00, dark-instrument 1.00,
clean-modern 2.27, clean-sample 2.00, slop-sample 2.00; PASS side
bold 3.50, vibe-fixed 2.59, saas-2026 3.25, modern-popular 3.25,
midband 2.59, saas-landing 3.50, fintech-soft 3.00. ENERGY steps
WARN (steps < 2): only one-step (steps 1, ratio 4.0) on the WARN
side vs 2-4 on the PASS side — stays WARN-only, the gap rests on
one fixture. ENERGY hues WARN (hues 0 or >= 3): sprawl 4,
rich/agency-dark/copy-lint-sample 0 vs 1-2 on nine PASS fixtures
— stays WARN-only. Accent lever FAIL kept: discipline band 1-2
(nine fixtures), 0-side three fixtures, >= 3-side sprawl (4
hues, unambiguous sprawl; no fixture at 3). RHYTHM 3 refined bar
(kinds <= 2 AND paddingBuckets <= 2): two-kinds (pb 4) PASS vs
two-kinds-flat (pb 1) FAIL, gap pb 2-4; every other kinds <= 2
fixture measures pb 0-2 and FAILs. MOTION 3 FAIL (scroll 0 AND
animations < 5): only rich (scroll 2) and varied (animations 5)
PASS; sticky fixture pins 2, scrollDriven 0, scrollLinked 2 —
pins are not choreography. MOTION variety WARN (animations >= 3,
one name): only rich (7 animations, 1 name). MOTION scroll-link
WARN (animations >= 5, scrollLinked 0): no corpus fixture
triggers it — it stays WARN-only, untriggered. Render flake:
vibe-sample failed to render in this run (Tailwind CDN stall,
known); its RHYTHM source-only is 6 kinds, 0 uniformity
(2026-12-05). deep_scan on the corpus is unchanged by this
slice (the render_dump inventory change was reverted — the
padding signal comes from the motion section summary, not the
inventory — because the new inventory lines moved deep_scan
scores on 3/26 corpus files).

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
LEVER_RX = re.compile(r"(?im)^\s*[-*]?\s*lever:\s*(.+)$")
# Lever names are normalized by keyword so the full phrase and the
# short name both work: "one focal point per screen" and "focal".
LEVER_ALIASES = (("focal", "focal"), ("accent", "accent"),
                 ("whitespace", "whitespace"), ("hierarch", "hierarchy"),
                 ("motif", "motif"))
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


def parse_levers(text):
    """Return (levers, unknown). levers is the list of known lever
    names declared, in order; unknown is the raw text of Lever lines
    that match no known lever (recorded, never failed)."""
    levers = []
    unknown = []
    for m in LEVER_RX.finditer(text):
        val = m.group(1).strip()
        hit = None
        for key, name in LEVER_ALIASES:
            if key in val.lower():
                hit = name
                break
        if hit:
            if hit not in levers:
                levers.append(hit)
        else:
            unknown.append(val)
    return levers, unknown


def measure_rhythm(html_text, sections=None, viewport_width=None):
    """Return a dict of RHYTHM signals. kinds/uniformity come from the
    HTML (source or rendered); padding_buckets / display_mix /
    full_bleed come from the dial_motion.mjs section summary and are
    None without a render (source-only mode: spacing/layout signals
    are skipped with a note, never guessed)."""
    kinds = section_kinds(html_text)
    _, findings = analyze_structure([("build.html", html_text)])
    uni = {k for k in UNIFORMITY_KEYS if any(k in f for f in findings)}
    out = {"distinct_kinds": len(set(kinds)), "uniformity": sorted(uni),
           "padding_buckets": None, "display_mix": None, "full_bleed": None}
    if sections is not None:
        out["padding_buckets"] = len({s.get("paddingTop") for s in sections})
        out["display_mix"] = len({s.get("display") for s in sections})
        if viewport_width:
            out["full_bleed"] = sum(
                1 for s in sections
                if (s.get("width") or 0) >= 0.95 * viewport_width
                and s.get("hasConstrainedChild"))
        else:
            out["full_bleed"] = 0
    return out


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


def _hue_bin(rgb):
    """Hue bucket (30 degrees) of an RGB triple, for accent discipline:
    near-identical hues must not count as different accents."""
    r, g, b = rgb
    h, _, _ = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
    return int(h * 12) % 12


def measure_energy(styles_text):
    """Return a dict of ENERGY signals from a rendered-styles
    inventory, or None when the inventory has no font-size data.
    steps = distinct font sizes above the modal size (a real scale
    has several; one giant headline + body has one). hues = distinct
    hue bins among the accent colors (one deliberate accent is 1-2
    hues; five different hues is sprawl, not an accent)."""
    sizes = {}
    for m in SIZE_RX.finditer(styles_text):
        sizes[float(m.group(1))] = int(m.group(2))
    if not sizes:
        return None
    modal = max(sizes, key=lambda s: sizes[s])
    top = max(sizes)
    ratio = top / modal if modal else 0.0
    focal = sizes[top]
    steps = len([s for s in sizes if s > modal])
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
    accent_hues = set()
    for value, count, (r, g, b) in colors + backgrounds:
        if value in (modal_color, modal_bg) or not 1 <= count <= 5:
            continue
        _, sat, _ = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
        if sat > 0.35:
            accents += 1
            accent_hues.add(_hue_bin((r, g, b)))
    return {"ratio": round(ratio, 2), "steps": steps, "focal_count": focal,
            "accent_count": accents, "accent_hues": len(accent_hues)}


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
    levers, unknown_levers = parse_levers(text)
    if not dials and not levers:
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

    # Measured signals are computed once, independent of which dials
    # are declared: lever checks reuse them (a lever may be declared
    # without its dial), and the --json output reports them all.
    sections = motion.get("sections") if motion else None
    viewport_width = motion.get("viewportWidth") if motion else None
    rhythm_measured = measure_rhythm(html_text, sections, viewport_width) if html_text else None
    energy_measured = measure_energy(styles_text) if styles_text else None

    failed = []
    warned = []
    skipped = []

    def verdict(dial, status, detail, measured=None):
        print(f"  {status}  {dial} - {detail}")
        entry = {"status": status, "detail": detail}
        if measured is not None:
            entry["measured"] = measured
        results[dial.split()[0]] = entry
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
        if not html_text or rhythm_measured is None:
            verdict(f"RHYTHM {n}", "SKIP", "no HTML to measure (pass --html or --rendered)")
        else:
            distinct = rhythm_measured["distinct_kinds"]
            uni = set(rhythm_measured["uniformity"])
            pb = rhythm_measured["padding_buckets"]
            dm = rhythm_measured["display_mix"]
            fb = rhythm_measured["full_bleed"]
            results["rhythm"] = rhythm_measured
            uni_txt = f"{len(uni)} uniformity findings" if uni else "no uniformity findings"
            spacing_txt = (f", {pb} padding buckets, {dm} displays, {fb} full-bleed"
                           if pb is not None else ", spacing/layout unmeasured (source-only)")
            base = f"{distinct} distinct kinds, {uni_txt}{spacing_txt}"
            if n == 3:
                # Refined bar (2026-12-06, hypothesis until the
                # calibration run confirms a clean gap): kinds <= 2
                # FAILs only with flat spacing too (paddingBuckets
                # <= 2); a 2-kind page with varied spacing is not
                # uniform. Without a render the old bar applies
                # (paddingBuckets unknown).
                flat = distinct <= 2 and (pb is None or pb <= 2)
                if uni or flat:
                    verdict(f"RHYTHM {n}", "FAIL",
                            f"declared varied, built uniform: {base}", rhythm_measured)
                elif dm == 1 and fb == 0:
                    verdict(f"RHYTHM {n}", "WARN",
                            f"varied kinds but one-column layout throughout: {base}",
                            rhythm_measured)
                else:
                    verdict(f"RHYTHM {n}", "PASS", base, rhythm_measured)
            elif n == 2:
                if "metronome sections" in uni and "flat background" in uni:
                    verdict(f"RHYTHM {n}", "FAIL",
                            f"declared varied-with-pauses, built fully uniform: {uni_txt}",
                            rhythm_measured)
                elif uni:
                    verdict(f"RHYTHM {n}", "WARN",
                            f"one uniformity finding on a dial-2 build: {', '.join(sorted(uni))}",
                            rhythm_measured)
                elif pb is not None and pb <= 1:
                    verdict(f"RHYTHM {n}", "WARN",
                            f"declared varied-with-pauses, one padding everywhere: {base}",
                            rhythm_measured)
                else:
                    verdict(f"RHYTHM {n}", "PASS", base, rhythm_measured)
            else:
                if distinct >= 6 and not uni:
                    verdict(f"RHYTHM {n}", "WARN",
                            f"declared calm, built varied: {distinct} distinct kinds",
                            rhythm_measured)
                else:
                    verdict(f"RHYTHM {n}", "PASS", base, rhythm_measured)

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
            pins = motion.get("pins", 0)
            snap = motion.get("snapContainers", 0)
            names = motion.get("animationNames")
            scroll_linked = motion.get("scrollLinked")
            if scroll_linked is None:
                scroll_linked = scroll + pins + snap
            measured = {"animated": animated, "animations": animations,
                        "scrollDriven": scroll, "pins": pins,
                        "snapContainers": snap, "animationNames": names,
                        "scrollLinked": scroll_linked,
                        "reducedHonored": motion.get("reducedHonored")}
            results["motion"] = measured
            counts = (f"animated {animated}, animations {animations}, scroll-driven {scroll}, "
                      f"pins {pins}, snap {snap}, names {names}, scroll-linked {scroll_linked}")
            if n == 1:
                if scroll >= 1:
                    verdict(f"MOTION {n}", "FAIL",
                            f"declared hover-only, built scroll-driven motion: {counts}", measured)
                elif animated == 0:
                    verdict(f"MOTION {n}", "WARN",
                            f"declared hover-only, nothing transitions: {counts}", measured)
                else:
                    verdict(f"MOTION {n}", "PASS", counts, measured)
            elif n == 2:
                if animated == 0:
                    verdict(f"MOTION {n}", "FAIL",
                            f"declared scroll-reveal/transitions, built static: {counts}", measured)
                elif animations == 0:
                    verdict(f"MOTION {n}", "WARN",
                            f"transitions only, no animations: {counts}", measured)
                else:
                    verdict(f"MOTION {n}", "PASS", counts, measured)
            else:
                if scroll == 0 and animations < 5:
                    verdict(f"MOTION {n}", "FAIL",
                            f"declared choreography, built near-static: {counts}", measured)
                elif names is not None and animations >= 3 and names == 1:
                    verdict(f"MOTION {n}", "WARN",
                            f"one choreography repeated, not varied: {counts}", measured)
                elif animations >= 5 and scroll_linked == 0:
                    verdict(f"MOTION {n}", "WARN",
                            f"choreography with no scroll link at all: {counts}", measured)
                else:
                    verdict(f"MOTION {n}", "PASS", counts, measured)

    # ENERGY: type hierarchy + deliberate accent from the rendered
    # styles inventory. Without it (source-only mode) the dial cannot
    # be measured, so it is skipped with a note.
    if "ENERGY" in dials:
        n = dials["ENERGY"]
        if not styles_text:
            verdict(f"ENERGY {n}", "SKIP", "no styles inventory (render required)")
        elif energy_measured is None:
            verdict(f"ENERGY {n}", "SKIP", "styles inventory has no font-size data")
        else:
            ratio = energy_measured["ratio"]
            steps = energy_measured["steps"]
            focal = energy_measured["focal_count"]
            accents = energy_measured["accent_count"]
            hues = energy_measured["accent_hues"]
            results["energy"] = energy_measured
            detail = (f"type ratio {ratio:.2f}, {steps} hierarchy steps, "
                      f"focal {focal} element(s) at max size, "
                      f"{accents} deliberate accent(s), {hues} accent hue(s)")
            if n == 3:
                if ratio < 2.5:
                    verdict(f"ENERGY {n}", "FAIL",
                            f"declared bold, built flat: {detail}", energy_measured)
                elif steps < 2 or focal > 2 or hues == 0 or hues >= 3:
                    verdict(f"ENERGY {n}", "WARN",
                            f"bold ratio but a thin scale, split focal, or undisciplined accent: {detail}",
                            energy_measured)
                else:
                    verdict(f"ENERGY {n}", "PASS", detail, energy_measured)
            elif n == 2:
                if ratio < 1.8:
                    verdict(f"ENERGY {n}", "WARN",
                            f"flat hierarchy for a dial-2 build: {detail}", energy_measured)
                else:
                    verdict(f"ENERGY {n}", "PASS", detail, energy_measured)
            else:
                if ratio >= 3.0:
                    verdict(f"ENERGY {n}", "WARN",
                            f"declared calm, built loud: {detail}", energy_measured)
                else:
                    verdict(f"ENERGY {n}", "PASS", detail, energy_measured)

    for name in ("RHYTHM", "MOTION", "ENERGY"):
        if name not in dials:
            verdict(f"{name}", "SKIP", "not declared in DESIGN.md")

    # Levers: self-chosen strictness on the measured signals. A
    # declared lever that is broken is a broken promise (FAIL for
    # focal/accent); whitespace/hierarchy are WARN-only in v1;
    # motif has no measurement and is never failed. A lever whose
    # signal cannot be measured is SKIPped, never failed.
    lever_results = {}
    if levers:
        def lever_verdict(name, status, detail):
            print(f"  {status}  LEVER-{name.upper()} - {detail}")
            lever_results[name] = {"status": status, "detail": detail}
            if status == "FAIL":
                failed.append(f"LEVER-{name.upper()}")
            elif status == "WARN":
                warned.append(f"LEVER-{name.upper()}")
            elif status == "SKIP":
                skipped.append(f"LEVER-{name.upper()}")

        for name in levers:
            if name == "focal":
                if energy_measured is None:
                    lever_verdict(name, "SKIP", "no styles inventory (render required)")
                elif energy_measured["focal_count"] > 1:
                    # "One focal point per screen" is literal: two
                    # elements at the max size break the promise.
                    # (Design section 4.2 writes the signal as
                    # "focal count <= 2", the ENERGY 3 WARN
                    # threshold, but section 6.2's fixture and
                    # section 10 probe 2 both require two max-size
                    # focals to FAIL the lever; the stricter reading
                    # is the one the tests enforce.)
                    lever_verdict(name, "FAIL",
                                  f"declared one focal point, built "
                                  f"{energy_measured['focal_count']} elements at max size")
                else:
                    lever_verdict(name, "PASS", "one focal point")
            elif name == "accent":
                if energy_measured is None:
                    lever_verdict(name, "SKIP", "no styles inventory (render required)")
                elif energy_measured["accent_hues"] == 0 or energy_measured["accent_hues"] >= 3:
                    lever_verdict(name, "FAIL",
                                  f"declared one deliberate accent, built "
                                  f"{energy_measured['accent_hues']} accent hue(s)")
                else:
                    lever_verdict(name, "PASS",
                                  f"{energy_measured['accent_hues']} accent hue(s)")
            elif name == "whitespace":
                pb = rhythm_measured["padding_buckets"] if rhythm_measured else None
                if pb is None:
                    lever_verdict(name, "SKIP", "no section summary (render required)")
                elif pb < 3:
                    lever_verdict(name, "WARN",
                                  f"declared whitespace as structure, built {pb} padding bucket(s)")
                else:
                    lever_verdict(name, "PASS", f"{pb} padding buckets")
            elif name == "hierarchy":
                if energy_measured is None:
                    lever_verdict(name, "SKIP", "no styles inventory (render required)")
                elif energy_measured["steps"] < 2:
                    lever_verdict(name, "WARN",
                                  f"declared hierarchical contrast, built "
                                  f"{energy_measured['steps']} hierarchy step(s)")
                else:
                    lever_verdict(name, "PASS", f"{energy_measured['steps']} hierarchy steps")
            elif name == "motif":
                lever_verdict(name, "SKIP",
                              "identity motif is a declared direction, not measured (this slice)")
    if unknown_levers:
        print(f"  note: unknown lever(s) recorded, not checked: {', '.join(unknown_levers)}")
    if lever_results:
        results["levers"] = lever_results
    if unknown_levers:
        results["unknown_levers"] = unknown_levers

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
