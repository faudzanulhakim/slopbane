#!/usr/bin/env python3
"""spec_compliance.py - measure builder drift against the DESIGN.md spec.

The builder receives the filled DESIGN.md as its spec, but nothing checked
whether the shipped HTML actually uses the tokens it declares. This tool
parses the Tokens table in DESIGN.md (hex colors, font families) and
compares them with the colors and font families actually used in the HTML
(inline <style>, style attributes, and linked local stylesheets).

Usage:
  spec_compliance.py <project> [--html <path>] [--max-off-colors N]

Exit codes: 0 compliant, 2 drift beyond tolerance, 1 usage/io error.
Tolerance: up to N distinct off-token hex colors (default 3) are allowed
(photo-adjacent tints, one-off states); any off-token font family fails.
White, black, and generic font fallbacks are always allowed. rgba() values
whose rgb matches a token hex count as on-token.
"""
import argparse
import os
import re
import sys
from collections import Counter

GENERIC_FONTS = {
    "sans-serif", "serif", "monospace", "system-ui", "ui-sans-serif",
    "ui-serif", "ui-monospace", "inherit", "initial", "unset",
    "-apple-system", "blinkmacsystemfont", "segoe ui", "arial",
    "helvetica", "helvetica neue", "roboto", "noto sans",
}
ALWAYS_COLORS = {"#ffffff", "#000000"}


def norm_hex(h):
    h = h.lower()
    if len(h) == 4:  # #rgb
        return "#" + "".join(c * 2 for c in h[1:])
    return h


def parse_tokens(design_path):
    colors, fonts = set(), set()
    try:
        text = open(design_path, encoding="utf-8", errors="replace").read()
    except OSError:
        return colors, fonts
    # fonts named in the Material system type voice line count as spec fonts
    for m in re.finditer(r"type voice:\s*(.+)", text, re.I):
        for fam in re.split(r"[,;]| and | untuk ", m.group(1)):
            fam = re.sub(r"\d{3}\b", "", fam).strip().strip("'\"").lower()
            fam = re.sub(r"\b(display|body|mono|untuk.*)$", "", fam).strip()
            if fam and len(fam) > 2:
                fonts.add(fam)
    in_tokens = False
    for line in text.splitlines():
        if re.match(r"^##\s+Tokens\b", line, re.I):
            in_tokens = True
            continue
        if in_tokens and re.match(r"^##\s+", line):
            break
        if not in_tokens or not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 2 or cells[0].lower() in ("token", "---"):
            continue
        name, value = cells[0], cells[1]
        for m in re.finditer(r"#[0-9a-fA-F]{3,8}\b", value):
            colors.add(norm_hex(m.group(0)[:7] if len(m.group(0)) > 7 else m.group(0)))
        if "font" in name.lower():
            fam = re.sub(r"\d{3}\b", "", value).strip().strip("'\"")
            if fam:
                fonts.add(fam.lower())
    return colors, fonts


def used_colors(html):
    counts = Counter()
    for m in re.finditer(r"#[0-9a-fA-F]{3,8}\b", html):
        raw = m.group(0)
        counts[norm_hex(raw[:7] if len(raw) > 7 else raw)] += 1
    for m in re.finditer(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)", html):
        r, g, b = (int(m.group(i)) for i in (1, 2, 3))
        counts[f"#{r:02x}{g:02x}{b:02x}"] += 1
    return counts


def used_fonts(html):
    fams = Counter()
    css = "\n".join(re.findall(r"<style[^>]*>(.*?)</style>", html, re.S | re.I))
    css += "\n" + "\n".join(re.findall(r'style="([^"]*)"', html))
    for m in re.finditer(r"font-family\s*:\s*([^;}{\n]+)", css, re.I):
        for part in m.group(1).split(","):
            fam = part.strip().strip("'\"").lower()
            if fam and re.fullmatch(r"[a-z0-9 \-]+", fam) and len(fam) < 40:
                fams[fam] += 1
    # Font-family custom properties (--font-display, --font-body, ...) are
    # also font usage: a starter that ships its placeholder font names
    # (e.g. "TODO-display") must fail here, not silently pass because the
    # names live in :root instead of a font-family declaration. Only
    # family-named properties count; --font-size/--font-weight never do.
    for m in re.finditer(
            r"--[\w-]*(?:font-display|font-body|font-family|font-sans|font-serif|font-mono|font-heading)[\w-]*\s*:\s*([^;}{\n]+)",
            css, re.I):
        for part in m.group(1).split(","):
            fam = part.strip().strip("'\"").lower()
            if fam and re.fullmatch(r"[a-z0-9 \-]+", fam) and len(fam) < 40:
                fams[fam] += 1
    return fams


def linked_stylesheets(html, html_dir):
    """Local stylesheets linked from the HTML, as raw CSS text.

    Only relative hrefs that resolve to a file next to the HTML are read
    (no http(s), no protocol-relative URLs, no absolute paths): the
    starter's placeholder tokens live in starter.css, and a build that
    ships them must be measured, not invisible to the checker.
    """
    out = []
    for m in re.finditer(
            r"<link[^>]*rel=[\"']stylesheet[\"'][^>]*href=[\"']([^\"']+)[\"']",
            html, re.I):
        href = m.group(1).strip()
        if not href or re.match(r"(?i)(https?:)?//|^[a-z][a-z0-9+.-]*:", href):
            continue
        path = os.path.normpath(os.path.join(html_dir, href))
        if os.path.isfile(path):
            try:
                out.append(open(path, encoding="utf-8", errors="replace").read())
            except OSError:
                continue
    return out


def rgb(hexcolor):
    h = hexcolor.lstrip("#")
    if len(h) in (3, 4):
        h = "".join(c * 2 for c in h[:3])
    elif len(h) == 8:
        h = h[:6]
    if len(h) != 6:
        return (0, 0, 0)
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def nearest_dist(color, token_colors):
    if not token_colors:
        return 999.0
    r, g, b = rgb(color)
    return min(((r - tr) ** 2 + (g - tg) ** 2 + (b - tb) ** 2) ** 0.5
               for tr, tg, tb in (rgb(c) for c in token_colors))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--html", default="")
    ap.add_argument("--max-off-colors", type=int, default=3)
    args = ap.parse_args()

    design = os.path.join(args.project, "DESIGN.md")
    if not os.path.isfile(design):
        print("spec compliance: no DESIGN.md in project")
        return 1
    html_path = args.html or os.path.join(args.project, "index.html")
    if not os.path.isfile(html_path):
        print(f"spec compliance: no HTML at {html_path}")
        return 1

    token_colors, token_fonts = parse_tokens(design)
    html = open(html_path, encoding="utf-8", errors="replace").read()
    # base64 image payloads contain hex-like runs; strip data URIs first
    html_clean = re.sub(r"data:[^\"')\s]+", "data:", html)
    # Linked local stylesheets count as part of the build: their colors
    # and fonts are measured the same as inline <style>. Appended inside
    # a synthetic <style> block so used_colors/used_fonts read them.
    for css_text in linked_stylesheets(html_clean, os.path.dirname(os.path.abspath(html_path))):
        css_clean = re.sub(r"data:[^\"')\s]+", "data:", css_text)
        html_clean += "\n<style>\n" + css_clean + "\n</style>"

    colors = used_colors(html_clean)
    fonts = used_fonts(html_clean)

    derived, off_colors = {}, {}
    for c, n in colors.items():
        if c in token_colors or c in ALWAYS_COLORS:
            continue
        if nearest_dist(c, token_colors) <= 70:
            derived[c] = n
        else:
            off_colors[c] = n
    off_fonts = {f: n for f, n in fonts.items()
                 if f not in token_fonts and f not in GENERIC_FONTS}

    print(f"spec compliance: {len(token_colors)} token colors, "
          f"{len(colors)} used colors, {len(derived)} derived tints, "
          f"{len(off_colors)} off-token; "
          f"{len(token_fonts)} token fonts, {len(off_fonts)} off-token")
    for c, n in sorted(derived.items(), key=lambda kv: -kv[1]):
        print(f"  derived tint {c} x{n}")
    for c, n in sorted(off_colors.items(), key=lambda kv: -kv[1]):
        print(f"  off-token color {c} x{n}")
    for f, n in sorted(off_fonts.items(), key=lambda kv: -kv[1]):
        print(f"  off-token font {f} x{n}")

    if len(off_colors) > args.max_off_colors or off_fonts:
        print(f"SPEC COMPLIANCE FAIL: {len(off_colors)} off-token colors "
              f"(max {args.max_off_colors}), {len(off_fonts)} off-token fonts")
        return 2
    print("spec compliance: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
