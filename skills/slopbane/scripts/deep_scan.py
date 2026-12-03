#!/usr/bin/env python3
# slopbane-disable long-file: one cohesive analyzer; splitting would scatter the subscore contract
"""deep_scan.py - the smart layer of slopbane.

The line detector (slopbane.py / Go binary) catches tells one line at a
time. deep_scan measures what a line cannot see:

- tokens:    the actual design tokens in use (colors, spacing, radii,
             shadows, fonts, type sizes) and how disciplined they are.
             Default Tailwind palettes, off-scale spacing and token sprawl
             are the fingerprint of generated UI.
- structure: the page skeleton (section order, card repetition, centered
             hero) matched against canonical template shapes.
- copy:      a genericness index: buzzword density, specificity ratio
             (numbers, proper nouns, concrete words), AI sentence openers
             and adjective triads.
- code:      AST analysis for Python (generic names, dead defs, duplicate
             function bodies) and token-level analysis for JS/TS/TSX
             (duplicate blocks, index keys, any density, div soup).
- shot:      optional screenshot palette (stdlib PNG decode): dominant
             colors and whitespace ratio from a rendered PNG.

Stdlib only. Usage:
  deep_scan.py <path...> [--json] [--shot screenshot.png] [--fail-over N]
Exit codes: 0 pass, 2 over threshold, 1 usage error.
"""

import argparse
import ast
import collections
import hashlib
import json
import math
import os
import re
import struct
import sys
import zlib

SKIP_DIRS = {".git", "node_modules", ".next", "dist", "build", "__pycache__",
             ".slopbane", ".untemplated", ".anti-slop", "vendor", ".venv"}
TEXT_EXTS = {".html", ".htm", ".css", ".scss", ".js", ".jsx", ".ts", ".tsx",
             ".vue", ".svelte", ".py", ".md", ".txt"}
CODE_EXTS = {".js", ".jsx", ".ts", ".tsx", ".vue", ".svelte", ".py"}

TW_DEFAULT_COLORS = {
    "slate", "gray", "zinc", "neutral", "stone", "red", "orange", "amber",
    "yellow", "lime", "green", "emerald", "teal", "cyan", "sky", "blue",
    "indigo", "violet", "purple", "fuchsia", "pink", "rose",
}
TW_COLOR_RX = re.compile(
    r"\b(?:bg|text|border|ring|from|via|to|fill|stroke|divide|placeholder|"
    r"outline|decoration|accent|caret|shadow)-(" + "|".join(sorted(TW_DEFAULT_COLORS)) +
    r")-(\d{2,3})\b")
HEX_RX = re.compile(r"#(?:[0-9a-fA-F]{3,4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})\b")
RGB_RX = re.compile(r"\brgba?\(([^)]+)\)")
SPACING_RX = re.compile(r"(?:padding|margin|gap|top|left|right|bottom|inset|width|height|min-width|max-width|min-height|max-height)\s*:\s*([0-9.]+)(px|rem|em)\b")
RADIUS_RX = re.compile(r"border-radius\s*:\s*([^;}{]+)")
SHADOW_RX = re.compile(r"box-shadow\s*:\s*([^;}{]+)")
FONT_RX = re.compile(r"font-family\s*:\s*([^;}{]+)")
FONTSIZE_RX = re.compile(r"font-size\s*:\s*([0-9.]+)(px|rem|em)\b")
TW_SPACING_RX = re.compile(r"\b(?:p|m|px|py|pt|pb|pl|pr|mx|my|mt|mb|ml|mr|gap|space-x|space-y|w|h|min-w|max-w|min-h|max-h)-(\d+(?:\.\d+)?)\b")
TW_RADIUS_RX = re.compile(r"\brounded(?:-(?:sm|md|lg|xl|2xl|3xl|full|none))?\b")
TW_SHADOW_RX = re.compile(r"\bshadow(?:-(?:sm|md|lg|xl|2xl|inner|none))?\b")

BUZZWORDS = {
    "seamless", "seamlessly", "leverage", "leveraging", "unlock", "elevate",
    "empower", "empowering", "revolutionize", "revolutionary", "cutting-edge",
    "state-of-the-art", "next-generation", "game-changer", "game-changing",
    "robust", "scalable", "intuitive", "streamline", "streamlined",
    "effortless", "effortlessly", "supercharge", "turbocharge", "delightful",
    "world-class", "best-in-class", "industry-leading", "innovative",
    "innovation", "transform", "transformative", "harness", "synergy",
    "holistic", "comprehensive", "powerful", "simply", "just", "easily",
    "beautiful", "stunning", "amazing", "incredible", "ultimate", "perfect",
    "solution", "solutions", "platform", "ecosystem", "journey", "experience",
}
ADVERBS = {
    "really", "just", "simply", "actually", "basically", "literally", "truly",
    "seamlessly", "effortlessly", "incredibly", "amazingly", "perfectly",
    "completely", "totally", "absolutely", "definitely", "certainly",
    "clearly", "obviously", "naturally", "essentially", "ultimately",
    "finally", "simply", "easily", "quickly", "instantly", "automatically",
}
AI_OPENERS = [
    "in today's fast-paced", "in today's digital", "in a world where",
    "whether you're", "whether you are", "say goodbye to", "say hello to",
    "unlock the power", "unlock the full potential", "take your",
    "to the next level", "look no further", "we've got you covered",
    "has never been easier", "at your fingertips", "designed with you in mind",
    "built for teams", "built for modern", "the future of", "reimagine",
    "reimagining", "welcome to the future", "everything you need",
    "all in one place", "one platform", "stop wasting", "tired of",
]
GENERIC_NAMES = {
    "data", "item", "items", "temp", "tmp", "result", "results", "value",
    "values", "obj", "object", "thing", "stuff", "info", "content", "text",
    "name", "title", "description", "helper", "helpers", "util", "utils",
    "manager", "handler", "service", "processor", "wrapper", "component",
    "element", "container", "wrapper", "foo", "bar", "test", "sample",
    "example", "demo", "placeholder", "mydata", "my_data", "res", "req",
    "props", "state", "config", "options", "params", "args", "input",
    "output", "response", "request", "user", "users", "list", "array",
}
CARD_CLASS_RX = re.compile(r'class="([^"]*\bcard\b[^"]*)"', re.I)
SECTION_RX = re.compile(r"<(header|section|footer|main|nav|article|aside)\b", re.I)
TAG_RX = re.compile(r"</?([a-zA-Z][a-zA-Z0-9-]*)")
WORD_RX = re.compile(r"[A-Za-z][A-Za-z'-]*")
NUMBER_RX = re.compile(r"\b\d[\d,.]*\b")
PROPER_RX = re.compile(r"(?<![.!?]\s)\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b")


def iter_files(paths):
    for p in paths:
        if os.path.isfile(p):
            yield p
        elif os.path.isdir(p):
            for root, dirs, files in os.walk(p):
                dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
                for fn in sorted(files):
                    yield os.path.join(root, fn)


def read_text(path):
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()
    except OSError:
        return ""


def clamp(x):
    return max(0, min(100, round(x)))


# Tokens
def analyze_tokens(texts):
    findings = []
    colors = collections.Counter()
    tw_default = 0
    tw_total = 0
    spacing_vals = []
    radii = collections.Counter()
    shadows = collections.Counter()
    fonts = collections.Counter()
    sizes = []
    for _path, text in texts:
        for m in HEX_RX.finditer(text):
            colors[m.group(0).lower()] += 1
        for m in RGB_RX.finditer(text):
            colors["rgb(" + m.group(1).strip() + ")"] += 1
        for m in TW_COLOR_RX.finditer(text):
            tw_total += 1
            tw_default += 1
            colors["tw:" + m.group(1) + "-" + m.group(2)] += 1
        for m in SPACING_RX.finditer(text):
            v = float(m.group(1))
            if m.group(2) in ("rem", "em"):
                v *= 16
            spacing_vals.append(v)
        for m in TW_SPACING_RX.finditer(text):
            spacing_vals.append(float(m.group(1)) * 4)
        for m in RADIUS_RX.finditer(text):
            radii[m.group(1).strip()] += 1
        for m in TW_RADIUS_RX.finditer(text):
            radii[m.group(0)] += 1
        for m in SHADOW_RX.finditer(text):
            shadows[m.group(1).strip()] += 1
        for m in TW_SHADOW_RX.finditer(text):
            shadows[m.group(0)] += 1
        for m in FONT_RX.finditer(text):
            fam = m.group(1).split(",")[0].strip().strip("'\"").lower()
            if fam:
                fonts[fam] += 1
        for m in FONTSIZE_RX.finditer(text):
            v = float(m.group(1))
            if m.group(2) in ("rem", "em"):
                v *= 16
            sizes.append(v)
    score = 0
    uniq_colors = len(colors)
    if uniq_colors > 24:
        score += 30
        findings.append(f"token sprawl: {uniq_colors} unique colors (a disciplined palette stays under ~12)")
    elif uniq_colors > 14:
        score += 18
        findings.append(f"palette is loose: {uniq_colors} unique colors")
    # Hue dose: a palette commits to 2-3 core hues plus one accent.
    # Count 30-degree hue sectors that hold at least one saturated color.
    sectors = set()
    for c in colors:
        if not re.fullmatch(r"#[0-9a-f]{6}", c):
            continue
        r, g, b = (int(c[i:i + 2], 16) / 255 for i in (1, 3, 5))
        mx, mn = max(r, g, b), min(r, g, b)
        if mx == mn:
            continue
        light = (mx + mn) / 2
        sat = (mx - mn) / (1 - abs(2 * light - 1)) if mx != mn else 0
        if sat <= 0.35 or not (0.15 <= light <= 0.85):
            continue
        if mx == r:
            hue = (60 * ((g - b) / (mx - mn)) + 360) % 360
        elif mx == g:
            hue = 60 * ((b - r) / (mx - mn)) + 120
        else:
            hue = 60 * ((r - g) / (mx - mn)) + 240
        sectors.add(int(hue // 30))
    if len(sectors) > 4:
        score += 10
        findings.append(f"hue sprawl: {len(sectors)} saturated hues (a palette commits to 2-3 core hues + 1 accent; the rest is noise)")
    if tw_total >= 8:
        score += 25
        findings.append(f"default Tailwind palette dominates: {tw_default} stock color utilities, no brand palette in sight")
    if spacing_vals:
        on_scale = sum(1 for v in spacing_vals if v % 4 == 0 or v in (2, 6, 10, 14))
        off = 100 - round(100 * on_scale / len(spacing_vals))
        if off > 35:
            score += 18
            findings.append(f"spacing off-scale: {off}% of {len(spacing_vals)} spacing values are not on a 4/8pt scale")
        elif off > 20:
            score += 8
            findings.append(f"spacing drifts off-scale: {off}% of values")
    if len(radii) > 5:
        score += 10
        findings.append(f"radius sprawl: {len(radii)} distinct border radii")
    total_radii = sum(radii.values())
    if total_radii >= 10 and len(radii) == 1:
        score += 8
        findings.append(f"radius monoculture: one radius value on {total_radii} surfaces - a system has a family (controls, panels, media), not one stamp")
    if len(shadows) > 5:
        score += 10
        findings.append(f"shadow sprawl: {len(shadows)} distinct shadows")
    big_radius = sum(c for r, c in radii.items() if r in ("rounded-2xl", "rounded-3xl", "rounded-full"))
    big_shadow = sum(c for s, c in shadows.items() if s in ("shadow-lg", "shadow-xl", "shadow-2xl"))
    if big_radius >= 6 and big_shadow >= 4:
        score += 12
        findings.append(f"the generated card reflex: {big_radius} big-radius surfaces with {big_shadow} large soft shadows")
    real_fonts = {f: c for f, c in fonts.items() if f not in ("inherit", "initial", "unset")}
    if len(real_fonts) > 3:
        score += 10
        findings.append(f"font sprawl: {len(real_fonts)} families ({', '.join(sorted(real_fonts)[:5])})")
    font_names = " ".join(sorted(real_fonts)).lower()
    stock_pairs = [
        ("ibm plex sans", "ibm plex mono"),
        ("archivo", "ibm plex mono"), ("space grotesk", "inter"),
        ("poppins", "inter"), ("plus jakarta sans", "inter"),
        ("playfair display", "inter"), ("montserrat", "open sans"),
        ("sora", "inter"), ("manrope", "inter"),
    ]
    for fa, fb in stock_pairs:
        if fa in font_names and fb in font_names:
            score += 12
            findings.append(f"stock font pairing: {fa} + {fb} (the default AI 'technical' duo, not a chosen type system)")
            break
    all_text_low = " ".join(t.lower() for _, t in texts)
    cream = any(h in all_text_low for h in ("#f7f5ef", "#f5f1e8", "#faf7f0", "#f6f1e7", "#f8f5ee", "#fff8ec"))
    ink = any(h in all_text_low for h in ("#1a1a18", "#111111", "#171717", "#1a1a1a", "#000000"))
    red = any(h in all_text_low for h in ("#c1271b", "#dc2626", "#e11d48", "#ff3b30", "#d92b2b"))
    if cream and ink and red:
        score += 15
        findings.append("familiar palette: paper cream + ink black + single red (the stock anti-slop look, itself a template now)")
    elif re.search(r"gradient[^;{}]*(#6366f1|#8b5cf6|#7c3aed)", all_text_low) and \
            re.search(r"gradient[^;{}]*(#3b82f6|#2563eb|#06b6d4)", all_text_low):
        score += 15
        findings.append("familiar palette: purple-to-blue gradient (the stock SaaS look)")
    # Second-wave tells: what agents produce when told to avoid the first wave.
    terracotta = any(h in all_text_low for h in ("#d97757", "#c96f4a", "#cc785c", "#d2691e", "#c2410c"))
    if cream and terracotta:
        score += 15
        findings.append("familiar palette (wave 2): warm cream + terracotta accent (the 'less AI' default agents fall back to)")
    near_black = any(h in all_text_low for h in ("#0a0a0a", "#0d0d0d", "#111111", "#0f0f0f"))
    acid = any(h in all_text_low for h in ("#a3e635", "#84cc16", "#bef264", "#d9f99d", "#65a30d"))
    if near_black and acid:
        score += 15
        findings.append("familiar palette (wave 2): near-black + acid-green highlight (the second 'less AI' default)")
    if sizes:
        uniq_sizes = sorted(set(sizes))
        if len(uniq_sizes) > 10:
            score += 8
            findings.append(f"type scale sprawl: {len(uniq_sizes)} distinct font sizes")
    return clamp(score), findings, {
        "unique_colors": uniq_colors, "tailwind_color_uses": tw_total,
        "spacing_values": len(spacing_vals), "radii": len(radii),
        "shadows": len(shadows), "font_families": len(real_fonts),
        "font_sizes": len(set(sizes)),
    }


# Structure
TEMPLATE_SKELETONS = [
    ("saas-landing", ["hero", "logos", "features", "testimonials", "pricing", "faq", "cta"]),
    ("agency", ["hero", "services", "work", "about", "testimonials", "cta"]),
    ("portfolio", ["hero", "work", "about", "services", "contact"]),
    ("product", ["hero", "features", "how", "testimonials", "pricing", "cta"]),
]


def section_kinds(text):
    kinds = []
    low = text.lower()
    for m in re.finditer(r"<section[^>]*>(.*?)</section>", low, re.S):
        body = m.group(1)
        if "pricing" in body or "per month" in body or "/mo" in body:
            kinds.append("pricing")
        elif "testimonial" in body or "what our" in body or "customers say" in body:
            kinds.append("testimonials")
        elif "frequently asked" in body or "faq" in body:
            kinds.append("faq")
        elif "feature" in body:
            kinds.append("features")
        elif "how it works" in body or "how-it-works" in body:
            kinds.append("how")
        elif "trusted by" in body or "logos" in body:
            kinds.append("logos")
        elif "get started" in body or "start free" in body or "ready to" in body:
            kinds.append("cta")
        elif "our work" in body or "portfolio" in body or "projects" in body:
            kinds.append("work")
        elif "about" in body:
            kinds.append("about")
        elif "service" in body:
            kinds.append("services")
        elif "contact" in body:
            kinds.append("contact")
        else:
            kinds.append("section")
    if kinds:
        kinds.insert(0, "hero")
    return kinds


def skeleton_match(kinds):
    best = (0.0, None)
    for name, skel in TEMPLATE_SKELETONS:
        if not kinds:
            break
        common = [k for k in skel if k in kinds]
        order_ok = [k for k in kinds if k in skel] == sorted(
            [k for k in kinds if k in skel], key=lambda k: skel.index(k))
        ratio = len(common) / len(skel)
        if order_ok:
            ratio = min(1.0, ratio + 0.15)
        if ratio > best[0]:
            best = (ratio, name)
    return best


def analyze_structure(texts):
    findings = []
    score = 0
    for path, text in texts:
        if not path.lower().endswith((".html", ".htm", ".jsx", ".tsx", ".vue", ".svelte")):
            continue
        kinds = section_kinds(text)
        ratio, name = skeleton_match(kinds)
        if ratio >= 0.7:
            score += 30
            findings.append(f"{os.path.basename(path)}: section order matches the {name} template skeleton ({int(ratio*100)}%): {' -> '.join(kinds)}")
        elif ratio >= 0.5:
            score += 15
            findings.append(f"{os.path.basename(path)}: section order leans on the {name} skeleton ({int(ratio*100)}%)")
        cards = CARD_CLASS_RX.findall(text)
        if len(cards) >= 6:
            score += 15
            findings.append(f"{os.path.basename(path)}: {len(cards)} card blocks - the grid-of-cards reflex")
        class_attrs = collections.Counter(
            c.strip() for c in re.findall(r'class="([^"]{12,})"', text))
        repeated = [(c, n) for c, n in class_attrs.items() if n >= 4]
        if repeated:
            top_c, top_n = max(repeated, key=lambda kv: kv[1])
            score += 15
            findings.append(f"{os.path.basename(path)}: identical class string repeated {top_n}x (\"{top_c[:60]}...\") - stamped-out blocks, not composed ones")
        low = text.lower()
        if "text-center" in low and ("justify-center" in low or "items-center" in low) and "<h1" in low:
            score += 10
            findings.append(f"{os.path.basename(path)}: centered hero (centered headline + centered buttons) - the default generated hero")
        section_pads = re.findall(r"<section[^>]*class=\"[^\"]*?\b(py-\d+|p-\d+|pt-\d+)\b", text)
        if len(section_pads) >= 4 and len(set(section_pads)) == 1:
            score += 10
            findings.append(f"{os.path.basename(path)}: metronome sections - {len(section_pads)} sections share one padding value ({section_pads[0]}); hand-made pages breathe by content")
        tags = TAG_RX.findall(text)
        if tags:
            divs = sum(1 for t in tags if t.lower() == "div")
            ratio_div = divs / len(tags)
            if ratio_div > 0.45 and len(tags) > 40:
                score += 10
                findings.append(f"{os.path.basename(path)}: div soup ({int(ratio_div*100)}% of tags are div, no semantic landmarks)")
        # Gallery spacing: huge uniform section padding, sparse content.
        pad_vals = []
        for m in re.finditer(r"section[^{]*\{[^}]*padding\s*:\s*(\d+(?:\.\d+)?)(px|rem)", text, re.I):
            v = float(m.group(1)) * (16 if m.group(2).lower() == "rem" else 1)
            pad_vals.append(v)
        if len(pad_vals) >= 3:
            pad_vals.sort()
            median_pad = pad_vals[len(pad_vals) // 2]
            if median_pad >= 100:
                score += 6
                findings.append(f"{os.path.basename(path)}: gallery spacing (median section padding {int(median_pad)}px) - marketing air on a working surface")
        # Flat background: many sections, one background color.
        sec_bgs = re.findall(r"section[^{]*\{[^}]*background(?:-color)?\s*:\s*([^;}]+)", text, re.I)
        if len(sec_bgs) >= 5 and len(set(b.strip().lower() for b in sec_bgs)) == 1:
            score += 6
            findings.append(f"{os.path.basename(path)}: flat background ({len(sec_bgs)} sections share one background) - no surface rhythm")
        sec_pads = re.findall(r"section[^{]*\{[^}]*padding\s*:\s*([^;}]+)", text, re.I)
        if len(sec_pads) >= 3:
            pad_counts = collections.Counter(p.strip() for p in sec_pads)
            top_pad, top_pad_n = pad_counts.most_common(1)[0]
            if top_pad_n >= 3 and top_pad_n / len(sec_pads) >= 0.7:
                score += 10
                findings.append(f"{os.path.basename(path)}: uniform section rhythm ({top_pad_n} sections share padding '{top_pad}') - stacked template blocks, no density contrast")
        stamped = len(re.findall(
            r"class=\"[^\"]*(label|eyebrow|kicker|badge|cue)[^\"]*\"[\s\S]{0,120}?<h2", text, re.I))
        if stamped >= 4:
            score += 12
            findings.append(f"{os.path.basename(path)}: stamped section headers ({stamped}x small label + h2 pattern) - one header template repeated, not composed per section")
        # Uniform panel grid: many sibling panels with identical class+span.
        panel_classes = re.findall(r"class=\"([^\"]*(?:panel|card|tile|widget)[^\"]*)\"", text, re.I)
        if len(panel_classes) >= 8:
            top_cls, top_n = collections.Counter(panel_classes).most_common(1)[0]
            if top_n / len(panel_classes) >= 0.8:
                score += 10
                findings.append(f"{os.path.basename(path)}: uniform panel grid ({top_n} of {len(panel_classes)} panels share one class) - tile sizes ignore importance, the AI dashboard template")
        # Box-everything: borders on nearly every container.
        borders = len(re.findall(r"border\s*:\s*1px", text, re.I))
        containers = len(re.findall(r"<(?:div|section|article|li)\b", text, re.I))
        if borders >= 10 and containers and borders / max(containers, 1) > 0.35:
            score += 8
            findings.append(f"{os.path.basename(path)}: box-everything ({borders} 1px borders over {containers} containers) - separators and whitespace should group first")
        # Chart monoculture: several charts, all the same encoding.
        chart_kinds = {
            "line": len(re.findall(r"<polyline|<path[^>]*\bd=\"M", text, re.I)),
            "bar": len(re.findall(r"<rect[^>]*(?:width|height)=\"", text, re.I)),
            "donut": len(re.findall(r"<circle[^>]*stroke-dasharray", text, re.I)),
        }
        total_charts = sum(chart_kinds.values())
        if total_charts >= 4:
            top_kind, top_n = max(chart_kinds.items(), key=lambda kv: kv[1])
            if top_n / total_charts >= 0.85:
                score += 8
                findings.append(f"{os.path.basename(path)}: chart monoculture ({top_n} of {total_charts} chart marks are '{top_kind}') - pick the encoding per data shape")
        # Type scale sprawl: too many distinct font sizes in one file.
        sizes = set(re.findall(r"font-size\s*:\s*([0-9.]+(?:px|rem|em))", text, re.I))
        if len(sizes) >= 9:
            score += 6
            findings.append(f"{os.path.basename(path)}: type scale sprawl ({len(sizes)} distinct font sizes) - one ladder of at most 7 steps")
        # Emoji used as interface icons (in nav/buttons/headings).
        emoji_rx = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF]")
        ui_chunks = re.findall(r"<(?:nav|button|a|h[1-4])\b[^>]*>(.*?)</(?:nav|button|a|h[1-4])>", text, re.I | re.S)
        emoji_icons = sum(len(emoji_rx.findall(c)) for c in ui_chunks)
        if emoji_icons >= 2:
            score += 8
            findings.append(f"{os.path.basename(path)}: emoji as icons ({emoji_icons} in nav/buttons/headings) - draw one SVG icon family instead")
        # Mixed SVG stroke widths in inline icons.
        strokes = re.findall(r"stroke-width\s*[:=]\s*\"?([0-9.]+)", text, re.I)
        if len(strokes) >= 4 and len(set(strokes)) >= 3:
            score += 6
            findings.append(f"{os.path.basename(path)}: mixed icon stroke widths ({', '.join(sorted(set(strokes)))}) - one set, one stroke weight")
        # Generic UI labels in headings/labels.
        generic_labels = ["overview", "details", "status keseluruhan", "welcome",
                          "information", "summary", "dashboard", "general"]
        heading_text = " ".join(re.findall(r"<h[1-4][^>]*>([^<]+)</h[1-4]>", text, re.I)).lower()
        hits = [g for g in generic_labels if re.search(r"\b" + re.escape(g) + r"\b", heading_text)]
        if len(hits) >= 2:
            score += 8
            findings.append(f"{os.path.basename(path)}: generic UI labels in headings ({', '.join(hits)}) - name the entity and measurement instead")
        # Rigidity flags (findings only; the detector rules carry the score):
        # a page can pass every taste check and still feel stiff.
        interactive = len(re.findall(r"<button|<a\s|onclick|addEventListener|@click|onClick", text))
        if interactive >= 3 and "<style" in low and not re.search(r":hover|:focus|hover:", text):
            findings.append(f"{os.path.basename(path)}: rigid - {interactive} interactive elements with no hover/focus feedback; controls must answer the pointer")
        if re.search(r"addEventListener|onclick|@click|onClick", text) and not re.search(r"transition|animation|@keyframes|prefers-reduced-motion", text, re.I):
            findings.append(f"{os.path.basename(path)}: rigid - JS interactivity with zero transition/animation; state changes snap, nothing moves")
        if len(kinds) >= 4 and not re.search(r"rotate\(|margin[^:]*:\s*-|position\s*:\s*absolute|translate\(", text, re.I):
            findings.append(f"{os.path.basename(path)}: rigid - no element breaks the grid (no overlap, rotation, negative margin or offset); one deliberate breakout keeps a page alive")
        skel_hash = hashlib.sha1(" ".join(t.lower() for t in tags[:400]).encode()).hexdigest()[:10]
        findings.append(f"{os.path.basename(path)}: skeleton fingerprint {skel_hash} ({len(tags)} tags, {len(kinds)} sections)")
    return clamp(score), findings


# Copy
def visible_text(html):
    t = re.sub(r"<script.*?</script>", " ", html, flags=re.S | re.I)
    t = re.sub(r"<style.*?</style>", " ", t, flags=re.S | re.I)
    t = re.sub(r"<[^>]+>", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def analyze_copy(texts):
    findings = []
    score = 0
    total_words = 0
    buzz = 0
    numbers = 0
    propers = 0
    openers = []
    triads = 0
    sentences = []
    for path, text in texts:
        if path.lower().endswith((".html", ".htm", ".jsx", ".tsx", ".vue", ".svelte", ".md", ".txt")):
            body = visible_text(text) if "<" in text else text
        else:
            continue
        words = WORD_RX.findall(body)
        total_words += len(words)
        low_words = [w.lower() for w in words]
        buzz += sum(1 for w in low_words if w in BUZZWORDS)
        numbers += len(NUMBER_RX.findall(body))
        propers += len(PROPER_RX.findall(body))
        low = body.lower()
        for op in AI_OPENERS:
            if op in low:
                openers.append(op)
        triads += len(re.findall(r"\b\w+,\s+\w+,\s+and\s+\w+\b", body))
        sentences += [s.strip() for s in re.split(r"[.!?]+", body) if len(s.strip()) > 12]
    if total_words < 40:
        return 0, findings, {"words": total_words}
    adverbs = sum(1 for path, text in texts
                  if path.lower().endswith((".html", ".htm", ".jsx", ".tsx", ".vue", ".svelte", ".md", ".txt"))
                  for w in WORD_RX.findall(visible_text(text) if "<" in text else text)
                  if w.lower() in ADVERBS)
    adv_ratio = adverbs / total_words
    if adv_ratio > 0.02:
        score += 10
        findings.append(f"adverb density {adv_ratio:.1%} ({adverbs} softeners/intensifiers): prose padded with -ly words instead of facts")
    buzz_density = buzz / total_words
    if buzz_density > 0.03:
        score += 30
        findings.append(f"buzzword density {buzz_density:.1%} ({buzz} buzzwords in {total_words} words) - marketing fog, no claims")
    elif buzz_density > 0.015:
        score += 15
        findings.append(f"buzzword density {buzz_density:.1%} is high")
    specificity = (numbers + propers) / total_words
    if specificity < 0.01:
        score += 25
        findings.append(f"specificity near zero: {numbers} numbers and {propers} proper nouns in {total_words} words - copy that could describe anything")
    elif specificity < 0.02:
        score += 10
        findings.append("specificity is thin: few numbers or named things")
    if openers:
        score += min(20, 6 * len(set(openers)))
        findings.append("AI sentence openers: " + ", ".join(sorted(set(openers))[:4]))
    if triads >= 4:
        score += 10
        findings.append(f"{triads} adjective triads (fast, simple, and powerful) - the generated cadence")
    if len(sentences) >= 6:
        lens = [len(s.split()) for s in sentences]
        mean = sum(lens) / len(lens)
        var = sum((x - mean) ** 2 for x in lens) / len(lens)
        if math.sqrt(var) < 3.5:
            score += 10
            findings.append(f"sentence lengths barely vary (sd {math.sqrt(var):.1f} words) - metronome cadence")
    # Repeated container text is a UI tell: count per markup file, not
    # corpus-wide (docs repeat instructions; footers repeat across pages).
    repeated_files = 0
    for path, text in texts:
        if not path.lower().endswith((".html", ".htm", ".jsx", ".tsx", ".vue", ".svelte")):
            continue
        body = visible_text(text) if "<" in text else text
        file_sents = [s.strip() for s in re.split(r"[.!?]+", body) if len(s.strip()) > 12]
        reps = [s for s, n in collections.Counter(
            re.sub(r"\s+", " ", s.lower()) for s in file_sents).items() if n >= 3]
        if reps:
            repeated_files += 1
    if repeated_files:
        score += 10
        findings.append(f"repeated container text: the same sentence ships verbatim 3+ times in {repeated_files} markup file(s) - filler pasted into every card")
    return clamp(score), findings, {
        "words": total_words, "buzzword_density": round(buzz_density, 4),
        "specificity": round(specificity, 4), "ai_openers": sorted(set(openers)),
    }


# Code
def py_analysis(path, text):
    findings = []
    score = 0
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return 0, findings
    names = []
    funcs = []
    called = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            funcs.append(node)
            names.append(node.name)
        if isinstance(node, ast.arg):
            names.append(node.arg)
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            names.append(node.id)
        if isinstance(node, ast.Call):
            f = node.func
            if isinstance(f, ast.Name):
                called.add(f.id)
            elif isinstance(f, ast.Attribute):
                called.add(f.attr)
    if names:
        generic = sum(1 for n in names if n.lower() in GENERIC_NAMES)
        ratio = generic / len(names)
        if ratio > 0.3:
            score += 20
            findings.append(f"{os.path.basename(path)}: {int(ratio*100)}% generic identifiers ({generic}/{len(names)}) - names carry no domain")
        elif ratio > 0.18:
            score += 8
            findings.append(f"{os.path.basename(path)}: generic identifier ratio {int(ratio*100)}%")
    body_hashes = collections.Counter()
    for fn in funcs:
        dump = ast.dump(fn)
        dump = re.sub(r"name='[^']*'", "name=''", dump)
        dump = re.sub(r"arg='[^']*'", "arg=''", dump)
        body_hashes[hashlib.sha1(dump.encode()).hexdigest()] += 1
    dupes = sum(c - 1 for c in body_hashes.values() if c > 1)
    if dupes:
        score += min(20, 6 * dupes)
        findings.append(f"{os.path.basename(path)}: {dupes} duplicate function bodies (same shape, different names) - generated clones")
    dead = [fn.name for fn in funcs if fn.name not in called and not fn.name.startswith("_")
            and fn.name not in ("main",)]
    if dead and len(funcs) > 2:
        score += min(12, 3 * len(dead))
        findings.append(f"{os.path.basename(path)}: possibly dead defs never called in file: {', '.join(dead[:5])}")
    if names:
        verbose = sum(1 for n in names if n.count("_") >= 3 or len(n) > 26)
        vratio = verbose / len(names)
        if vratio > 0.25:
            score += 10
            findings.append(f"{os.path.basename(path)}: {int(vratio*100)}% dictionary-length identifiers - names written like legal contracts, not code")
    tries = sum(1 for node in ast.walk(tree) if isinstance(node, ast.Try))
    if funcs and tries > len(funcs):
        score += 8
        findings.append(f"{os.path.basename(path)}: defensive boilerplate ({tries} try blocks for {len(funcs)} functions) - enterprise wrapping on every helper")
    fn_only = [n for n in funcs if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
    if len(fn_only) >= 4:
        docs = [ast.get_docstring(n) for n in fn_only]
        with_doc = [d for d in docs if d]
        if len(with_doc) / len(fn_only) >= 0.85:
            avg_doc = sum(d.count("\n") + 1 for d in with_doc) / len(with_doc)
            if avg_doc >= 3:
                score += 10
                findings.append(f"{os.path.basename(path)}: docstring carpet ({len(with_doc)}/{len(fn_only)} functions documented, avg {avg_doc:.0f} lines) - every function explained, nothing trusted to read")
    if len(fn_only) >= 6:
        lengths = [n.end_lineno - n.lineno + 1 for n in fn_only if n.end_lineno]
        if len(lengths) >= 6:
            mean = sum(lengths) / len(lengths)
            var = sum((x - mean) ** 2 for x in lengths) / len(lengths)
            cv = (var ** 0.5) / mean if mean else 0
            if cv < 0.3:
                score += 10
                findings.append(f"{os.path.basename(path)}: metronome functions ({len(lengths)} functions, length spread {cv:.2f}) - uniform shape, problems are not uniform")
    return clamp(score), findings


def js_analysis(path, text):
    findings = []
    score = 0
    base = os.path.basename(path)
    idents = re.findall(r"\b(?:const|let|var|function)\s+([A-Za-z_$][\w$]*)", text)
    if idents:
        generic = sum(1 for n in idents if n.lower() in GENERIC_NAMES)
        ratio = generic / len(idents)
        if ratio > 0.3:
            score += 18
            findings.append(f"{base}: {int(ratio*100)}% generic identifiers ({generic}/{len(idents)})")
    lines = [re.sub(r"\s+", " ", ln.strip()) for ln in text.splitlines() if len(ln.strip()) > 12]
    blocks = collections.Counter()
    for i in range(len(lines) - 5):
        blocks[hashlib.sha1("\n".join(lines[i:i + 6]).encode()).hexdigest()] += 1
    dupes = sum(c - 1 for c in blocks.values() if c > 1)
    if dupes:
        score += min(18, 5 * dupes)
        findings.append(f"{base}: {dupes} repeated 6-line blocks - copy-paste components")
    any_count = len(re.findall(r":\s*any\b|<any>|\bany\[\]", text))
    if any_count >= 5:
        score += 10
        findings.append(f"{base}: {any_count} any escapes - types given up on")
    idx_keys = len(re.findall(r"key=\{\s*(?:index|i|idx)\s*\}", text))
    if idx_keys:
        score += min(10, 3 * idx_keys)
        findings.append(f"{base}: {idx_keys} index-as-key in lists")
    inline_styles = len(re.findall(r"style=\{\{", text))
    if inline_styles >= 6:
        score += 8
        findings.append(f"{base}: {inline_styles} inline style objects - no design system")
    if idents:
        verbose = sum(1 for n in idents if len(n) > 26 or len(re.findall(r"[A-Z]", n)) >= 4)
        vratio = verbose / len(idents)
        if vratio > 0.25:
            score += 10
            findings.append(f"{base}: {int(vratio*100)}% dictionary-length identifiers - names written like legal contracts, not code")
    return clamp(score), findings


LIB_JOBS = {
    "http client": ["axios", "got", "ky", "node-fetch", "superagent", "undici"],
    "date library": ["moment", "dayjs", "date-fns", "luxon", "date-fns-tz"],
    "state store": ["zustand", "redux", "@reduxjs/toolkit", "mobx", "jotai", "recoil"],
    "css-in-js": ["styled-components", "@emotion/react", "@emotion/styled", "styled-jsx"],
}


def analyze_code(texts):
    findings = []
    scores = []
    all_text = "\n".join(t for _, t in texts)
    for job, libs in LIB_JOBS.items():
        found = [lib for lib in libs if re.search(r"(?:from|require\()\s*['\"]" + re.escape(lib) + r"['\"]", all_text)]
        if len(found) >= 2:
            findings.append(f"same job, multiple libraries ({job}: {', '.join(found)}) - every prompt session picked its own favorite")
    for path, text in texts:
        ext = os.path.splitext(path)[1].lower()
        if ext == ".py":
            s, f = py_analysis(path, text)
        elif ext in CODE_EXTS:
            s, f = js_analysis(path, text)
        else:
            continue
        if s or f:
            scores.append(s)
            findings += f
    lib_jobs = sum(1 for f in findings if f.startswith("same job, multiple libraries"))
    base = clamp(sum(scores) / len(scores)) if scores else 0
    return clamp(base + 6 * lib_jobs), findings


# Shot
def decode_png(path):
    with open(path, "rb") as f:
        data = f.read()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG")
    pos = 8
    idat = b""
    width = height = bitdepth = colortype = None
    palette = None
    while pos < len(data):
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        ctype = data[pos + 4:pos + 8]
        chunk = data[pos + 8:pos + 8 + length]
        if ctype == b"IHDR":
            width, height, bitdepth, colortype = struct.unpack(">IIBB", chunk[:10])
        elif ctype == b"PLTE":
            palette = [tuple(chunk[i:i + 3]) for i in range(0, len(chunk), 3)]
        elif ctype == b"IDAT":
            idat += chunk
        elif ctype == b"IEND":
            break
        pos += 12 + length
    if bitdepth != 8 or colortype not in (0, 2, 3, 6):
        raise ValueError(f"unsupported PNG (bitdepth={bitdepth} colortype={colortype})")
    channels = {0: 1, 2: 3, 3: 1, 6: 4}[colortype]
    raw = zlib.decompress(idat)
    stride = width * channels
    pixels = []
    prev = bytearray(stride)
    i = 0
    for _y in range(height):
        ftype = raw[i]
        i += 1
        line = bytearray(raw[i:i + stride])
        i += stride
        if ftype == 1:
            for x in range(channels, stride):
                line[x] = (line[x] + line[x - channels]) & 0xFF
        elif ftype == 2:
            for x in range(stride):
                line[x] = (line[x] + prev[x]) & 0xFF
        elif ftype == 3:
            for x in range(stride):
                a = line[x - channels] if x >= channels else 0
                line[x] = (line[x] + ((a + prev[x]) >> 1)) & 0xFF
        elif ftype == 4:
            for x in range(stride):
                a = line[x - channels] if x >= channels else 0
                b = prev[x]
                c = prev[x - channels] if x >= channels else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pred = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[x] = (line[x] + pred) & 0xFF
        prev = line
        pixels.append(bytes(line))
    return width, height, channels, colortype, palette, pixels


def analyze_shot(path):
    findings = []
    score = 0
    try:
        width, height, channels, colortype, palette, rows = decode_png(path)
    except (ValueError, zlib.error, struct.error) as e:
        return 0, [f"shot: cannot decode {os.path.basename(path)} ({e})"], {}
    step = max(1, (width * height) // 200000)
    counts = collections.Counter()
    total = 0
    seen = 0
    for row in rows:
        for x in range(0, width):
            seen += 1
            if seen % step:
                continue
            off = x * channels
            if colortype == 3:
                rgb = palette[row[off]] if palette else (row[off],) * 3
            elif colortype == 0:
                rgb = (row[off],) * 3
            else:
                rgb = tuple(row[off:off + 3])
            counts[(rgb[0] // 16, rgb[1] // 16, rgb[2] // 16)] += 1
            total += 1
    if not total:
        return 0, findings, {}
    top = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:5]
    dominant_share = top[0][1] / total
    unique_buckets = len(counts)
    findings.append(f"shot: {width}x{height}, {unique_buckets} color buckets, dominant color covers {dominant_share:.0%} of pixels")
    if dominant_share < 0.15 and unique_buckets > 900:
        score += 15
        findings.append("shot: palette is noisy - no dominant surface color, everything shouts at once")
    grays = sum(c for (r, g, b), c in counts.items() if abs(r - g) <= 1 and abs(g - b) <= 1)
    gray_share = grays / total
    if gray_share > 0.75:
        score += 15
        findings.append(f"shot: {gray_share:.0%} near-gray pixels - the washed-out generated look, no committed color")
    neon = 0
    for (r, g, b), c in counts.items():
        mx, mn = max(r, g, b), min(r, g, b)
        if mx == 0:
            continue
        sat = (mx - mn) / mx
        light = mx / 15
        # Flat neon surfaces only: electric brightness in one concentrated
        # bucket. Scattered photo pixels and deep brand colors are content,
        # not neon chrome (field lesson: photo-led commerce, 2026-11-28).
        if sat > 0.85 and light >= 0.8 and c / total > 0.01:
            neon += c
    neon_share = neon / total
    if neon_share > 0.02:
        score += 15
        findings.append(f"shot: {neon_share:.0%} flat neon-saturated surface in the render - saturation doing identity's job")
    # automated centroid test (visual-verify): glow vs washed
    dark = 0
    violet = 0
    saturated = 0
    for (r, g, b), c in counts.items():
        mx, mn = max(r, g, b), min(r, g, b)
        if mx <= 4:
            dark += c
        if mx and (mx - mn) / mx > 0.5:
            saturated += c
            # violet/fuchsia: blue and red high, green low
            if b >= 8 and r >= 5 and g <= b - 3 and g <= r - 2:
                violet += c
    dark_share, violet_share, sat_share = dark / total, violet / total, saturated / total
    centroid = None
    if dark_share > 0.55 and violet_share > 0.03:
        score += 15
        centroid = "glow"
        findings.append(f"shot: GLOW CENTROID - {dark_share:.0%} dark pixels with {violet_share:.0%} violet/fuchsia; the dark+violet generated look")
    if gray_share > 0.75 and sat_share < 0.02:
        score += 10
        centroid = "washed"
        findings.append("shot: WASHED CENTROID - near-gray render with almost no committed color; restraint without identity")
    mean_lightness = sum(((r + g + b) / 3 / 15) * c for (r, g, b), c in counts.items()) / total
    dom = top[0][0]
    return clamp(score), findings, {"unique_buckets": unique_buckets,
                                     "dominant_share": round(dominant_share, 3),
                                     "dominant_rgb": [dom[0] * 16 + 8, dom[1] * 16 + 8, dom[2] * 16 + 8],
                                     "mean_lightness": round(mean_lightness, 3),
                                     "gray_share": round(gray_share, 3),
                                     "neon_share": round(neon_share, 3),
                                     "centroid": centroid}


# Main
STOCK_KINDS = {"hero", "features", "testimonials", "pricing", "faq", "cta", "logos", "how"}


def analyze_genericness(texts):
    """Share of page sections that are stock template kinds.

    A page whose sections are all hero/features/testimonials/pricing/
    FAQ/CTA is generic by inventory, whatever its skin. Needs >=3
    sections to judge; below that the inventory says nothing.
    """
    total = 0
    stock = 0
    findings = []
    for path, text in texts:
        kinds = section_kinds(text)
        if len(kinds) < 3:
            continue
        s = sum(1 for k in kinds if k in STOCK_KINDS)
        total += len(kinds)
        stock += s
        if s >= 3:
            findings.append(
                f"{os.path.basename(path)}: {s}/{len(kinds)} sections are stock kinds "
                f"({' -> '.join(kinds)}); rename or replace generic sections with product-specific ones")
    score = round(100 * stock / total) if total else 0
    return score, findings


def main():
    ap = argparse.ArgumentParser(description="slopbane deep scan: tokens, structure, copy, code, screenshot")
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--shot", help="rendered screenshot PNG to analyze")
    ap.add_argument("--fail-over", type=int, default=40, help="exit 2 when vibe score exceeds this (default 40)")
    ap.add_argument("--score-only", action="store_true")
    args = ap.parse_args()

    files = [p for p in iter_files(args.paths)
             if os.path.splitext(p)[1].lower() in TEXT_EXTS]
    if not files:
        print("error: no scannable files", file=sys.stderr)
        return 1
    texts = [(p, read_text(p)) for p in files]

    tok_score, tok_f, tok_meta = analyze_tokens(texts)
    str_score, str_f = analyze_structure(texts)
    copy_score, copy_f, copy_meta = analyze_copy(texts)
    code_score, code_f = analyze_code(texts)
    gen_score, gen_f = analyze_genericness(texts)
    shot_score, shot_f, shot_meta = (0, [], {})
    if args.shot:
        shot_score, shot_f, shot_meta = analyze_shot(args.shot)

    parts = {"tokens": tok_score, "structure": str_score, "copy": copy_score, "code": code_score,
             "genericness": gen_score}
    weights = {"tokens": 0.27, "structure": 0.22, "copy": 0.22, "code": 0.18, "genericness": 0.11}
    if args.shot:
        parts["shot"] = shot_score
        weights = {"tokens": 0.22, "structure": 0.18, "copy": 0.18, "code": 0.18, "shot": 0.14,
                   "genericness": 0.10}
    vibe = clamp(sum(parts[k] * weights[k] for k in parts))

    findings = {"tokens": tok_f, "structure": str_f, "copy": copy_f, "code": code_f, "shot": shot_f,
                "genericness": gen_f}
    result = {
        "vibe_score": vibe,
        "subscores": parts,
        "files_scanned": len(files),
        "tokens_meta": tok_meta,
        "copy_meta": copy_meta,
        "shot_meta": shot_meta,
        "findings": findings,
    }
    if args.score_only:
        print(vibe)
    elif args.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"deep scan: {len(files)} files")
        print(f"vibe score: {vibe}/100  (tokens {tok_score}, structure {str_score}, copy {copy_score}, code {code_score}, genericness {gen_score}" +
              (f", shot {shot_score}" if args.shot else "") + ")")
        for name in ("tokens", "structure", "copy", "code", "genericness", "shot"):
            for f in findings[name]:
                print(f"  [{name}] {f}")
    centroid_hit = shot_meta.get("centroid") if args.shot else None
    if centroid_hit and not args.score_only and not args.json:
        print(f"CENTROID FAIL: render sits on the {centroid_hit} centroid; change the direction, not the tint")
    generic_hit = gen_score >= 60
    if generic_hit and not args.score_only and not args.json:
        print(f"GENERIC FAIL: {gen_score}% of sections are stock template kinds; "
              "replace generic sections with product-specific ones, do not reskin them")
    return 2 if (vibe > args.fail_over or centroid_hit or generic_hit) else 0


if __name__ == "__main__":
    sys.exit(main())
