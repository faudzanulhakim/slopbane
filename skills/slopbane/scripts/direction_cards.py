#!/usr/bin/env python3
"""Direction cards: render research-derived directions for a user pick.

Field lesson (2026-12-23): this tool used to embed seven fixed visual
families and render the product surface inside each one. The owner
rejected the result as generic: whatever the product, the design came
from the embedded list, so every website converged on the same seven
looks. Embedded families are the template. They are gone.

The flow now starts outside this tool. The agent researches shipped
references on the internet first, summarizes what each reference does
well, then derives three to five directions from those references, the
seed world, and the product ritual. Each direction is authored by the
agent as a mini surface with real product content and written into a
directions JSON file. This tool only validates that file and renders
the cards side by side so the user picks. It refuses to invent design:
without --directions it exits with research instructions.

Directions JSON schema:
  {
    "project": "Ruma Node",
    "seed": "airport baggage tags and claim checks",
    "directions": [
      {
        "name": "Claim check ledger",
        "reference_url": "https://www.sonos.com/en-us/home",
        "reference_name": "Sonos home pages",
        "taken": "the trait borrowed from the reference, in one line",
        "composition": "arc and dominant object, in one line",
        "palette": ["#f4efe4", "#141310", "#e4572e"],
        "typography": "type voices and their jobs, in one line",
        "html": "<div class=\\"claim\\">real product content</div>",
        "css": ".dir-claim-check-ledger .claim { color: #141310; }"
      }
    ]
  }

CSS must be scoped under .dir-<slug>, where the slug comes from the
direction name lowercased with non-alphanumerics folded to dashes.

Validation (all deterministic, stdlib only):
  - 3 to 5 directions, each with every field filled in
  - reference_url present, http(s), at least 2 distinct hosts overall
  - palettes of valid hex values; near-identical primaries warned,
    all primaries near-identical failed
  - skeleton similarity: tag and depth sequences of the html fragments
    compared pairwise; over 80 percent similar fails
  - banned defaults: the old default accents, a blue to purple
    gradient, a gradient hero class, placeholder copy, script tags

Usage:
  direction_cards.py --directions directions.json --out cards.html
  direction_cards.py --project "Ruma Node" --directions d.json --out c.html
"""
import argparse
import difflib
import html
import json
import math
import os
import re
import sys
from html.parser import HTMLParser
from urllib.parse import urlparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

REQUIRED_FIELDS = ("name", "reference_url", "reference_name", "taken",
                   "composition", "palette", "typography", "html", "css")
BANNED_HEXES = ("#2b5cff", "#7c3aed")
PLACEHOLDER_COPY = ("lorem" " ipsum", "first card", "second card",
                    "main headline for", "one supporting sentence")
SKELETON_LIMIT = 0.80
PALETTE_NEAR = 40.0

RESEARCH_FIRST = """\
direction_cards.py renders directions, it does not invent them.
No --directions file was given, so there is nothing honest to render.

Do the research first:
  1. Search the internet for shipped references in this product's world.
     Collect real products, not concept shots or template galleries.
  2. Summarize each reference: composition, dominant object, palette,
     type voices, and the one trait worth borrowing.
  3. Derive 3 to 5 directions from those references, the seed world,
     and the product ritual. Each direction gets its own structure.
     Picking from an embedded family list is forbidden; there is none.
  4. Author each direction as a mini surface with the product's real
     content (real headline, real rows, real action) and write the
     directions JSON described in this script's docstring.
  5. Re-run: direction_cards.py --directions <file> --out cards.html
"""


def slugify(name):
    slug = re.sub(r"[^a-z0-9]+", "-", str(name).lower()).strip("-")
    return slug or "direction"


def parse_hex(value):
    m = re.fullmatch(r"#([0-9a-fA-F]{6})", str(value).strip())
    if not m:
        return None
    h = m.group(1)
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgb_distance(a, b):
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


def hue_degrees(rgb):
    r, g, b = (c / 255.0 for c in rgb)
    mx, mn = max(r, g, b), min(r, g, b)
    if mx == mn:
        return None
    d = mx - mn
    if mx == r:
        h = (60 * ((g - b) / d) + 360) % 360
    elif mx == g:
        h = 60 * ((b - r) / d) + 120
    else:
        h = 60 * ((r - g) / d) + 240
    return h


class SkeletonParser(HTMLParser):
    """Tag and depth sequence of a fragment, text stripped."""

    VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input",
            "link", "meta", "source", "track", "wbr"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tokens = []
        self.depth = 0

    def handle_starttag(self, tag, attrs):
        self.tokens.append(f"{tag}@{self.depth}")
        if tag not in self.VOID:
            self.depth += 1

    def handle_startendtag(self, tag, attrs):
        self.tokens.append(f"{tag}@{self.depth}")

    def handle_endtag(self, tag):
        if tag not in self.VOID and self.depth > 0:
            self.depth -= 1


def skeleton(fragment):
    parser = SkeletonParser()
    try:
        parser.feed(fragment)
        parser.close()
    except Exception:
        return []
    return parser.tokens


def skeleton_similarity(a, b):
    if not a or not b:
        return 0.0
    return difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()


def gradient_stops(css):
    """Hex stops of every gradient function in the css, per gradient."""
    out = []
    for m in re.finditer(r"(?:linear|radial|conic)-gradient\(([^)]*)\)",
                         css, re.IGNORECASE):
        out.append(re.findall(r"#[0-9a-fA-F]{6}", m.group(1)))
    return out


def is_blue_purple_gradient(stops):
    hues = [hue_degrees(parse_hex(s)) for s in stops]
    hues = [h for h in hues if h is not None]
    has_blue = any(195 <= h < 255 for h in hues)
    has_purple = any(255 <= h < 325 for h in hues)
    return has_blue and has_purple


def validate(data):
    """Return (errors, warnings). Errors block rendering."""
    errors, warnings = [], []
    if not isinstance(data, dict):
        return ["directions file must contain a JSON object"], warnings
    directions = data.get("directions")
    if not isinstance(directions, list):
        return ["directions file needs a 'directions' list"], warnings
    if len(directions) < 3:
        errors.append(
            f"only {len(directions)} direction(s); research first and "
            "derive at least 3 directions from distinct references")
    if len(directions) > 5:
        errors.append(
            f"{len(directions)} directions is a catalog, not a choice; "
            "keep the strongest 3 to 5")

    hosts, slugs, primaries, skeletons = [], {}, [], []
    for i, d in enumerate(directions):
        label = f"direction {i + 1}"
        if not isinstance(d, dict):
            errors.append(f"{label}: must be a JSON object")
            continue
        name = str(d.get("name", "")).strip()
        if name:
            label = f"direction '{name}'"
        for field in REQUIRED_FIELDS:
            value = d.get(field)
            if value is None or (isinstance(value, str) and not value.strip()):
                errors.append(f"{label}: missing '{field}'")
        for field in ("taken", "composition", "typography"):
            value = str(d.get(field, "")).strip()
            if value and len(value) < 12:
                errors.append(
                    f"{label}: '{field}' is too thin to steer a build; "
                    "state the actual decision in one line")
        slug = slugify(name)
        if slug in slugs:
            errors.append(f"{label}: name collides with '{slugs[slug]}' "
                          f"after slugifying to '{slug}'")
        slugs[slug] = name

        url = str(d.get("reference_url", "")).strip()
        if url:
            parsed = urlparse(url)
            if parsed.scheme not in ("http", "https") or not parsed.netloc:
                errors.append(f"{label}: reference_url must be an http(s) "
                              f"URL to a shipped reference, got '{url}'")
            else:
                hosts.append(parsed.netloc.lower())

        palette = d.get("palette")
        if isinstance(palette, list):
            if len(palette) < 2:
                errors.append(f"{label}: palette needs at least 2 hex values")
            rgbs = [parse_hex(v) for v in palette]
            if any(rgb is None for rgb in rgbs):
                errors.append(f"{label}: palette values must be #rrggbb hex")
            elif rgbs:
                primaries.append((name, rgbs[0]))
        elif palette is not None:
            errors.append(f"{label}: palette must be a list of hex values")

        fragment = str(d.get("html", ""))
        css = str(d.get("css", ""))
        blob = (fragment + "\n" + css).lower()
        for banned in BANNED_HEXES:
            if banned in blob or banned in json.dumps(palette).lower():
                errors.append(
                    f"{label}: banned default accent {banned} present; "
                    "derive color from the reference and the product")
        if "<script" in blob:
            errors.append(f"{label}: script tags are not allowed in a card")
        if "</style" in css.lower():
            errors.append(f"{label}: css must not close its style element")
        for phrase in PLACEHOLDER_COPY:
            if phrase in blob:
                errors.append(f"{label}: placeholder copy '{phrase}' found; "
                              "use the product's real content")
        for stops in gradient_stops(css):
            if is_blue_purple_gradient(stops):
                errors.append(
                    f"{label}: blue to purple gradient is the banned "
                    "default hero; take color behavior from the reference")
        classes = re.findall(r'class="([^"]*)"', fragment)
        for cls in classes:
            words = cls.lower().split()
            if any("gradient" in w and "hero" in w for w in words):
                errors.append(f"{label}: gradient hero class '{cls}' is a "
                              "banned default")
        if css.strip() and f".dir-{slug}" not in css:
            errors.append(
                f"{label}: css must be scoped under .dir-{slug} so cards "
                "cannot leak styles into each other")
        tokens = skeleton(fragment)
        if fragment.strip() and len(tokens) < 4:
            errors.append(f"{label}: html fragment is too small to judge; "
                          "author the product's real core surface")
        skeletons.append((name, tokens))

    if directions and len(set(hosts)) < 2:
        errors.append(
            "all directions trace to one reference host; research wider "
            "and derive directions from at least 2 distinct shipped "
            "references")

    if len(primaries) >= 2:
        distances = []
        for i in range(len(primaries)):
            for j in range(i + 1, len(primaries)):
                dist = rgb_distance(primaries[i][1], primaries[j][1])
                distances.append(dist)
                if dist < PALETTE_NEAR:
                    warnings.append(
                        f"palettes of '{primaries[i][0]}' and "
                        f"'{primaries[j][0]}' start near-identical "
                        f"(primary distance {dist:.0f}); check the "
                        "directions really diverge")
        if distances and max(distances) < PALETTE_NEAR:
            errors.append(
                "every direction starts from a near-identical primary "
                "color; the palettes converged before the user picked")

    for i in range(len(skeletons)):
        for j in range(i + 1, len(skeletons)):
            sim = skeleton_similarity(skeletons[i][1], skeletons[j][1])
            if sim > SKELETON_LIMIT:
                errors.append(
                    f"directions '{skeletons[i][0]}' and "
                    f"'{skeletons[j][0]}' share {sim:.0%} of their tag "
                    "structure; that is one skeleton in two skins. "
                    "Re-derive one composition from its reference")
    return errors, warnings


def taste_advisories():
    """Rejected traits from the taste profile, advisory only."""
    try:
        import taste_profile
        data = taste_profile.load()
    except Exception:
        return []
    lines = []
    for verdict in data.get("verdicts", []):
        if verdict.get("verdict") == "rejected" and verdict.get("family"):
            lines.append(
                f"taste profile: '{verdict['family']}' was rejected "
                "before; do not let a direction drift back into it "
                "without naming the conflict")
    return lines


def card_html(direction):
    slug = slugify(direction["name"])
    swatches = "".join(
        f'<span class="sw" style="background:{html.escape(str(c))}"></span>'
        for c in direction["palette"])
    url = html.escape(str(direction["reference_url"]), quote=True)
    return f"""
<section class="direction-card">
  <h2>{html.escape(str(direction["name"]))}</h2>
  <dl class="meta">
    <div><dt>Reference</dt><dd><a href="{url}">{html.escape(str(direction["reference_name"]))}</a></dd></div>
    <div><dt>Taken</dt><dd>{html.escape(str(direction["taken"]))}</dd></div>
    <div><dt>Composition</dt><dd>{html.escape(str(direction["composition"]))}</dd></div>
    <div><dt>Typography</dt><dd>{html.escape(str(direction["typography"]))}</dd></div>
    <div><dt>Palette</dt><dd class="swatches">{swatches}</dd></div>
  </dl>
  <div class="dir-{slug} surface">{direction["html"]}</div>
  <style>{direction["css"]}</style>
</section>"""


def render_page(project, seed, directions):
    seed_note = f" Seed world: {html.escape(str(seed))}." if seed else ""
    cards = "".join(card_html(d) for d in directions)
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Direction cards: {html.escape(project)}</title>
<style>
  *{{box-sizing:border-box}}
  body{{font-family:system-ui,sans-serif;background:#f2f2f2;color:#1a1a1a;margin:0;padding:24px}}
  h1{{font-size:20px;margin:0 0 4px}}
  .sub{{color:#555;font-size:13px;margin:0 0 20px}}
  .grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(360px,1fr));gap:20px;align-items:start}}
  .direction-card{{background:#fff;border:1px solid #ddd;padding:16px}}
  .direction-card h2{{font-size:16px;margin:0 0 10px}}
  .meta{{margin:0 0 14px;font-size:12px}}
  .meta div{{display:grid;grid-template-columns:92px 1fr;gap:8px;padding:3px 0}}
  .meta dt{{color:#777}}
  .meta dd{{margin:0}}
  .swatches .sw{{display:inline-block;width:18px;height:18px;border:1px solid #ccc;margin-right:4px;vertical-align:middle}}
  .surface{{border:1px solid #e2e2e2;overflow:hidden}}
</style></head><body>
<h1>Pick a visual direction: {html.escape(project)}</h1>
<p class="sub">Each direction was derived from a shipped reference found in research. Pick one; the full build follows that choice.{seed_note}</p>
<div class="grid">{cards}</div>
</body></html>"""


def main():
    ap = argparse.ArgumentParser(
        description="Render research-derived direction cards for a user pick.")
    ap.add_argument("--project", default="",
                    help="project name; defaults to the JSON 'project' field")
    ap.add_argument("--out", default="", help="output HTML path")
    ap.add_argument("--directions", default="",
                    help="directions JSON authored after reference research")
    ap.add_argument("--validate-only", action="store_true",
                    help="validate the directions JSON and exit")
    # Removed embedded-family options, accepted so old invocations fail
    # with guidance instead of an argparse error.
    for flag in ("--accent", "--skip", "--headline", "--sub", "--cta",
                 "--rows", "--seed", "--seed-idea"):
        ap.add_argument(flag, default=None, help=argparse.SUPPRESS)
    ap.add_argument("--include-rejected", action="store_true",
                    help=argparse.SUPPRESS)
    args = ap.parse_args()

    legacy_flags = (("--accent", "accent"), ("--skip", "skip"),
                    ("--headline", "headline"), ("--sub", "sub"),
                    ("--cta", "cta"), ("--rows", "rows"),
                    ("--seed", "seed"), ("--seed-idea", "seed_idea"))
    legacy = [flag for flag, attr in legacy_flags
              if getattr(args, attr) is not None]
    if args.include_rejected:
        legacy.append("--include-rejected")
    if legacy:
        print("note: embedded-family options are removed and ignored "
              f"({', '.join(legacy)}). Directions now come from "
              "reference research, authored as a --directions JSON file.")

    if not args.directions:
        print(RESEARCH_FIRST, file=sys.stderr)
        return 2
    try:
        with open(args.directions, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError) as exc:
        print(f"cannot read directions file: {exc}", file=sys.stderr)
        return 2

    errors, warnings = validate(data)
    for line in taste_advisories():
        print(line)
    for warning in warnings:
        print(f"warning: {warning}")
    if errors:
        for error in errors:
            print(f"error: {error}", file=sys.stderr)
        print("directions rejected; fix the research or the authoring, "
              "not the validator", file=sys.stderr)
        return 2

    directions = data["directions"]
    if args.validate_only:
        print(f"directions valid: {len(directions)} directions, "
              f"{len({urlparse(d['reference_url']).netloc.lower() for d in directions})} "
              "reference hosts")
        return 0
    project = args.project or str(data.get("project", "")).strip()
    if not project:
        print("error: no project name; pass --project or set 'project' "
              "in the directions JSON", file=sys.stderr)
        return 2
    if not args.out:
        print("error: --out is required when rendering", file=sys.stderr)
        return 2
    page = render_page(project, data.get("seed", ""), directions)
    with open(args.out, "w", encoding="utf-8") as fh:
        fh.write(page)
    print(f"wrote {args.out} with {len(directions)} research-derived "
          "direction cards")
    return 0


if __name__ == "__main__":
    sys.exit(main())
