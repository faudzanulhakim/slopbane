#!/usr/bin/env python3
"""Searchable design catalog: style, palette and type candidates per project kind.

Design intelligence as data instead of vibes. Query before building:
  catalog_search.py --kind software
  catalog_search.py --kind place --mood warm
  catalog_search.py --search fintech
Returns candidate styles with a palette sketch and type pairing sketch.
The catalog proposes; the direction round (references/direction.md) decides.
Stdlib only. Exit 0 (search tool, not a gate); with --strict it abstains
(exit 3, NO MATCH) when nothing fits, instead of returning an empty list
that invites invention.
"""
import argparse
import json
import sys

CATALOG = [
    # kind: software
    {"kind": "software", "style": "Quiet console", "mood": "precise", "palette": "ink on paper-white, one cobalt action, hairline borders", "type": "IBM Plex Sans + Plex Mono", "note": "operate surfaces; density over decoration"},
    {"kind": "software", "style": "Editorial SaaS", "mood": "confident", "palette": "warm off-white, near-black text, single saturated brand", "type": "Fraunces + Public Sans", "note": "persuade pages that must not look like every SaaS"},
    {"kind": "software", "style": "Terminal native", "mood": "technical", "palette": "true black ground, phosphor-free green avoided; amber text on charcoal", "type": "JetBrains Mono throughout", "note": "developer tools; mono is the identity, keep neon out"},
    {"kind": "software", "style": "Paper dashboard", "mood": "calm", "palette": "cream ground, graphite ink, status as words not lights", "type": "Source Serif + Inter", "note": "light-first ops; anti-centroid against dark consoles"},
    {"kind": "software", "style": "Blueprint", "mood": "technical", "palette": "drafting blue lines on white, red annotation marks", "type": "Space Grotesk + Space Mono", "note": "infra and engineering tools"},
    # kind: gaming
    {"kind": "gaming", "style": "Arcade cabinet", "mood": "loud", "palette": "deep navy, signal yellow, magenta used once", "type": "Archivo Black + Archivo", "note": "loud is allowed; neon still is not"},
    {"kind": "gaming", "style": "Minimal esports", "mood": "sharp", "palette": "black and white, one team color", "type": "Anton + Inter", "note": "scoreboard typography, tabular numbers"},
    # kind: tech (hardware)
    {"kind": "tech", "style": "Spec sheet", "mood": "precise", "palette": "white, graphite, one safety orange", "type": "IBM Plex Sans + Plex Mono", "note": "datasheet grammar: tables, tolerances, dimensions"},
    {"kind": "tech", "style": "Lab bench", "mood": "tactile", "palette": "bench grey, oiled wood, chalk marks", "type": "Anton + Work Sans", "note": "maker hardware; photographs of the bench lead"},
    # kind: product
    {"kind": "product", "style": "Gallery white", "mood": "quiet", "palette": "white, warm grey, product color does the talking", "type": "Fraunces + Inter", "note": "one product per screen, photograph-led"},
    {"kind": "product", "style": "Workshop catalog", "mood": "honest", "palette": "kraft, ink, stamp red", "type": "Barlow Condensed + Barlow", "note": "tools and goods; prices tabular, specs plain"},
    {"kind": "product", "style": "Apothecary", "mood": "warm", "palette": "cream, deep green, brass", "type": "Cormorant + Public Sans", "note": "small-batch goods; labels and jars as layout"},
    # kind: service
    {"kind": "service", "style": "Ledger firm", "mood": "trustworthy", "palette": "paper white, navy ink, gold rule lines", "type": "Source Serif + Inter", "note": "law, finance, clinics; documents as texture"},
    {"kind": "service", "style": "Studio plain", "mood": "direct", "palette": "off-white, black, one process color", "type": "Archivo + Archivo", "note": "agencies; the work samples carry color"},
    {"kind": "service", "style": "Trade card", "mood": "practical", "palette": "white, safety orange, graphite", "type": "Barlow Condensed + Barlow", "note": "trades; phone number is the hero"},
    # kind: place
    {"kind": "place", "style": "Menu board", "mood": "warm", "palette": "chalk on slate, one chalk color accent", "type": "Caveat avoided; use Fraunces + Public Sans", "note": "cafes; the menu is the layout"},
    {"kind": "place", "style": "Inn register", "mood": "calm", "palette": "linen, walnut, ink blue", "type": "Cormorant + Inter", "note": "guesthouses; photographs of rooms lead"},
    {"kind": "place", "style": "Market stall", "mood": "bright", "palette": "paper white, tomato red, leaf green", "type": "Archivo Black + Archivo", "note": "shops; price tags as typography"},
    {"kind": "place", "style": "Gym chalk", "mood": "raw", "palette": "concrete grey, black, one signal color", "type": "Anton + Inter", "note": "gyms; big numbers, no lifestyle gradients"},
    # kind: read (docs, articles)
    {"kind": "read", "style": "Journal column", "mood": "quiet", "palette": "paper, ink, muted link blue", "type": "Source Serif + Inter", "note": "65ch column, sidenotes over sidebars"},
    {"kind": "read", "style": "Field notes", "mood": "personal", "palette": "warm white, pencil grey, red pencil marks", "type": "Fraunces + IBM Plex Mono", "note": "blogs and notes; dates and margins as structure"},
    # kind: experience (portfolios, showcases)
    {"kind": "experience", "style": "Darkroom", "mood": "cinematic", "palette": "near-black, warm white, no accent", "type": "Fraunces + Inter", "note": "photography portfolios; images full-bleed"},
    {"kind": "experience", "style": "Index wall", "mood": "systematic", "palette": "white, black, index red", "type": "Space Grotesk + Space Mono", "note": "design portfolios; the index is the design"},
    {"kind": "experience", "style": "Broadcast lower-third", "mood": "loud", "palette": "studio black, signal yellow bars, white type", "type": "Archivo Black + Archivo", "note": "video portfolios; captions and timecodes as layout"},
    {"kind": "experience", "style": "Poster wall", "mood": "bold", "palette": "newsprint white, poster red, ink black", "type": "Anton + Barlow", "note": "event and band pages; one poster per screen, dates huge"},
    # kind: health
    {"kind": "health", "style": "Clinic chart", "mood": "calm", "palette": "clinical white, slate ink, one measured teal", "type": "Public Sans + IBM Plex Mono", "note": "clinics and labs; results as tables, ranges marked"},
    {"kind": "health", "style": "Pharmacy shelf", "mood": "practical", "palette": "shelf white, deep green, amber label", "type": "Barlow + Barlow Condensed", "note": "pharmacies; dosage and stock before marketing"},
    {"kind": "health", "style": "Physio studio", "mood": "warm", "palette": "warm white, clay, sage", "type": "Fraunces + Public Sans", "note": "therapy practices; people and rooms, no stock smiles"},
    # kind: food
    {"kind": "food", "style": "Diner ticket", "mood": "direct", "palette": "ticket white, ink, ketchup red", "type": "Barlow Condensed + Barlow", "note": "fast food and stalls; prices and queue numbers lead"},
    {"kind": "food", "style": "Bakery case", "mood": "warm", "palette": "flour white, crust brown, jam red", "type": "Cormorant + Public Sans", "note": "bakeries; the case photograph is the hero"},
    {"kind": "food", "style": "Night market", "mood": "bright", "palette": "stall black, lantern amber, chili red", "type": "Anton + Archivo", "note": "street food; steam, neon kept to signage only"},
    # kind: travel
    {"kind": "travel", "style": "Timetable", "mood": "precise", "palette": "paper white, rail blue, signal red", "type": "IBM Plex Sans + Plex Mono", "note": "transport and tours; times tabular, routes as lines"},
    {"kind": "travel", "style": "Field guide", "mood": "curious", "palette": "map cream, contour brown, lake blue", "type": "Source Serif + Public Sans", "note": "guides and itineraries; maps and margins carry it"},
    {"kind": "travel", "style": "Postcard rack", "mood": "bright", "palette": "postcard white, stamp blue, postmark black", "type": "Archivo + Fraunces", "note": "destinations; photographs in a rack, captions stamped"},
    # kind: education
    {"kind": "education", "style": "Exercise book", "mood": "plain", "palette": "ruled white, pencil grey, teacher red", "type": "Public Sans + Source Serif", "note": "courses; worked examples before theory"},
    {"kind": "education", "style": "Lab manual", "mood": "precise", "palette": "manual white, graphite, hazard amber", "type": "IBM Plex Sans + Plex Mono", "note": "technical training; steps numbered, warnings boxed"},
    {"kind": "education", "style": "Studio crit", "mood": "open", "palette": "pinboard white, black, tape yellow", "type": "Space Grotesk + Public Sans", "note": "art and design schools; student work pinned full-bleed"},
    # kind: finance
    {"kind": "finance", "style": "Passbook", "mood": "trustworthy", "palette": "passbook cream, bank navy, stamp green", "type": "Source Serif + IBM Plex Mono", "note": "savings and cooperatives; balances as ledger lines"},
    {"kind": "finance", "style": "Ticker room", "mood": "sharp", "palette": "room black, tape white, up-green down-red", "type": "Archivo + IBM Plex Mono", "note": "markets; numbers tabular and moving, nothing decorative"},
    {"kind": "finance", "style": "Envelope budget", "mood": "practical", "palette": "envelope kraft, ink, category colors muted", "type": "Barlow + Barlow Condensed", "note": "personal budgeting; envelopes as containers, amounts plain"},
]

# Category cliches to refuse at DIRECTION, per kind. The catalog proposes
# candidates; this list names what every generated build in the kind
# already looks like.
AVOID = {
    "software": "violet gradient hero, glass cards on dark, centered headline over three feature cards",
    "gaming": "neon glow on black, angular clip-path panels, RGB everything",
    "tech": "rendered product floating on gradient, spec numbers as hero metrics without units",
    "product": "lifestyle stock photo hero, price hidden behind a configurator, review stars without reviews",
    "service": "handshake stock photo, three pricing columns, trusted-by logo strip",
    "place": "full-bleed stock interior with centered serif headline, opening hours in the footer only",
    "read": "newsletter popup, reading-progress bar as the only identity, drop caps on every post",
    "experience": "cursor-follow blob, marquee of client names, case-study cards all one size",
    "health": "smiling doctor stock photo, soft blue gradient, book-now pill over everything",
    "food": "overhead burger stock shot, handwritten font everywhere, menu as image",
    "travel": "drone coastline hero with search pill, three destination cards, from-price without dates",
    "education": "students laughing stock photo, curriculum as icon grid, certificate badges",
    "finance": "dark dashboard with violet chart glow, card mockup tilted in 3D, APY as hero metric",
}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kind", help="software|gaming|tech|product|service|place|read|experience")
    ap.add_argument("--mood", help="filter by mood substring")
    ap.add_argument("--search", help="free-text search across all fields")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--strict", action="store_true",
                    help="abstain: exit 3 with NO MATCH when nothing fits, instead of an empty list")
    args = ap.parse_args()
    rows = CATALOG
    if args.kind:
        rows = [r for r in rows if r["kind"] == args.kind]
    if args.mood:
        rows = [r for r in rows if args.mood.lower() in r["mood"]]
    if args.search:
        q = args.search.lower()
        rows = [r for r in rows if q in json.dumps(r).lower()]
    if not rows and args.strict:
        # Abstain rather than invent: the catalog has no candidate for this
        # query. Say so; never dress up a near-miss as a match.
        kinds = sorted({r["kind"] for r in CATALOG})
        print("NO MATCH: the catalog holds no candidate for this query.")
        print(f"Kinds it does cover: {', '.join(kinds)}. Widen the query or run the direction round without the catalog.")
        return 3
    if args.json:
        print(json.dumps(rows, indent=2))
    else:
        for r in rows:
            print(f"[{r['kind']}] {r['style']} ({r['mood']})")
            print(f"  palette: {r['palette']}")
            print(f"  type:    {r['type']}")
            print(f"  note:    {r['note']}")
        kinds_shown = sorted({r["kind"] for r in rows})
        for k in kinds_shown:
            if k in AVOID:
                print(f"avoid [{k}]: {AVOID[k]}")
        print(f"{len(rows)} candidates. The catalog proposes; the direction round decides.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
