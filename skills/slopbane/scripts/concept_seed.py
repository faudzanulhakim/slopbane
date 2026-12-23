#!/usr/bin/env python3
"""concept_seed.py - anti-convergence direction assignment (stdlib only).

Models converge on the category default. This script deals a direction
from a fixed catalog of visual worlds, deterministically per seed, so a
run cannot quietly pick the safest average. The assigned direction is
binding in the dimensions the brief leaves open. A direction the user
pins whole, in their own words, beats the roll always.

Usage:
  python3 concept_seed.py --mode Persuade --seed "warung kopi senja"
  python3 concept_seed.py --mode Operate --seed myapp --reroll 1
  python3 concept_seed.py --mode Read --seed docs --register safer
  python3 concept_seed.py --list

Output: assigned world, three challengers, and the weighing procedure.
The agent fuses each challenger with product truth, gives a verdict
(wins, competitive, declined), and raises the assigned direction with
one discipline from each declined challenger before presenting it.
"""

import argparse
import hashlib
import json
import os
import re
import sys

# Original catalog. Fields: id, name, family, energy (1-3), modes,
# ground, type voice, signature, risk.
WORLDS = [
    ("ledger", "Paper ledger and ruled forms", "print", 1, ["Operate", "Read"],
     "warm paper white, ink black, one stamp red",
     "tabular serif for figures, plain grotesque for labels",
     "ruled lines that carry real data, stamps only for real states",
     "can read bureaucratic if the product is playful"),
    ("fieldnotes", "Field notebook and specimen labels", "print", 2, ["Read", "Experience", "Persuade"],
     "cream stock, pencil graphite, specimen tag ochre",
     "hand-set small caps labels, readable serif body",
     "margin notes and taped-in artifacts as the layout system",
     "handwriting fonts turn costume fast, keep them out"),
    ("wayfinding", "Transit wayfinding signage", "signage", 1, ["Operate", "Persuade"],
     "signal white, deep transit blue, safety yellow used once",
     "one grotesque, huge numerals, strict left alignment",
     "arrows and line diagrams that actually navigate",
     "cold if the brand needs warmth"),
    ("workshop", "Workshop bench and tool marks", "industrial", 2, ["Operate", "Persuade"],
     "bench grey, oiled wood brown, chalk white",
     "stencilled display sparingly, mono only for measurements",
     "measurements, cut lines and tolerances as decoration that informs",
     "mono everywhere becomes the costume this skill bans"),
    ("market", "Night market stall signage", "signage", 3, ["Persuade", "Experience"],
     "deep night indigo, lantern amber, painted red",
     "condensed painted lettering for headlines, clean sans for prices",
     "price tags and hanging signs as the card system",
     "busy at Operate density, keep it to Persuade surfaces"),
    ("archive", "Photo archive and contact sheets", "photography", 2, ["Experience", "Read"],
     "darkroom charcoal, print white, grease pencil orange",
     "caption grotesque, dates and frame numbers as metadata",
     "contact-sheet grids where every frame is a real image",
     "needs real photography, stock kills it"),
    ("blueprint", "Drafting table and title blocks", "technical drawing", 1, ["Operate", "Read"],
     "drafting blue ground or white with blue linework, one red revision mark",
     "lettering-style caps for titles, humanist sans for notes",
     "title blocks, revision triangles and dimension lines that label real things",
     "grid background rule applies, the drawing must be the content"),
    ("radio", "Shortwave radio dials and logbooks", "instrument", 2, ["Operate", "Experience"],
     "bakelite brown-black, dial cream, needle red",
     "engraved caps, tabular numerals for frequencies and times",
     "tuning scale as the progress and navigation metaphor",
     "instrument costume risk on Operate, use the logbook side there"),
    ("kitchen", "Recipe cards and kitchen tickets", "print", 2, ["Persuade", "Operate"],
     "ticket white, carbon blue, pencil grey",
     "typewriter-adjacent face for tickets, warm serif for names",
     "order tickets and recipe cards as the component system",
     "typewriter face on body text hurts reading, labels only"),
    ("harbor", "Harbor charts and tide tables", "cartography", 1, ["Read", "Operate"],
     "chart buff, sounding blue, magenta only for real warnings",
     "chart lettering for places, tabular figures for tides",
     "depth soundings and tide curves drawn from real data",
     "magenta warning color must stay rare or it lies"),
    ("theater", "Theater playbills and stage bills", "print", 3, ["Persuade", "Experience"],
     "playbill cream, blackletter-free bold condensed, curtain red",
     "one display face at full commitment, quiet sans for details",
     "billing order as hierarchy, cast lists as feature lists",
     "display face must be sourced and self-hosted, never a system face"),
    ("lab", "Lab bench protocols and labels", "technical", 1, ["Operate", "Read"],
     "bench white, label tape yellow, marker black",
     "protocol sans, strict numbering only where sequence matters",
     "tape labels and protocol steps as the UI chrome",
     "numbered steps rule applies, sequence must carry information"),
    ("garden", "Seed packets and garden almanacs", "print", 2, ["Persuade", "Read"],
     "packet cream, leaf green, soil brown",
     "almanac serif, small caps for seasons and zones",
     "seed packet fronts as cards, planting calendars as timelines",
     "botanical illustration must be real or custom, never stock blobs"),
    ("transit-map", "Metro maps and line diagrams", "cartography", 2, ["Operate", "Persuade"],
     "map white, line colors owned by the product data",
     "map grotesque, station-name hierarchy",
     "the product journey drawn as a line with real stops",
     "line colors need a data reason, rainbow lines are slop"),
    ("press", "Letterpress posters and broadsides", "print", 3, ["Persuade", "Experience"],
     "poster stock, two inks maximum, impression texture from the subject",
     "wood-type display, one text face",
     "two-ink discipline and oversized type as the whole system",
     "texture must come from the subject world, not a grain overlay"),
    ("observatory", "Star charts and ephemerides", "cartography", 2, ["Read", "Experience"],
     "night chart navy, chart white, one amber for the observed object",
     "ephemeris tables, coordinates as metadata",
     "real plotted data as the hero, never decorative starfields",
     "decorative space gradients are the category default, banned here"),
    ("atelier", "Tailor atelier and pattern paper", "craft", 2, ["Persuade", "Experience"],
     "pattern tissue tan, tailor chalk white, thread colors from the product",
     "pattern notation caps, elegant serif for names",
     "pattern pieces, seam allowances and measurements as layout",
     "dashed lines must mean cut or fold, not decoration"),
    ("newsroom", "Broadsheet newspaper front pages", "print", 2, ["Read", "Persuade"],
     "newsprint grey-white, ink black, one spot color",
     "headline serif with real hierarchy, column rules",
     "front-page hierarchy: one lead story, columns, folios",
     "fake news chrome without editorial content reads as costume"),
    ("cockpit", "Aircraft checklists and placards", "instrument", 1, ["Operate"],
     "placard white, checklist black, caution amber for real cautions",
     "placard grotesque, read-and-do numbering",
     "challenge-response checklist as the task flow",
     "caution colors only for real caution states"),
    ("museum", "Museum wall labels and accession numbers", "institutional", 1, ["Experience", "Read"],
     "gallery white, label grey, accession black",
     "wall-label sans, object titles in serif italic sparingly",
     "accession numbers and provenance lines as metadata system",
     "gallery white is the sterile default unless the labels carry it"),
    ("radio-station", "Community radio schedules and cue sheets", "broadcast", 2, ["Persuade", "Operate"],
     "cue sheet white, on-air red used once, pencil timings",
     "schedule grid type, timings in tabular figures",
     "program grid and cue marks as the scheduling UI",
     "on-air red everywhere stops meaning on air"),
    ("apothecary", "Apothecary labels and dosage cards", "print", 1, ["Operate", "Read"],
     "label cream, bottle green, dosage black",
     "label serif for names, strict sans for dosage",
     "dosage cards and label hierarchy as the information system",
     "medical claims need real evidence, the world does not license them"),
    ("dockyard", "Dockyard manifests and crate stencils", "industrial", 2, ["Operate", "Persuade"],
     "crate timber, stencil black, manifest carbon blue",
     "stencil display for marks, manifest sans for lists",
     "stencilled crate marks and manifest tables as components",
     "stencil on body text is unreadable, marks only"),
    ("observatory-dome", "Planetarium programs and star wheels", "instrument", 3, ["Experience", "Persuade"],
     "dome black, program cream, one projected amber",
     "program serif, rotating wheel diagrams drawn from real data",
     "the star wheel as the signature interactive",
     "needs one real interactive, a static dome photo is stock"),
    ("railway", "Railway signaling and timetable boards", "instrument", 1, ["Operate", "Read"],
     "board off-white, signal black, signal red for real stops only",
     "timetable grotesque, tabular departure figures",
     "departure-board rows and signal aspects as the status system",
     "signal red must mean stop, never decoration"),
    ("herbarium", "Botanical herbarium sheets", "print", 2, ["Read", "Experience"],
     "sheet cream, specimen green, pencil graphite",
     "label serif for names, small caps for family and locality",
     "mounted-specimen layout: one object, label block, provenance line",
     "pressed-plant decoration without specimens is wallpaper"),
    ("baggage", "Airport baggage tags and claim checks", "signage", 2, ["Persuade", "Operate"],
     "tag white, route-code black, tag orange used once",
     "huge route codes, stub mono for numbers",
     "tag-and-stub components: main card plus tear-off summary",
     "airport chrome without a journey reads as theme park"),
    ("arcade", "Vintage arcade cabinets and marquees", "signage", 3, ["Experience", "Persuade"],
     "cabinet near-black, marquee magenta, screen phosphor green sparingly",
     "marquee display face, score numerals in mono",
     "high-score tables and credit counters drawn from real data",
     "neon everywhere is the category default, one marquee moment only"),
    ("contour", "Topographic contour maps", "cartography", 1, ["Read", "Operate"],
     "map buff, contour brown, water blue for real water only",
     "map lettering for places, spot heights as metadata",
     "elevation profiles and contour intervals from real data",
     "contour lines as background texture are banned, data or nothing"),
    ("jobshop", "Print shop job tickets and proof marks", "print", 2, ["Persuade", "Read"],
     "job-ticket stock, proof blue, pencil grey",
     "ticket sans, proofreader marks only where they correct real text",
     "job ticket as the order component: spec, quantity, due date",
     "proof marks as decoration lie about the process"),
    ("aquarium", "Aquarium tank labels and feeding charts", "institutional", 2, ["Experience", "Read"],
     "tank deep teal, label white, feeding-chart amber",
     "tank-label sans, Latin names in italic serif",
     "tank labels: common name, Latin name, range, feeding times",
     "underwater gradients are the category default, labels carry it"),
    ("bakery", "Bakery proofing schedules and oven logs", "print", 2, ["Operate", "Persuade"],
     "flour cream, crust brown, oven-log pencil",
     "logbook sans, bake times in tabular figures",
     "proofing schedule as the timeline, oven log as the record",
     "rustic script fonts turn costume fast, keep them out"),
    ("loom", "Textile loom patterns and weave drafts", "craft", 2, ["Experience", "Persuade"],
     "draft paper, madder red thread, warp grey",
     "draft notation for structure, warm serif for names",
     "weave draft grids where the pattern is the real product data",
     "pattern swatches must be the actual weave, not clip-art"),
    ("watchmaker", "Watchmaker bench cards and timing logs", "instrument", 1, ["Operate", "Read"],
     "bench charcoal, card cream, brass for real markers",
     "timing-log numerals, engraved caps for calibre names",
     "timing-machine traces and rate logs as the data display",
     "luxury gold gradients are the category default, brass stays small"),
    ("ferry", "Ferry timetables and vehicle deck plans", "signage", 1, ["Operate", "Read"],
     "timetable white, sea teal, deck-plan grey",
     "timetable grotesque, lane numbers huge",
     "deck plan as the capacity diagram, sailings as the schedule table",
     "nautical clip-art kills it, the plan must carry real capacity"),
    ("survey", "Land survey field books and benchmarks", "technical", 1, ["Operate", "Read"],
     "field-book buff, survey orange for real marks, pencil black",
     "field-book hand for notes (sparingly), tabular bearings",
     "benchmark markers and traverse tables as the record system",
     "orange must mark real points, never brand decoration"),
    ("streaming", "Video streaming platform interface", "digital", 3, ["Persuade", "Experience"],
     "deep screen black, one electric brand color, poster art carries the rest",
     "heavy grotesque for titles, quiet sans for metadata",
     "poster rails and continue-watching rows drawn from real catalog data",
     "dark ground plus violet glow is the generated default, the brand color must be owned"),
    ("game-hud", "Game heads-up display and menus", "digital", 3, ["Experience", "Persuade"],
     "dark field, one phosphor accent, alert red only for real danger",
     "condensed caps for status, tabular numerals for resources",
     "resource bars and minimaps that report real state, never decoration",
     "HUD chrome on a non-game product reads as costume, the state must be real"),
    ("app-native", "Mobile app grammar: pockets, shortcuts, bottom nav", "digital", 2, ["Operate", "Persuade"],
     "saturated brand color leading, warm off-white ground, colorful pocket fills",
     "rounded grotesque, oversized balance numerals, greeting by name",
     "named pockets as the organizing unit, shortcut grids, eye-toggle amounts",
     "promo banners and badge spam are the category default, one badge maximum"),
    ("social-feed", "Social feed and story rails", "digital", 2, ["Experience", "Persuade"],
     "white or true-black ground, avatar rings in one owned color, media carries color",
     "system grotesque, names semibold, timestamps quiet",
     "story rails and threaded replies as the information system",
     "fake engagement chrome without real content is slop, the feed must be the product"),
    ("poster-pop", "Bold concert posters and Swiss typographic posters", "print", 3, ["Persuade", "Experience"],
     "two saturated inks on flat ground, no gradients",
     "one grotesque at poster scale, type is the image",
     "oversized type blocks and rotated billing lines as the layout",
     "type at poster scale with nothing to say is shouting, the words must earn it"),
    ("broadcast", "Sports broadcast graphics and lower thirds", "digital", 2, ["Operate", "Experience"],
     "deep navy or black field, signal yellow and white, team colors from real data",
     "condensed grotesque for scores, tabular figures for clocks",
     "score bugs, stat straps and replay wipes that report live state",
     "broadcast chrome without live data is a screensaver"),
    ("music-player", "Music player and album artwork systems", "digital", 2, ["Experience", "Persuade"],
     "artwork-led color, dark or white ground that steps back",
     "track titles bold, artist names quiet, durations tabular",
     "now-playing bar and queue as persistent chrome, artwork as the palette source",
     "fake waveforms are decoration, the waveform must be the audio"),
    ("candy-commerce", "Color-block commerce and sticker-pack branding", "digital", 3, ["Persuade"],
     "flat saturated color blocks, white cards, one black for text",
     "chunky grotesque, prices oversized, labels as stickers",
     "sticker badges and color-block sections that sort real categories",
     "color blocks without a sorting job are confetti"),
    ("esports", "Esports team sites and match pages", "digital", 3, ["Persuade", "Experience"],
     "near-black ground, team color at full saturation, white type",
     "italic condensed display, mono only for match stats",
     "match cards, bracket diagrams and player stats from real results",
     "angular clip-paths everywhere are the category default, angles must mean speed or rank"),
    ("neon-city", "Night city signage done with discipline", "signage", 3, ["Persuade", "Experience"],
     "wet-asphalt dark, ONE electric accent, warm window light as second note",
     "signage grotesque, one script moment maximum",
     "sign hierarchy: one hero sign, supporting signs quieter",
     "violet-plus-cyan on dark is the glow centroid, pick one accent and defend it"),
    ("barely-there", "Barely-there UI: hairlines and whitespace as structure", "digital", 1, ["Operate", "Read", "Persuade"],
     "near-white or near-black ground, one ink, hairlines at low opacity",
     "one grotesque, weight contrast does the work, tabular numerals",
     "hairline structure and whitespace as the layout system; one oversized display line",
     "too quiet to read as designed; needs one dominant element or it is the washed centroid"),
    ("tactile", "Tactile realism: material from the product world as ground", "craft", 2, ["Persuade", "Experience"],
     "paper stock, grain, grid or blueprint lines from the product world, one flat accent",
     "grotesque with a texture note, mono only for measurements",
     "real material texture from the product world as the ground, never a grain overlay",
     "texture as decoration lies; it must come from the subject world"),
    ("kinetic-type", "Kinetic type hero: the headline is the visual", "digital", 3, ["Persuade", "Experience"],
     "flat ground, one ink, one accent reserved for the headline moment",
     "variable display face at hero scale, weight and width as motion axes",
     "the headline is the visual: oversized kinetic type, one choreographed entrance",
     "type with nothing to say is shouting; the words must earn the scale"),
    ("single-hue", "Single-hue commit: one colour owned hard", "digital", 2, ["Persuade", "Operate"],
     "one saturated hue committed hard: tints, shades and desaturated variants of that hue only",
     "one grotesque family, hue steps carry hierarchy, not a second color",
     "single-hue OKLCH ramp as the whole palette; hue discipline is the identity",
     "one hue done timidly reads as a tint accident; commit or pick another system"),
    ("dark-maximal", "Dark-first controlled maximalism: layered, dense, one hierarchy", "digital", 3, ["Persuade", "Experience"],
     "dark-first ground, layered surfaces, one owned accent, rich detail without chaos",
     "heavy grotesque titles, quiet sans for metadata, tabular figures",
     "controlled maximalism: layered overlapping compositions with unequal importance",
     "maximalism without a hierarchy is noise; one element must dominate"),
    ("anti-grid", "Anti-grid editorial: off-grid magazine composition", "print", 3, ["Persuade", "Experience", "Read"],
     "editorial ground, off-grid columns, overlapping elements, one rule family",
     "oversized serif or grotesque display, column rules as structure",
     "asymmetric editorial composition: off-center content, overlapping elements, diagonal flow",
     "broken grid without a reason reads as a mistake; every break needs a product reason"),
]


TASTE_HOME = (os.environ.get("SLOPBANE_HOME") or os.environ.get("SLOPANE_HOME")
              or os.path.expanduser("~/.slopbane"))
REGISTRY = os.path.join(TASTE_HOME, "used-worlds.json")
TASTE_PATH = os.path.join(TASTE_HOME, "taste-profile.json")

# Taste families are material-system names ("flat editorial", "dark
# glow"); world families are catalog names ("print", "signage"). This
# alias map bridges the known cases; token matching covers the rest.
TASTE_ALIASES = {
    "poster-pop": ["poster-pop"],
    "candy-commerce": ["candy-commerce"],
    "warm-paper": ["ledger", "fieldnotes", "garden", "herbarium"],
    "flat-label": ["poster-pop", "press", "theater"],
    "generic-dashboard": ["app-native", "barely-there"],
    "editorial": ["print"],
    "glow": ["arcade", "neon-city", "esports"],
    "costume": ["market", "bakery"],
    "instrument": ["instrument"],
    "hairline": ["print"],
}


def load_rejected():
    """Rejected material families from the taste profile (user verdicts)."""
    try:
        data = json.load(open(TASTE_PATH, encoding="utf-8"))
    except (OSError, ValueError):
        return []
    out = []
    for v in data.get("verdicts", []):
        if v.get("verdict") == "rejected" and v.get("family"):
            fam = v["family"].strip().lower()
            if fam not in out:
                out.append(fam)
    return out


def load_accepted():
    """Accepted material families from the taste profile (user verdicts)."""
    try:
        data = json.load(open(TASTE_PATH, encoding="utf-8"))
    except (OSError, ValueError):
        return []
    out = []
    for v in data.get("verdicts", []):
        if v.get("verdict") == "accepted" and v.get("family"):
            fam = v["family"].strip().lower()
            if fam not in out:
                out.append(fam)
    return out


def taste_weight(w, accepted):
    """Keyword overlap between a world and accepted taste families."""
    hay = " ".join([w[0], w[1], w[2], w[5]]).lower()
    score = 0
    for fam in accepted:
        for tok in re.split(r"[\s()]+", fam):
            if len(tok) >= 4 and tok in hay:
                score += 1
    return score


def world_matches_rejected(w, rejected):
    hay = " ".join([w[0], w[1], w[2], w[5]]).lower()
    for fam in rejected:
        for tok, targets in TASTE_ALIASES.items():
            if tok in fam and (w[2] in targets or w[0] in targets):
                return fam
        for tok in re.split(r"[\s()]+", fam):
            if len(tok) >= 5 and tok in hay:
                return fam
    return None


def load_used():
    try:
        with open(REGISTRY, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return []


def save_used(world_id, seed_text):
    used = load_used()
    used.append({"world": world_id, "seed": seed_text})
    os.makedirs(os.path.dirname(REGISTRY), exist_ok=True)
    with open(REGISTRY, "w", encoding="utf-8") as fh:
        json.dump(used, fh, indent=2)


def a_name(w):
    return w[1]


# Vivid worlds that lock fresh accounts into one bright costume
# (field lesson 2026-12-23). Down-weighted, never banned: a pinned
# brief or a recorded justification still reaches them.
DOWNWEIGHTED = {"poster-pop", "candy-commerce", "arcade", "esports",
                "neon-city", "kinetic-type"}


def pick(seed_text, mode, reroll, register, avoid_used=True):
    pool = [w for w in WORLDS if mode in w[4]]
    if register == "safer":
        pool = [w for w in pool if w[3] <= 2] or pool
    elif register == "bolder":
        pool = [w for w in pool if w[3] >= 2] or pool
    # Rejected families are always excluded when the pool allows it;
    # used worlds are avoided by default so consecutive builds diverge.
    rejected = load_rejected()
    fresh = [w for w in pool if not world_matches_rejected(w, rejected)]
    if len(fresh) >= 4:
        pool = fresh
    if avoid_used:
        used_ids = {u["world"] for u in load_used()}
        fresh = [w for w in pool if w[0] not in used_ids]
        if len(fresh) >= 4:
            pool = fresh
    digest = hashlib.sha256(f"{seed_text}|{mode}|{reroll}|{register}".encode()).hexdigest()
    accepted = load_accepted()
    # Taste-weighted: worlds overlapping accepted families rank first;
    # the digest keeps the order deterministic for a fixed profile.
    def rank(w):
        # Taste nudges the roll, never locks it: a small bonus on the
        # hash position, so accepted families surface more often
        # without dealing the same worlds for every brief. Vivid
        # down-weighted worlds take a large penalty instead.
        pos = int(hashlib.sha256(f"{digest}|{w[0]}".encode()).hexdigest(), 16) / 16**64
        if taste_weight(w, accepted):
            pos -= 0.15
        if w[0] in DOWNWEIGHTED and register != "bolder":
            pos += 0.85
        return pos
    order = sorted(pool, key=rank)
    return order[0], order[1:4]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="Persuade", choices=["Persuade", "Operate", "Read", "Experience"])
    ap.add_argument("--seed", default="project")
    ap.add_argument("--reroll", type=int, default=0)
    ap.add_argument("--register", default="plain", choices=["plain", "safer", "bolder"])
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--surface", default="landing",
                    choices=["landing", "dashboard", "commerce", "docs", "tool"])
    ap.add_argument("--mix", action="store_true",
                    help="fuse assigned world (form) with first challenger (material)")
    ap.add_argument("--avoid-used", action="store_true", default=True,
                    help="skip worlds already used by earlier projects (default)")
    ap.add_argument("--allow-used", dest="avoid_used", action="store_false",
                    help="allow worlds already used by earlier projects")
    ap.add_argument("--register-used", action="store_true",
                    help="record the assigned world in the used-worlds registry")
    args = ap.parse_args()

    if args.list:
        for w in WORLDS:
            print(f"{w[0]}\t{w[1]}\tenergy {w[3]}\t{','.join(w[4])}")
        print(f"\n{len(WORLDS)} worlds.")
        return 0

    assigned, challengers = pick(args.seed, args.mode, args.reroll, args.register,
                                 avoid_used=args.avoid_used)
    if args.register_used:
        save_used(assigned[0], args.seed)

    def fmt(w):
        return {"id": w[0], "name": w[1], "family": w[2], "energy": w[3],
                "ground": w[5], "type": w[6], "signature": w[7], "risk": w[8]}

    surface_note = {
        "landing": "Persuade surface: anti-convergence leads. One category scan to prevent accidental clones.",
        "dashboard": "Operate surface: category grammar leads (status row, RED/USE rows, threshold semantics, filters). Research 3-5 real references first (references/category-references.md). The seed supplies surface language only; reject any direction that breaks the five-second rule.",
        "commerce": "Mixed surface: category grammar for product/cart/checkout flows, character in brand surfaces. Research 3-5 references first.",
        "docs": "Read surface: category grammar for navigation, search, code blocks; character in type and tone. Research 3-5 references first.",
        "tool": "Operate surface: category grammar for the core task flow; character in empty states, microcopy, one signature mechanism. Research 3-5 references first.",
    }[args.surface]

    mix = None
    if args.mix and challengers:
        m = fmt(challengers[0])
        mix = {"form_world": assigned[0], "material_world": m["id"],
               "instruction": (f"Form from {a_name(assigned)}: layout, type voice, signature. "
                               f"Material from {m['name']}: ground, palette objects, surface texture. "
                               "Fuse with product truth; clarity wins.")}

    rejected = load_rejected()
    assigned_conflict = world_matches_rejected(assigned, rejected)

    if args.json:
        out = {"mode": args.mode, "seed": args.seed, "reroll": args.reroll,
               "register": args.register, "surface": args.surface,
               "surface_note": surface_note, "assigned": fmt(assigned),
               "challengers": [fmt(c) for c in challengers],
               "rejected_before": rejected,
               "assigned_conflict": assigned_conflict,
               "justification_required": assigned[0] in DOWNWEIGHTED}
        if mix:
            out["mix"] = mix
        print(json.dumps(out, indent=2))
        return 0

    print(f"SURFACE: {args.surface}. {surface_note}\n")
    if rejected:
        print("REJECTED-BEFORE (taste profile, from user verdicts): "
              + "; ".join(rejected))
        print("Do not propose these families again without naming the conflict.\n")
    if assigned_conflict:
        print(f"TASTE CONFLICT: the assigned world matches rejected family "
              f"'{assigned_conflict}'. Re-roll with --avoid-used or name the "
              f"conflict to the user before building.\n")

    if assigned[0] in DOWNWEIGHTED:
        print("JUSTIFICATION REQUIRED: assigned world is a down-weighted "
              "vivid world. Record in DESIGN.md why this product earns it "
              "and which shipped reference proves the fit, or re-roll.\n")
    a = fmt(assigned)
    print(f"ASSIGNED: {a['name']} ({a['id']}, {a['family']}, energy {a['energy']})")
    print(f"  Ground: {a['ground']}")
    print(f"  Type: {a['type']}")
    print(f"  Signature: {a['signature']}")
    print(f"  Honest risk: {a['risk']}")
    if mix:
        print(f"\nMIX: {mix['instruction']}")
    print("\nCHALLENGERS (fuse each with product truth before judging):")
    for c in challengers:
        f = fmt(c)
        print(f"  - {f['name']} ({f['id']}): {f['signature']}. Risk: {f['risk']}")
    print("\nPROCEDURE:")
    print("  0. Research the category first (references/category-references.md): 3-5 real references, grammar recorded in DESIGN.md. For Operate surfaces the grammar constrains this round.")
    print("  1. The category default page and its opposite are the rut. Neither is a candidate. (Persuade surfaces; Operate surfaces keep category grammar and vary surface language.)")
    print("  2. Fuse each challenger: challenger supplies form, product supplies facts, clarity wins.")
    print("  3. Verdict per challenger on audience identification and product clarity: wins, competitive, declined.")
    print("  4. From each declined challenger, name one discipline the assigned direction lacks and raise it. A donation is discipline, never clothes.")
    print("  5. Present the assigned direction with raises as named lines, plus full-card alternates for wins and competitive.")
    print("  6. A direction the user pins whole beats this roll. Re-roll with --reroll N, --register safer or bolder.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
