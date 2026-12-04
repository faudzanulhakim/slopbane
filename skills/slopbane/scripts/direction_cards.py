#!/usr/bin/env python3
"""Direction cards: three mini mockups, user picks before the full build.

Field lesson (2026-11-28): six full builds were rejected in a row
because direction was guessed each time. This generator renders the
same mini surface (header, hero strip, card, button, input) in three
different material families from references/material-system.md, side
by side, so the user chooses a direction in one glance instead of
after six rebuilds.

Usage:
  direction_cards.py --project "Nama Toko" --out cards.html [--accent "#2b5cff"]
  direction_cards.py --project "LacakAset" --out cards.html \
      --headline "14 aset, 4 butuh perhatian" --cta "Checkout aset" \
      --rows "ThinkPad X1 Carbon|terlambat 1 hari;MacBook Pro 14|2 jam lagi"
Families rendered: modern, vivid, app, soft, hard, dark-instrument, hairline
(drop with --skip <family>). Families the taste profile records as
rejected are skipped by default (use --include-rejected to show them);
the family key is the canonical material-system name, so it matches
the taste profile and the detector rule of the same name.

Field lesson (2026-11-30): generic swatch cards read as recycled
families and were rejected as slop themselves. Pass --rows with the
product's real core-surface content so each card shows the actual
product surface in that material, not a placeholder mockup. Stdlib only.
"""
import argparse
import html
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import taste_profile  # noqa: E402  (same scripts dir; reads the taste profile)


def _norm(name):
    return " ".join(str(name).lower().replace("-", " ").split())


def rejected_families():
    """Families the taste profile records as rejected, normalized so
    'dark-instrument' and 'dark instrument' are the same family."""
    try:
        data = taste_profile.load()
    except Exception:
        return set()
    return {_norm(v.get("family", "")) for v in data.get("verdicts", [])
            if v.get("verdict") == "rejected" and v.get("family")}

FAMILIES = {
    "modern": {
        "name": "Modern popular",
        "answers": "depth: layered soft shadow + gradient hero · edge: 1px tinted · geometry: round 20px, pill CTAs · surface: glass header, rich imagery · type: rounded grotesk, oversized numerals",
        "css": """
          .c{background:#f6f7fb;color:#131722;font-family:Helvetica,Arial,sans-serif}
          .c .hd{display:flex;justify-content:space-between;align-items:center;padding:12px 18px;background:rgba(255,255,255,.7);backdrop-filter:blur(8px);border-bottom:1px solid rgba(19,23,34,.06)}
          .c .wm{font-weight:800;font-size:17px}
          .c .hero{background:linear-gradient(120deg,ACCENT,#7c3aed);color:#fff;border-radius:20px;margin:16px 18px 0;padding:20px;box-shadow:0 14px 30px rgba(124,58,237,.28)}
          .c .hero h3{font-size:22px;line-height:1.15;margin-bottom:6px}
          .c .hero p{font-size:13px;color:rgba(255,255,255,.85);margin-bottom:14px}
          .c .btn{background:#fff;color:#131722;border:0;border-radius:99px;padding:11px 22px;font-weight:800;font-size:13px}
          .c .row{display:flex;gap:12px;margin:14px 18px 18px}
          .c .card{flex:1;background:#fff;border:1px solid rgba(19,23,34,.06);border-radius:18px;padding:14px;box-shadow:0 6px 18px rgba(19,23,34,.06)}
          .c .card b{display:block;font-size:14px;margin-bottom:3px}
          .c .card span{font-size:12px;color:#5b6577}
          .c input{width:100%;border:1px solid rgba(19,23,34,.1);background:#fff;border-radius:99px;padding:10px 14px;font-size:13px;margin-top:10px}
        """,
    },
    "vivid": {
        "name": "Vivid pop (color-block)",
        "answers": "depth: flat color fields, no shadow · edge: none, color meets color · geometry: big blocks, square-ish · surface: saturated sections · type: chunky grotesque, prices oversized",
        "css": """
          .c{background:#fff;color:#111;font-family:Helvetica,Arial,sans-serif}
          .c .hd{display:flex;justify-content:space-between;align-items:center;padding:14px 18px;background:ACCENT;color:#fff}
          .c .wm{font-weight:900;font-size:18px;letter-spacing:-.02em}
          .c .hero{background:#ffd400;margin:0;padding:22px 18px}
          .c .hero h3{font-size:26px;line-height:1.05;font-weight:900;margin-bottom:6px}
          .c .hero p{font-size:13px;color:#111;margin-bottom:14px}
          .c .btn{background:#111;color:#fff;border:0;border-radius:8px;padding:12px 22px;font-weight:900;font-size:13px}
          .c .row{display:flex;gap:0;margin:0}
          .c .card{flex:1;padding:16px 18px}
          .c .card:first-child{background:#7dd3fc}
          .c .card:last-child{background:#fda4af}
          .c .card b{display:block;font-size:15px;font-weight:900;margin-bottom:3px}
          .c .card span{font-size:12px;color:#111}
          .c input{width:100%;border:2px solid #111;background:#fff;border-radius:8px;padding:10px 12px;font-size:13px;margin-top:10px}
        """,
    },
    "app": {
        "name": "App-native (mobile grammar)",
        "answers": "depth: soft shadow under pockets · edge: borderless fills · geometry: radius 20px, pills · surface: warm ground, saturated pockets · type: rounded grotesque, greeting + oversized numerals",
        "css": """
          .c{background:#fff9f0;color:#1d1a12;font-family:Helvetica,Arial,sans-serif}
          .c .hd{display:flex;justify-content:space-between;align-items:center;padding:14px 18px;background:linear-gradient(180deg,#fde68a,#fff9f0)}
          .c .wm{font-weight:900;font-size:17px}
          .c .hero{background:#23211d;color:#f7f3e8;border-radius:22px;margin:6px 18px 0;padding:20px}
          .c .hero h3{font-size:24px;line-height:1.15;margin-bottom:6px}
          .c .hero p{font-size:13px;color:#cbbf9f;margin-bottom:14px}
          .c .btn{background:#f59e0b;color:#1d1a12;border:0;border-radius:99px;padding:11px 22px;font-weight:900;font-size:13px}
          .c .row{display:flex;gap:12px;margin:14px 18px 18px}
          .c .card{flex:1;border-radius:18px;padding:14px}
          .c .card:first-child{background:#ddd6fe}
          .c .card:last-child{background:#7dd3fc}
          .c .card b{display:block;font-size:14px;margin-bottom:3px}
          .c .card span{font-size:12px;color:#1d1a12}
          .c input{width:100%;border:0;background:#fff;border-radius:99px;padding:10px 14px;font-size:13px;margin-top:10px}
        """,
    },
    "soft": {
        "name": "Soft elevation",
        "answers": "depth: soft layered shadow · edge: borderless · geometry: round 20px · surface: matte steps · type: grotesque calm",
        "css": """
          .c{background:#f4f6fa;color:#101826;font-family:Helvetica,Arial,sans-serif}
          .c .hd{display:flex;justify-content:space-between;align-items:center;padding:14px 18px}
          .c .wm{font-weight:800;font-size:17px}
          .c .hero{background:#fff;border-radius:20px;margin:0 18px;padding:20px;box-shadow:0 10px 32px rgba(16,24,38,.08)}
          .c .hero h3{font-size:21px;line-height:1.2;margin-bottom:6px}
          .c .hero p{font-size:13px;color:#5b6577;margin-bottom:14px}
          .c .btn{background:ACCENT;color:#fff;border:0;border-radius:99px;padding:11px 22px;font-weight:800;font-size:13px;box-shadow:0 8px 20px rgba(16,24,38,.18)}
          .c .row{display:flex;gap:12px;margin:14px 18px 18px}
          .c .card{flex:1;background:#fff;border-radius:18px;padding:14px;box-shadow:0 8px 24px rgba(16,24,38,.07)}
          .c .card b{display:block;font-size:14px;margin-bottom:3px}
          .c .card span{font-size:12px;color:#5b6577}
          .c input{width:100%;border:0;background:#eef2f8;border-radius:12px;padding:10px 12px;font-size:13px;margin-top:10px}
        """,
    },
    "hard": {
        "name": "Hard offset (neo-brutalist)",
        "answers": "depth: 5px hard shadow · edge: 3px black · geometry: square · surface: flat fills · type: grotesk uppercase",
        "css": """
          .c{background:#fff;color:#111;font-family:Helvetica,Arial,sans-serif}
          .c .hd{display:flex;justify-content:space-between;align-items:center;padding:14px 18px;border-bottom:3px solid #111}
          .c .wm{font-weight:800;font-size:17px;text-transform:uppercase}
          .c .hero{background:ACCENT;color:#fff;border:3px solid #111;box-shadow:6px 6px 0 #111;margin:16px 18px 0;padding:20px}
          .c .hero h3{font-size:22px;line-height:1.1;text-transform:uppercase;margin-bottom:6px}
          .c .hero p{font-size:13px;margin-bottom:14px}
          .c .btn{background:#ffc700;color:#111;border:3px solid #111;padding:11px 22px;font-weight:800;font-size:13px;box-shadow:4px 4px 0 #111}
          .c .row{display:flex;gap:12px;margin:16px 18px 18px}
          .c .card{flex:1;background:#fff;border:3px solid #111;box-shadow:4px 4px 0 #111;padding:14px}
          .c .card b{display:block;font-size:14px;margin-bottom:3px}
          .c .card span{font-size:12px;color:#4d4d4d}
          .c input{width:100%;border:3px solid #111;padding:10px 12px;font-size:13px;margin-top:10px}
        """,
    },
    "dark-instrument": {
        "name": "Dark instrument",
        "answers": "depth: surface steps, no shadow · edge: 1px hairline · geometry: 6px · surface: flat dark · type: sans + mono numerals",
        "css": """
          .c{background:#101418;color:#d7dee6;font-family:Helvetica,Arial,sans-serif}
          .c .hd{display:flex;justify-content:space-between;align-items:center;padding:14px 18px;border-bottom:1px solid #232b33}
          .c .wm{font-weight:800;font-size:16px;letter-spacing:.04em}
          .c .hero{background:#161c22;border:1px solid #232b33;border-radius:6px;margin:16px 18px 0;padding:20px}
          .c .hero h3{font-size:20px;line-height:1.2;margin-bottom:6px}
          .c .hero p{font-size:13px;color:#7d8a99;margin-bottom:14px}
          .c .btn{background:ACCENT;color:#fff;border:0;border-radius:6px;padding:11px 22px;font-weight:800;font-size:13px}
          .c .row{display:flex;gap:12px;margin:14px 18px 18px}
          .c .card{flex:1;background:#161c22;border:1px solid #232b33;border-radius:6px;padding:14px}
          .c .card b{display:block;font-size:14px;margin-bottom:3px;font-variant-numeric:tabular-nums}
          .c .card span{font-size:12px;color:#7d8a99}
          .c input{width:100%;background:#1b222a;border:1px solid #232b33;border-radius:6px;color:#d7dee6;padding:10px 12px;font-size:13px;margin-top:10px}
        """,
    },
    "hairline": {
        "name": "Hairline minimal",
        "answers": "depth: none · edge: 1px hairline · geometry: 4px · surface: white · type: editorial grotesk, dense",
        "css": """
          .c{background:#fff;color:#111;font-family:Helvetica,Arial,sans-serif}
          .c .hd{display:flex;justify-content:space-between;align-items:center;padding:14px 18px;border-bottom:1px solid #e3e3e3}
          .c .wm{font-weight:700;font-size:16px;letter-spacing:-.02em}
          .c .hero{border-bottom:1px solid #e3e3e3;margin:0 18px;padding:20px 0}
          .c .hero h3{font-size:24px;line-height:1.15;letter-spacing:-.02em;margin-bottom:6px}
          .c .hero p{font-size:13px;color:#666;margin-bottom:14px}
          .c .btn{background:#111;color:#fff;border:0;border-radius:4px;padding:11px 22px;font-weight:700;font-size:13px}
          .c .row{display:flex;gap:12px;margin:16px 18px 18px}
          .c .card{flex:1;border:1px solid #e3e3e3;border-radius:4px;padding:14px}
          .c .card b{display:block;font-size:14px;margin-bottom:3px}
          .c .card span{font-size:12px;color:#666}
          .c input{width:100%;border:1px solid #e3e3e3;border-radius:4px;padding:10px 12px;font-size:13px;margin-top:10px}
        """,
    },
}


def card_html(key, fam, project, accent, headline="", sub="", cta="", rows=None):
    css = fam["css"].replace("ACCENT", accent).replace(".c ", f".c-{key} ").replace(".c{", f".c-{key}{{")
    p = html.escape(project)
    h = html.escape(headline) if headline else f"Main headline for {p}"
    s = html.escape(sub) if sub else "One supporting sentence that states the product value plainly."
    b = html.escape(cta) if cta else "Get started"
    if rows:
        cards = "".join(
            f'<div class="card"><b>{html.escape(t)}</b><span>{html.escape(d)}</span></div>'
            for t, d in rows[:3])
    else:
        cards = ('<div class="card"><b>First card</b><span>Short detail</span><input placeholder="Search..."></div>'
                 '<div class="card"><b>Second card</b><span>Short detail</span><input placeholder="Email"></div>')
    return f"""
<section class="direction-card">
  <h2>{fam["name"]}</h2>
  <p class="answers">{fam["answers"]}</p>
  <div class="c-{key}">
    <div class="hd"><span class="wm">{p}</span><span style="font-size:12px;opacity:.7">Menu · Sign in</span></div>
    <div class="hero"><h3>{h}</h3><p>{s}</p><button class="btn">{b}</button></div>
    <div class="row">{cards}</div>
  </div>
</section>
<style>{css}</style>"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--accent", default="#2b5cff")
    ap.add_argument("--skip", default="")
    ap.add_argument("--include-rejected", action="store_true",
                    help="also render families the taste profile records as rejected")
    ap.add_argument("--headline", default="", help="hero headline from the product's real copy")
    ap.add_argument("--sub", default="", help="hero supporting sentence from the product's real copy")
    ap.add_argument("--cta", default="", help="primary action label from the product")
    ap.add_argument("--rows", default="",
                    help="product core-surface rows as 'Title|detail;Title|detail' (max 3 rendered)")
    args = ap.parse_args()
    # "dark" is the pre-rename key; it still works as a --skip alias.
    skip = {("dark-instrument" if s.strip() == "dark" else s.strip())
            for s in args.skip.split(",") if s.strip()}
    rows = []
    for part in args.rows.split(";"):
        if "|" in part:
            t, d = part.split("|", 1)
            rows.append((t.strip(), d.strip()))
    rejected = set() if args.include_rejected else rejected_families()
    skipped_taste = []
    cards = []
    for k, f in FAMILIES.items():
        if k in skip:
            continue
        if _norm(k) in rejected or _norm(f["name"]) in rejected:
            skipped_taste.append(f["name"])
            continue
        cards.append(card_html(k, f, args.project, args.accent, args.headline, args.sub,
                               args.cta, rows or None))
    for name in skipped_taste:
        print(f"skipped rejected family: {name} (taste profile; use --include-rejected to show it)")
    page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Direction cards: {html.escape(args.project)}</title>
<style>
  *{{box-sizing:border-box}}
  body{{font-family:Helvetica,Arial,sans-serif;background:#ececec;color:#111;margin:0;padding:24px}}
  h1{{font-size:20px;margin:0 0 4px}} .sub{{color:#555;font-size:13px;margin-bottom:20px}}
  .grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(340px,1fr));gap:20px}}
  .direction-card h2{{font-size:15px;margin:0 0 2px}} .answers{{font-size:12px;color:#555;margin:0 0 10px}}
  .direction-card>div{{border:1px solid #ccc;background:#fff}}
</style></head><body>
<h1>Pick a visual direction: {html.escape(args.project)}</h1>
<p class="sub">Same content, different material. Pick one family; the full build follows that choice.</p>
<div class="grid">{''.join(cards)}</div>
</body></html>"""
    open(args.out, "w", encoding="utf-8").write(page)
    print(f"wrote {args.out} with {len(cards)} direction cards")
    return 0


if __name__ == "__main__":
    sys.exit(main())
