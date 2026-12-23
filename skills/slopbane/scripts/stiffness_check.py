#!/usr/bin/env python3
"""Stiffness audit (v1.7.0): the gate measures stiffness, not just slop.

Field lesson (2026-12-10, ARANG Roastery test): a build passed every
gate - detector, deep scan, layout check, tidiness - and still read as
stiff and pasaran. v1.6.0 changed the skin, the visual system and the
section recipes, but the composition underneath stayed the same: a
linear stack of full-width sections in stock order, each one screen,
each in the same wrapper, each at the same weight, with the organising
thread arriving as separate segments instead of one continuous line.
Nothing was dominant, nothing was remembered. The gate measured slop
and never measured stiffness.

Five deterministic probes on the built HTML (source only, no browser):

  equal-cells       >=2 uniform equal-cell grids, or one with >=4 equal
                    cells - importance decided by nothing.
  header-formula    >=3 sections share one header formula (eyebrow +
                    h2, or identical h2 class) - the same header,
                    rewritten.
  uniform-weight    >=4 content sections whose weights (text + media)
                    sit within a 2.5x band - no dense view, no calm
                    view, a march.
  no-breakout       zero breakout markers anywhere (overlap, offset,
                    bleed, rotate, dominant object, or a geometric
                    break in <style>: negative margin, rotation,
                    full-bleed width, all-column span) - nothing
                    breaks the grid.
  thread-segmented  >=2 separate thread/curve fragments and no single
                    continuous thread element - the organising idea
                    diluted into segments (the ARANG lesson).
  template-skeleton the pendulum template (field lesson 2026-12-23):
                    hero checklist + filter chips + side summary card
                    on one page - refusing poster-pop installed the
                    generic calm-dark commerce skeleton instead.

No scaffold-repeat probe: the starter frame gives every section the
same `.wrap` by design, so a shared wrapper cannot be a stiffness
signal on starter projects — the other five probes carry that
weight instead (equal cells, same header, uniform weight, no
breakout, segmented thread).

Calibration examples (gate-green, eye-rejected): a coffee roastery
demo passed every gate and still read as stiff, because the
composition stayed a linear stack under a changed skin. A vinyl
collection demo passed the format gate three builds in a row while
the eye rejected a generic dashboard skeleton, a copied
prompt-tutorial concept, and a copied composition. The gate
measures patterns. The owner's eye measures the result. A green
gate is never reported as good; the build report separates the
gate result from the visual judgment (references/anti-stiffness.md).

FAIL at 3+ findings (the same bar as the rigidity rule: three or more
stiffness failures mean fix the composition, not the pixels). A
finding is a measurement with a number in its detail line, never a
vibe. Bars are calibrated on two synthetic fixtures (2026-12-10):
a linear-stack page (same wrapper, two uniform 4-card grids, one
header formula x5, no breakout, two thread fragments) scores 4
findings and FAILs; an anti-stack page (hero-object, overlap-break,
narrative-scroll beats at varied weights, unequal bento, one
continuous thread) scores 0 and PASSes. The old detector fixtures
(slop-sample, clean-modern) are not composition fixtures and are
not used for this calibration.

Usage: stiffness_check.py <html> [--json]
Exit 0 pass, 2 fail (3+ findings), 1 infra error. Stdlib only.
"""
import argparse
import json
import re
import sys
from html.parser import HTMLParser

FAIL_BAR = 3

SIZE_WORDS = ("xl", "wide", "large", "span", "big", "tall", "small", "narrow")
GRID_WORDS = ("grid", "bento", "tiles", "cards", "card-grid")
# Breakout markers in markup. "sticky" is deliberately NOT here: a
# sticky nav is the wayfinding recipe, not a break from the grid.
BREAKOUT_WORDS = ("breakout", "overlap", "offset", "bleed", "rotate",
                  "dominant", "hero-object", "overlap-break",
                  "narrative-scroll")
# Geometric break signals in <style> text: a negative margin, a
# rotation, a full-bleed width, or a grid item spanning all columns.
STYLE_BREAK_RE = re.compile(
    r"margin-(?:top|left|right|bottom)\s*:\s*-\d|"
    r"transform\s*:[^;}]*rotate\(|"
    r"width\s*:\s*100vw|"
    r"grid-column\s*:\s*1\s*/\s*-1|"
    r"calc\(\s*50%\s*-\s*50vw\s*\)")
THREAD_WORDS = ("curve", "thread", "roast-curve", "spine")
CONTINUOUS_WORDS = ("thread-continuous", "curve-main", "spine-main",
                    "thread-main", "curve-continuous")
EYEBROW_WORDS = ("eyebrow", "kicker", "label", "dateline")
CARD_WORDS = ("card", "tile", "cell", "item", "step")


def class_list(attrs):
    return attrs.get("class", "").split()


def has_word(classes, words):
    joined = " ".join(classes).lower()
    return any(w in joined for w in words)


class Section:
    def __init__(self, tag, attrs):
        self.tag = tag
        self.attrs = attrs
        self.recipe = attrs.get("data-section", "")
        self.text = 0
        self.media = 0
        self.wrapper = ""
        self.h2_class = ""
        self.eyebrow_before_h2 = False
        self._seen_eyebrow = False
        self._wrapper_set = False

    def weight(self):
        return self.text + 50 * self.media


class StiffnessParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.sections = []
        # Stack entries: (tag, attrs, section_idx or None, grid_idx or None).
        self.stack = []
        self.grids = []  # {"children": [class-string, ...]} (direct children only)
        self.breakouts = 0
        self.thread_fragments = 0
        self.thread_continuous = False
        self.check_items = 0
        self.chips = 0
        self.summary_cards = 0

    def _current_section(self):
        for _tag, _attrs, sidx, _gidx in reversed(self.stack):
            if sidx is not None:
                return self.sections[sidx]
        return None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = class_list(attrs)
        style = attrs.get("style", "")
        # Breakout markers: class/id words, negative margins, rotation.
        if has_word(classes, BREAKOUT_WORDS) or has_word(
                attrs.get("id", "").split("-"), BREAKOUT_WORDS):
            self.breakouts += 1
        elif re.search(r"margin-(top|left|right|bottom)\s*:\s*-", style) \
                or re.search(r"transform\s*:[^;]*rotate", style):
            self.breakouts += 1
        # Thread fragments vs one continuous thread element.
        if has_word(classes, THREAD_WORDS) or has_word(
                attrs.get("id", "").split("-"), THREAD_WORDS):
            self.thread_fragments += 1
        if has_word(classes, CONTINUOUS_WORDS) or has_word(
                attrs.get("id", "").split("-"), CONTINUOUS_WORDS):
            self.thread_continuous = True
        # Grid containers: record direct children classes only - a
        # child counts when its parent element is the grid itself.
        grid_idx = None
        if has_word(classes, GRID_WORDS):
            self.grids.append({"children": []})
            grid_idx = len(self.grids) - 1
        elif self.stack:
            parent_grid = self.stack[-1][3]
            if parent_grid is not None:
                self.grids[parent_grid]["children"].append(" ".join(classes))
        # Section start: <section> or any element with data-section.
        sidx = None
        if tag == "section" or "data-section" in attrs:
            self.sections.append(Section(tag, attrs))
            sidx = len(self.sections) - 1
        self.stack.append((tag, attrs, sidx, grid_idx))
        joined = " ".join(classes).lower()
        if any(w in joined for w in ("checklist", "check-item", "check_item")):
            self.check_items += 1
        if any(w in joined for w in ("chip", "filter-pill", "filter-chip")):
            self.chips += 1
        if any(w in joined for w in ("summary", "order-card", "cart-card",
                                     "checkout-card", "receipt-card")):
            self.summary_cards += 1
        sec = self._current_section()
        if sec is not None:
            if tag in ("img", "svg"):
                sec.media += 1
            if tag == "h2" and not sec.h2_class:
                sec.h2_class = " ".join(classes)
            if has_word(classes, EYEBROW_WORDS) and not sec.h2_class:
                sec._seen_eyebrow = True
                sec.eyebrow_before_h2 = True
            if not sec._wrapper_set and tag == "div" and classes:
                joined = " ".join(classes)
                if "wrap" in joined or "container" in joined:
                    sec.wrapper = joined
                    sec._wrapper_set = True

    def handle_endtag(self, tag):
        # Pop the matching open element (proper nesting keeps this LIFO).
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i]
                break

    def handle_data(self, data):
        sec = self._current_section()
        if sec is not None:
            sec.text += len(data.strip())


def check(html_path):
    """Return a list of (id, detail) findings for one HTML file."""
    text = open(html_path, encoding="utf-8", errors="replace").read()
    parser = StiffnessParser()
    parser.feed(text)
    # Geometric break signals live in <style>, not in markup: a
    # negative margin, a rotation, a full-bleed width, or a grid
    # item spanning all columns all count as one breakout marker.
    if STYLE_BREAK_RE.search(text):
        parser.breakouts += 1
    findings = []
    sections = parser.sections

    # 1. equal-cells: uniform equal-cell grids.
    uniform = []
    for g in parser.grids:
        kids = [c for c in g["children"] if c]
        if len(kids) < 3:
            continue
        modal = max(set(kids), key=kids.count)
        if kids.count(modal) == len(kids) and not any(
                w in modal for w in SIZE_WORDS):
            uniform.append(len(kids))
    if len(uniform) >= 2 or (uniform and max(uniform) >= 4):
        findings.append(("equal-cells",
                         f"{len(uniform)} uniform equal-cell grid(s): "
                         f"{uniform} cells each, no size variation"))

    # 2. header-formula: same eyebrow+h2 pattern, or identical h2 class.
    eyebrowed = sum(1 for s in sections if s.eyebrow_before_h2)
    h2s = [s.h2_class for s in sections if s.h2_class]
    if eyebrowed >= 3:
        findings.append(("header-formula",
                         f"{eyebrowed} sections share the eyebrow + h2 "
                         f"header formula"))
    elif h2s:
        modal = max(set(h2s), key=h2s.count)
        if modal and h2s.count(modal) >= 3:
            findings.append(("header-formula",
                             f"{h2s.count(modal)} sections share identical "
                             f"h2 class '{modal[:60]}'"))

    # 3. uniform-weight: content sections within a 2.5x weight band.
    content = [s for s in sections
               if s.tag not in ("header", "footer", "nav")
               and not s.recipe.startswith(("nav-", "footer-"))
               and s.weight() > 0]
    if len(content) >= 4:
        weights = sorted(s.weight() for s in content)
        lo, hi = weights[0], weights[-1]
        if lo > 0 and hi / lo < 2.5:
            findings.append(("uniform-weight",
                             f"{len(content)} content sections within "
                             f"{hi}/{lo} = {hi / lo:.1f}x weight band "
                             f"(min {lo}, max {hi}) - no dense view, no calm view"))

    # 4. no-breakout: nothing breaks the grid anywhere.
    if parser.breakouts == 0:
        findings.append(("no-breakout",
                         "no overlap/offset/bleed/rotate/dominant element "
                         "or geometric break on the page"))

    # 6. template-skeleton: hero checklist + filter chips + side
    # summary card, the generic commerce convergence pattern.
    check_glyphs = text.count("\u2713") + text.count("\u2714")
    checklist = parser.check_items >= 1 or check_glyphs >= 2
    if checklist and parser.chips >= 3 and parser.summary_cards >= 1:
        findings.append(("template-skeleton",
                         "hero checklist + "
                         f"{parser.chips} filter chips + side summary card: "
                         "the generic calm-dark commerce skeleton; derive "
                         "the layout from the product ritual instead"))

    # 5. thread-segmented: a declared thread in fragments, none continuous.
    if parser.thread_fragments >= 2 and not parser.thread_continuous:
        findings.append(("thread-segmented",
                         f"{parser.thread_fragments} separate thread/curve "
                         f"fragments, no single continuous thread element"))

    return findings, len(sections)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("html")
    ap.add_argument("--json", action="store_true",
                    help="print one JSON object to stdout")
    args = ap.parse_args()
    try:
        findings, n_sections = check(args.html)
    except OSError as e:
        print(f"stiffness check infra error: {e}")
        return 1
    if args.json:
        print(json.dumps({"sections": n_sections,
                          "findings": [{"id": fid, "detail": d}
                                       for fid, d in findings],
                          "fail_bar": FAIL_BAR}))
        return 2 if len(findings) >= FAIL_BAR else 0
    for fid, detail in findings:
        print(f"  FAIL  {fid} - {detail}")
    for fid in ("equal-cells", "header-formula",
                "uniform-weight", "no-breakout", "thread-segmented",
                "template-skeleton"):
        if fid not in {f for f, _ in findings}:
            print(f"  PASS  {fid}")
    print(f"stiffness check: {len(findings)} finding(s) "
          f"across {n_sections} sections (FAIL at {FAIL_BAR}+)")
    return 2 if len(findings) >= FAIL_BAR else 0


if __name__ == "__main__":
    sys.exit(main())
