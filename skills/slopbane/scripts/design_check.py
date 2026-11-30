#!/usr/bin/env python3
"""Design rules checker: the measurable half of references/design-rules.md.

Checks:
  spacing-off-scale   margin/padding/gap values not on the 4px scale
  line-height-tight   line-height under 1.35 on text rules
  uppercase-no-tracking  text-transform uppercase without letter-spacing
  heading-order       skipped heading levels or more than one h1
  touch-target-small  button/input estimated height under 40px
  contrast-pair       color + background in one rule below WCAG ratio
  hover-feedback-missing  interactive rules styled with no :hover/:focus-visible
  rhythm-flat         spacing values collapse to one or two values (metronome)
  flat-type-hierarchy type sizes form no hierarchy (every step under 1.25x)
  extreme-negative-tracking  letter-spacing tightened past -0.02em
  justified-no-hyphens  justified text without hyphens (rivers of white)
  cramped-padding     text container padding under 8px
Exit 0 clean, 2 findings. Stdlib only.
"""
import argparse
import bisect
import os
import re
import sys

EXTS = (".css", ".scss", ".html", ".htm", ".jsx", ".tsx", ".vue", ".svelte")
SPACING = re.compile(r"\b(margin|padding|gap|row-gap|column-gap)(-(top|bottom|left|right))?\s*:\s*([^;}{]+)")
PXVAL = re.compile(r"(-?\d+(?:\.\d+)?)px")
LINEH = re.compile(r"line-height\s*:\s*([\d.]+)")
UPPER = re.compile(r"text-transform\s*:\s*uppercase")
TRACKING = re.compile(r"letter-spacing\s*:")
HEADING = re.compile(r"<h([1-6])\b", re.IGNORECASE)
BTN_SEL = re.compile(r"\b(button|\.btn|input|select|textarea)", re.IGNORECASE)
COLOR = re.compile(r"(?<![-\w])color\s*:\s*(#[0-9a-fA-F]{6})")
BG = re.compile(r"background(?:-color)?\s*:\s*(#[0-9a-fA-F]{6})")
FONTSZ = re.compile(r"font-size\s*:\s*([\d.]+)px")
CLAMPMAX = re.compile(r"font-size\s*:\s*clamp\([^)]*?([\d.]+)px\s*\)")
PADV = re.compile(r"padding\s*:\s*([\d.]+)px(?:\s+[\d.]+px)?")


def lum(hexs):
    c = [int(hexs[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def ratio(a, b):
    la, lb = lum(a), lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def apca_lc(fg, bg):
    """APCA 0.98G Lc for fg text on bg (hex strings). |Lc| >= 75 body, >= 45 UI."""
    def rgb(h):
        h = h.lstrip("#")
        if len(h) == 3:
            h = "".join(c * 2 for c in h)
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    def y(c):
        r, g, b = (v / 255.0 for v in c)
        yy = (r ** 2.4) * 0.2126729 + (g ** 2.4) * 0.7151522 + (b ** 2.4) * 0.0721750
        if yy <= 0.022:
            yy += (0.022 - yy) ** 1.414
        return yy
    txt_y, bg_y = y(rgb(fg)), y(rgb(bg))
    if abs(bg_y - txt_y) < 0.0005:
        return 0.0
    if bg_y > txt_y:
        sapc = (bg_y ** 0.56 - txt_y ** 0.57) * 1.14
        return 0.0 if sapc < 0.1 else (sapc - 0.027) * 100
    sapc = (bg_y ** 0.65 - txt_y ** 0.62) * 1.14
    return 0.0 if sapc > -0.1 else (sapc + 0.027) * 100


def check_file(path, text):
    out = []
    lines = text.splitlines()
    # Newline offsets for O(log n) line lookup; text.count per finding is
    # quadratic on large files. CSS blocks are collected once: running
    # brace-matching regexes with nested [^{}]* quantifiers over the full
    # text backtracks catastrophically on JS-heavy files.
    nl = [i for i, c in enumerate(text) if c == "\n"]

    def line_of(pos):
        return bisect.bisect_left(nl, pos) + 1

    # Linear scan with the same semantics as the BLOCK regex (innermost
    # brace pairs, selector = text since the previous brace). The regex
    # itself is quadratic on long brace-free stretches of HTML/JS.
    blocks = []
    pos = 0
    last_brace = -1
    n = len(text)
    while pos < n:
        i = text.find("{", pos)
        if i < 0:
            break
        j = text.find("}", i + 1)
        if j < 0:
            break
        k = text.find("{", i + 1)
        if 0 <= k < j:
            last_brace = i
            pos = i + 1
            continue
        blocks.append((text[last_brace + 1:i], text[i + 1:j], last_brace + 1))
        last_brace = j
        pos = j + 1

    off = 0
    total_sp = 0
    distinct_sp = set()
    for m in SPACING.finditer(text):
        for v in PXVAL.findall(m.group(4)):
            total_sp += 1
            distinct_sp.add(v)
            if float(v) % 4 != 0:
                off += 1
    if total_sp >= 10 and off / total_sp > 0.25:
        out.append((1, "spacing-off-scale", f"{off}/{total_sp} spacing values off the 4px scale"))
    if total_sp >= 8 and len(distinct_sp) <= 2:
        out.append((1, "rhythm-flat",
                    f"{total_sp} spacing values collapse to {len(distinct_sp)} distinct value(s); sections breathe by content, not by metronome"))
    for selector, body, start in blocks:
        lh = LINEH.search(body)
        if lh and float(lh.group(1)) < 1.35:
            fs = FONTSZ.search(body)
            cm = CLAMPMAX.search(body)
            big = (fs and float(fs.group(1)) >= 24) or (cm and float(cm.group(1)) >= 24)
            is_heading = bool(re.search(r"\bh[1-6]\b", selector))
            if not is_heading and not big:
                out.append((line_of(start), "line-height-tight", f"line-height {lh.group(1)} under 1.35"))
        if UPPER.search(body) and not TRACKING.search(body):
            out.append((line_of(start), "uppercase-no-tracking", "uppercase text without letter-spacing"))
        fg, bg = COLOR.search(body), BG.search(body)
        if fg and bg:
            r = ratio(fg.group(1), bg.group(1))
            lc = abs(apca_lc(fg.group(1), bg.group(1)))
            if r < 4.5:
                out.append((line_of(start), "contrast-pair", f"{fg.group(1)} on {bg.group(1)} = {r:.1f}:1 WCAG, APCA Lc {lc:.0f}, under 4.5"))
            elif lc < 45:
                out.append((line_of(start), "contrast-apca", f"{fg.group(1)} on {bg.group(1)} passes WCAG {r:.1f}:1 but APCA Lc {lc:.0f} under 45 - saturated-color trap"))
    heads = [int(h) for h in HEADING.findall(text)]
    if heads:
        if heads.count(1) > 1:
            out.append((1, "heading-order", f"{heads.count(1)} h1 elements; one page, one h1"))
        prev = 0
        for h in heads:
            if prev and h > prev + 1:
                out.append((1, "heading-order", f"heading level skips h{prev} -> h{h}"))
                break
            prev = h
    interactive_rules = 0
    for selector, body, start in blocks:
        if not BTN_SEL.search(selector):
            continue
        interactive_rules += 1
        fs = FONTSZ.search(body)
        pad = PADV.search(body)
        if fs and pad:
            est = float(fs.group(1)) * 1.4 + 2 * float(pad.group(1))
            if est < 40:
                out.append((line_of(start), "touch-target-small",
                            f"control height ~{est:.0f}px under 40px (font {fs.group(1)}px, padding {pad.group(1)}px)"))
    if interactive_rules >= 2 and not re.search(r":hover|:focus-visible", text):
        out.append((1, "hover-feedback-missing",
                    f"{interactive_rules} interactive rules styled with no :hover or :focus-visible anywhere; controls must answer the pointer"))
    sizes = sorted({float(v) for v in FONTSZ.findall(text)})
    if len(sizes) >= 4:
        steps = [sizes[i + 1] / sizes[i] for i in range(len(sizes) - 1) if sizes[i] > 0]
        if steps and max(steps) < 1.25:
            out.append((1, "flat-type-hierarchy",
                        f"{len(sizes)} font sizes ({sizes[0]:.0f}-{sizes[-1]:.0f}px) with no step over 1.25x; hierarchy needs a jump the eye can rank"))
    for m in re.finditer(r"letter-spacing\s*:\s*(-[\d.]+)em", text):
        if float(m.group(1)) < -0.02:
            out.append((line_of(m.start()), "extreme-negative-tracking",
                        f"letter-spacing {m.group(1)}em tightens past legibility; display type earns -0.02em at most"))
    for selector, body, start in blocks:
        if re.search(r"text-align\s*:\s*justify", body) and not re.search(r"hyphens\s*:\s*auto", body):
            out.append((line_of(start), "justified-no-hyphens",
                        "justified text without hyphens: auto; narrow columns open rivers of white"))
        if FONTSZ.search(body):
            pad = re.search(r"(?<![-\w])padding\s*:\s*([\d.]+)px\s*;", body)
            if pad and float(pad.group(1)) < 8:
                out.append((line_of(start), "cramped-padding",
                            f"text container padding {pad.group(1)}px under 8px; text needs air from its own edge"))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+")
    args = ap.parse_args()
    total = 0
    for p in args.paths:
        files = []
        if os.path.isdir(p):
            for root, dirs, fs in os.walk(p):
                dirs[:] = [d for d in dirs if d not in ("node_modules", ".git", "dist", "build")]
                files += [os.path.join(root, f) for f in fs if f.lower().endswith(EXTS)]
        elif os.path.isfile(p):
            files = [p]
        for f in files:
            try:
                text = open(f, encoding="utf-8", errors="replace").read()
            except OSError:
                continue
            for line, rule, msg in check_file(f, text):
                print(f"{f}:{line} [{rule}] {msg}")
                total += 1
    if total == 0:
        print("design check: clean")
        return 0
    print(f"design check: {total} finding(s)")
    return 2


if __name__ == "__main__":
    sys.exit(main())
