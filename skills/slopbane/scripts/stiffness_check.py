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
  contained-hero    the clean SaaS swing (field lesson 2026-12-25):
                    a hero photo sealed in a rounded card or frame
                    inside the container, headline below it, nothing
                    bleeding or dominant. The scene is a picture of
                    a place, never a place entered.
  alternating-rows  >=3 media-plus-text rows or sections marching
                    down the page, the clean SaaS feature rhythm.
  flat-box-plan     a plan, floor plan or denah built from >=4 flat
                    room boxes with no walls, doors, furniture or
                    SVG drawing. Labelled boxes are a diagram of a
                    plan, not a physical object.
  numbered-tour     >=3 headings numbered 01/02/03 in sequence:
                    a feature tour wearing numbers, not a place.
  alternating-bands >=4 sections alternating two background
                    classes in strict rhythm.
  pill-density      >=12 pill/chip/badge elements: controls
                    sprinkled as decoration.
  identical-cards   >=6 elements sharing one card class.
  dashboard-costume >=4 panel/module/stat/dashboard surfaces on a
                    Persuade page: a dashboard in costume.
  prop-costume      props on repeated sections; identical zones,
                    container repeat, script-font sprawl, repeated
                    material gradient, category-palette centroid
                    (plant=green, finance=green/blue, coffee=brown,
                    gaming=purple) - field lesson 2026-12-25
  over-explaining   >=3 copy lines explaining the page own
                    cleverness instead of the product ritual.
  section-formula-repeat >=3 sections eyebrow+h2+paragraph+grid/card
                    in same rhythm (portfolio lesson 2026-12-25).
  physical-structure-ends physical markers concentrated in hero,
                    later sections plain: object was skin, not place.
  no-real-assets    portfolio/product page, zero/few real images,
                    fake CSS visuals (gauge/chart/graph/mockup).
  repeated-window-chrome >=4 traffic-dot/window-bar repeats.
  ai-dark-glow      navy ground + teal + amber + radial/box glow.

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
import colorsys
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
        self.has_heading = False
        self.eyebrow_before_h2 = False
        self.has_p_after_h2 = False
        self.has_grid_or_cards = False
        self.physical = 0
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
        self.seen_h1 = False
        self.contained_hero_imgs = 0
        self.room_boxes = 0
        self.plan_markers = 0
        self.svg_count = 0
        self.row_elements = 0
        self.pills = 0
        self.card_classes = {}
        self.dashboard_surfaces = 0
        self.section_bands = []
        self.props = 0
        self.zone_classes = {}
        self.img_count = 0
        self.fake_visuals = 0
        self.window_chrome = 0
        self.hero_physical = 0
        self.physical_total = 0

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
        if tag == "h1":
            self.seen_h1 = True
        if tag == "svg":
            self.svg_count += 1
        if any(w in joined for w in ("room", "ruang", "zone-box", "space-box")):
            self.room_boxes += 1
        if any(w in joined for w in ("wall", "door", "furniture", "dinding",
                                     "pintu", "perabot", "floor-plan-svg")):
            self.plan_markers += 1
        if any(w in joined for w in ("feature-row", "media-row", "split-row",
                                     "alternating", "photo-text", "text-photo")):
            self.row_elements += 1
        if any(w in joined for w in ("pill", "chip", "badge", "tag-")):
            self.pills += 1
        for c in classes:
            if "card" in c.lower():
                self.card_classes[c] = self.card_classes.get(c, 0) + 1
        if any(w in joined for w in ("panel", "module-card", "stat-card",
                                     "dashboard", "widget")):
            self.dashboard_surfaces += 1
        if any(w in joined for w in ("plank","sign","nota","receipt","pin-","tape","sticker","chalkboard","price-tag","hang-tag")):
            self.props += 1
        for c in classes:
            if any(w in c.lower() for w in ("zone","bench","bangku")):
                self.zone_classes[c] = self.zone_classes.get(c, 0) + 1
        if tag == "section":
            band = next((c for c in classes if any(
                w in c.lower() for w in
                ("dark", "light", "band", "alt", "cream", "ink"))), "")
            self.section_bands.append(band)
        if tag == "img" and not self.seen_h1:
            ancestors = " ".join(
                " ".join(class_list(a)) for _t, a, _s, _g in self.stack).lower()
            contained = any(w in ancestors for w in (
                "hero-card", "hero-frame", "hero-media", "hero-photo",
                "contained-hero", "hero-panel", "photo-card"))
            bleeding = any(w in ancestors or w in joined for w in (
                "bleed", "full-bleed", "dominant", "overlap", "hero-object"))
            if contained and not bleeding:
                self.contained_hero_imgs += 1
        if tag == "img":
            self.img_count += 1
        if any(w in joined for w in ("gauge","chart","graph","node-map","mockup","fake-screen","css-illustration","avatar-circle","sparkline")):
            self.fake_visuals += 1
        if any(w in joined for w in ("traffic","window-bar","window-chrome","mac-dots","titlebar-dots")):
            self.window_chrome += 1
        physical_words = ("desk","meja","monitor","keyboard","mug","kopi","lamp","lampu","window-scene","jendela","counter","etalase","chalkboard","tile-table","cabinet","workbench","logbook","corkboard","papan-gabus","sticky-note","rack","server-rack","floor-plan","denah","shopfront","arena-bowl","receipt","nota")
        is_physical = any(w in joined for w in physical_words)
        if is_physical:
            self.physical_total += 1
            if not self.sections:
                self.hero_physical += 1
        sec = self._current_section()
        if sec is not None:
            if is_physical:
                sec.physical += 1
            if tag == "p" and sec.has_heading:
                sec.has_p_after_h2 = True
            if any(w in joined for w in ("grid","cards","card","tiles","list-grid")):
                sec.has_grid_or_cards = True
            if tag in ("img", "svg"):
                sec.media += 1
            if tag in ("h2", "h3"):
                sec.has_heading = True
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
    # Embedded assets are not composition evidence; stripping data
    # URIs also keeps regex probes linear on showcase-sized files.
    text = re.sub(r"data:[^\"')\s]+", "data:", text)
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

    # 7. contained-hero: photo card first, headline below, no bleed.
    if parser.contained_hero_imgs >= 1 and parser.seen_h1:
        findings.append(("contained-hero",
                         "hero photo sealed in a card or frame before the "
                         "headline, no bleed or dominant scene: the page "
                         "shows a picture of a place instead of entering it"))

    # 8. alternating-rows: media-plus-text rhythm marching down.
    media_rows = sum(1 for s in content
                     if s.media >= 1 and s.has_heading and s.text >= 80)
    rows = max(media_rows, parser.row_elements)
    if rows >= 3:
        findings.append(("alternating-rows",
                         f"{rows} media-plus-text rows or sections in one "
                         "rhythm: the clean SaaS feature march; break the "
                         "rhythm with the venue, object or ritual itself"))

    # 9. flat-box-plan: labelled room boxes, no drawn plan.
    low = text.lower()
    plan_named = any(w in low for w in ("floor plan", "floorplan", "denah",
                                        "living plan", "house plan"))
    if plan_named and parser.room_boxes >= 4 and parser.svg_count == 0 \
            and parser.plan_markers == 0:
        findings.append(("flat-box-plan",
                         f"{parser.room_boxes} flat room boxes named as a "
                         "plan, no walls, doors, furniture or SVG drawing: "
                         "labelled boxes are not a physical object"))

    # 10. numbered-tour: 01/02/03 headings in sequence.
    numbered = re.findall(r"<h[23][^>]*>\s*(?:<[^>]+>\s*)?0[1-9]\b",
                          text, re.I)
    if len(numbered) >= 3:
        findings.append(("numbered-tour",
                         f"{len(numbered)} numbered section headings: "
                         "a feature tour, not a place entered"))
    # 11. alternating-bands: strict two-band rhythm.
    bands = [b for b in parser.section_bands if b]
    if len(bands) >= 4 and len(set(bands)) == 2 and all(
            bands[i] != bands[i - 1] for i in range(1, len(bands))):
        findings.append(("alternating-bands",
                         f"{len(bands)} sections alternating two "
                         "background bands in strict rhythm"))
    # 12. pill-density.
    if parser.pills >= 12:
        findings.append(("pill-density",
                         f"{parser.pills} pill/chip/badge elements: "
                         "controls sprinkled as decoration"))
    # 13. identical-cards.
    if parser.card_classes:
        modal, count = max(parser.card_classes.items(),
                           key=lambda kv: kv[1])
        if count >= 6:
            findings.append(("identical-cards",
                             f"{count} elements share card class "
                             f"'{modal[:40]}'"))
    # 14. dashboard-costume.
    if parser.dashboard_surfaces >= 4:
        findings.append(("dashboard-costume",
                         f"{parser.dashboard_surfaces} panel/module/"
                         "stat surfaces: a dashboard in costume, "
                         "not a physical place"))
    # 15. over-explaining copy.
    explain = len(re.findall(
        r"(bukan di daftar|bukan sekadar|sebelum jarimu|"
        r"yang menjawab|terjepit di|dicetak di balik|"
        r"not just a|more than just|ditempel di|dari logbook|kartu panggilan|di papan gabus|di laci meja|di atas meja ini|bukan x,? tapi)", low))
    if explain >= 3:
        findings.append(("over-explaining",
                         f"{explain} lines explaining the page own "
                         "cleverness instead of the ritual"))

    # 16. prop-costume: physical props on repeated section skeleton.
    if parser.props >= 4 and len(sections) >= 3:
        findings.append(("prop-costume",
                         f"{parser.props} physical props (plank/sign/nota/pin/tape) "
                         f"across {len(sections)} sections: props pasted on a "
                         "landing skeleton, not a place entered"))
    # 17. identical-zones.
    if parser.zone_classes:
        modal, count = max(parser.zone_classes.items(), key=lambda kv: kv[1])
        if count >= 3:
            findings.append(("identical-zones",
                             f"{count} identical zone/bench elements "
                             f"'{modal[:40]}': catalog grid in costume"))
    # 18. container-repeat: same max-width marched down page.
    widths = re.findall(r"max-width\s*:\s*(\d+px)", text)
    if widths:
        modal = max(set(widths), key=widths.count)
        if widths.count(modal) >= 3:
            findings.append(("container-repeat",
                             f"max-width {modal} repeated {widths.count(modal)}x: "
                             "one container rhythm, no place depth"))
    # 19. script-font-sprawl: handwritten accent in >2 roles.
    script = re.findall(r"([^{}]+)\{[^}]*font-family\s*:[^;}]*"
                        r"(Caveat|Pacifico|Satisfy|Shadows Into Light|"
                        r"Architects Daughter|Kalam|Patrick Hand)", text, re.I)
    if len(script) > 2:
        findings.append(("script-font-sprawl",
                         f"script font in {len(script)} roles: handmade formula, "
                         "not one hand writing labels"))
    # 20. material-repeat: same gradient material everywhere.
    grads = re.findall(r"linear-gradient\([^)]+\)", text)
    if grads:
        modal = max(set(grads), key=grads.count)
        if grads.count(modal) >= 3:
            findings.append(("material-repeat",
                             f"same gradient material repeated {grads.count(modal)}x: "
                             "fake material pasted on every surface"))
    # 21. category-palette: category cliche hues dominate.
    cats = [(("plant","tanaman","greenhouse","florist"),(70,170),"plant=green"),
            (("finance","fintech","bank","keuangan"),(90,260),"finance=green/blue"),
            (("coffee","kopi","roastery"),(10,45),"coffee=brown"),
            (("gaming","esports","top up game"),(240,320),"gaming=purple")]
    hues=[]
    for hx in set(re.findall(r"#([0-9a-fA-F]{6})\b", text)):
        r,g,b=(int(hx[i:i+2],16)/255 for i in (0,2,4))
        h,s,v=colorsys.rgb_to_hsv(r,g,b)
        if s>0.25 and v>0.15: hues.append(h*360)
    for words,(lo,hi),label in cats:
        if any(w in low for w in words) and hues:
            hits=sum(1 for h in hues if lo<=h<=hi)
            if hits>=3 and hits>=len(hues)*0.6:
                findings.append(("category-palette",
                                 f"{hits}/{len(hues)} saturated colours in "
                                 f"category cliche hue ({label}): palette from "
                                 "product category, not place/material"))
            break

    # 22. palette-centroid: green or blue dominates regardless of
    # category (field lesson 2026-12-25 palette swap loop). Count
    # occurrences, not unique tokens: a light build with three greens
    # and no other saturated colour is still all-green.
    centroid_hues = []
    for hx in re.findall(r"#([0-9a-fA-F]{6})\b", text):
        r, g, b = (int(hx[i:i + 2], 16) / 255 for i in (0, 2, 4))
        h, sat, val = colorsys.rgb_to_hsv(r, g, b)
        if sat > 0.18 and val > 0.15:
            centroid_hues.append(h * 360)
    if len(centroid_hues) >= 3:
        for lo, hi, label in ((70, 170, "green"), (190, 260, "blue")):
            hits = sum(1 for h in centroid_hues if lo <= h <= hi)
            if hits >= 3 and hits >= len(centroid_hues) * 0.6:
                findings.append(("palette-centroid",
                    f"{hits}/{len(centroid_hues)} saturated colour uses are {label}: "
                    "default hue family, derive colour from place and "
                    "material and rotate hue family between builds"))
                break
    # 23. heavy-scroll: smoothing combined with blur or parallax is
    # already over budget; two backdrop blurs alone are too.
    blur = len(re.findall(r"backdrop-filter\s*:[^;}]*blur", text))
    heavy = []
    if "lenis" in low:
        heavy.append("lenis")
    if blur:
        heavy.append(f"{blur} backdrop blur(s)")
    if "parallax" in low:
        heavy.append("parallax")
    if len(re.findall(r"addEventListener\(\s*['\"]scroll", text)) >= 2:
        heavy.append("scroll listeners")
    if ("lenis" in heavy and (blur >= 1 or "parallax" in heavy)) \
            or blur >= 2 or len(heavy) >= 3:
        findings.append(("heavy-scroll",
            " + ".join(heavy) + ": scroll performance budget blown, "
            "native scroll default, phone always native"))
    # 24. stiff-buttons: one shared pill class used by many buttons
    # counts, not only repeated radius declarations.
    pills_r = len(re.findall(
        r"border-radius\s*:\s*(?:9999|999|100|99|50)px|rounded-full", text))
    buttons = len(re.findall(r"<button\b", low))
    press = bool(re.search(
        r":active[^}]*transform\s*:[^;}]*scale\(0?\.9", text))
    radius_values = set(re.findall(r"border-radius\s*:\s*([^;}]+)", text))
    if not press and len(radius_values) <= 4 and \
            ((pills_r >= 1 and buttons >= 3) or pills_r >= 2):
        findings.append(("stiff-buttons",
            f"{pills_r} pill radius rule(s) across {buttons} button(s) "
            "and no :active scale press: vary radius by role, soft "
            "fill, spring press"))
    # 25. spacing-sprawl: too many distinct spacing values.
    spacing = set()
    for decl in re.findall(
            r"(?:gap|padding|margin)(?:-[a-z]+)?\s*:\s*([^;}]+)", text):
        spacing.update(re.findall(r"(\d+)px", decl))
    if len(spacing) > 10:
        findings.append(("spacing-sprawl",
            f"{len(spacing)} distinct spacing values: one spacing scale, "
            "one container, tidy grid edges"))
    # 26. image-ratio-sprawl.
    ratios = {" ".join(x.split()) for x in re.findall(
        r"aspect-ratio\s*:\s*([0-9./ ]+)", text)}
    if len(ratios) > 4:
        findings.append(("image-ratio-sprawl",
            f"{len(ratios)} distinct aspect ratios: images in a row "
            "share ratio, cards share height"))

    # 27. section-formula-repeat
    formula = [s for s in content if s.eyebrow_before_h2 and s.has_heading and s.has_p_after_h2 and s.has_grid_or_cards]
    if len(formula) >= 3:
        findings.append(("section-formula-repeat",
            f"{len(formula)} sections repeat eyebrow + h2 + paragraph + grid/cards: "
            "metaphor explained in copy, layout never changes; vary form and density per section"))
    # 28. physical-structure-ends
    later = content[1:] if len(content) > 1 else []
    hero_phys = parser.hero_physical + (content[0].physical if content else 0)
    later_phys = sum(s.physical for s in later)
    if parser.physical_total >= 3 and len(later) >= 3 and hero_phys >= 3 and later_phys == 0:
        findings.append(("physical-structure-ends",
            f"{hero_phys} physical markers in hero, 0 across {len(later)} later sections: "
            "physical object ends at hero, below is plain template; one place must persist through scroll"))
    elif parser.physical_total >= 4 and len(later) >= 3 and hero_phys >= parser.physical_total * 0.75 and sum(1 for s in later if s.physical == 0) >= 3:
        findings.append(("physical-structure-ends",
            f"{hero_phys}/{parser.physical_total} physical markers concentrated in hero, "
            f"{sum(1 for s in later if s.physical == 0)} later sections with none"))
    # 29. no-real-assets / fake visuals
    persuade_named = any(w in low for w in ("portfolio","portofolio","case study","proyek","projects","product","produk","showcase","karya"))
    if persuade_named and parser.img_count == 0 and parser.fake_visuals >= 3:
        findings.append(("no-real-assets",
            f"0 real images, {parser.fake_visuals} fake CSS visuals (gauge/chart/graph/mockup): "
            "evidence must be real screenshots/photos, or explicit none with no fake visuals"))
    elif persuade_named and parser.img_count <= 1 and parser.fake_visuals >= 5:
        findings.append(("no-real-assets",
            f"{parser.img_count} real image(s) vs {parser.fake_visuals} fake CSS visuals"))
    # 30. repeated window chrome
    dots = text.count("●●●") + text.count("•••")
    chrome = parser.window_chrome + dots
    if chrome >= 4:
        findings.append(("repeated-window-chrome",
            f"{chrome} traffic-dot/window-bar repeats: window costume on every card"))
    # 31. ai-dark-glow navy teal amber
    hexes = [h.lower() for h in re.findall(r"#([0-9a-fA-F]{6})\b", text)]
    def hue_sat(hx):
        r,g,b=(int(hx[i:i+2],16)/255 for i in (0,2,4)); h,sat,v=colorsys.rgb_to_hsv(r,g,b); return h*360,sat,v
    hs=[hue_sat(h) for h in hexes]
    navy=any(200<=h<=260 and v<0.25 for h,sat,v in hs)
    teal=any(150<=h<=190 and sat>0.3 for h,sat,v in hs)
    amber=any(30<=h<=55 and sat>0.5 for h,sat,v in hs)
    glow=len(re.findall(r"radial-gradient|box-shadow\s*:[^;}]*rgba", text))
    if navy and teal and amber and glow>=2:
        findings.append(("ai-dark-glow",
            "navy ground + teal + amber + glow: standard AI dark-mode vocabulary, derive palette from place"))
    # expand over-explaining handled below via extra count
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
                "template-skeleton", "contained-hero",
                "alternating-rows", "flat-box-plan", "numbered-tour",
                "alternating-bands", "pill-density", "identical-cards",
                "dashboard-costume", "over-explaining", "prop-costume",
                "identical-zones", "container-repeat", "script-font-sprawl",
                "material-repeat", "category-palette",
                "palette-centroid", "heavy-scroll", "stiff-buttons",
                "spacing-sprawl", "image-ratio-sprawl",
                "section-formula-repeat", "physical-structure-ends",
                "no-real-assets", "repeated-window-chrome", "ai-dark-glow"):
        if fid not in {f for f, _ in findings}:
            print(f"  PASS  {fid}")
    print(f"stiffness check: {len(findings)} finding(s) "
          f"across {n_sections} sections (FAIL at {FAIL_BAR}+)")
    return 2 if len(findings) >= FAIL_BAR else 0


if __name__ == "__main__":
    sys.exit(main())
