#!/usr/bin/env python3
"""Persistent taste profile: learn the user's verdicts across projects.

Field lesson (2026-11-28): six builds rejected in a row because every
direction round started from zero. The user's eye is the highest-value
data in the system - record it. Every accepted/rejected direction,
material family, and note lands in ~/.slopbane/taste-profile.json and
renders to taste-profile.md. Load it at DIRECTION time: never propose
a rejected family again without flagging the conflict, and start from
what the user already accepted.

Usage:
  taste_profile.py record --verdict rejected --family "soft elevation" \
      --project Jalur --note "reads as generic AI centroid"
  taste_profile.py record --verdict accepted --family "hard offset" --project Jalur
  taste_profile.py show          # summary for a direction round
  taste_profile.py families      # per-family tally only
  taste_profile.py export [path] # write profile JSON (default stdout)
  taste_profile.py import <path> [--replace]
      # merge an exported profile into this machine's (dedupe verdicts
      # by date+verdict+family+project, union preferences); --replace
      # overwrites instead of merging. Use to carry taste across
      # machines/agents: export on one, import on the other.
Stdlib only. Profile dir override: SLOPBANE_HOME env (default ~/.slopbane).
"""
import argparse
import json
import os
import sys
from datetime import date

HOME = (os.environ.get("SLOPBANE_HOME") or os.environ.get("SLOPANE_HOME")
        or os.path.expanduser("~/.slopbane"))
JSON_PATH = os.path.join(HOME, "taste-profile.json")
MD_PATH = os.path.join(HOME, "taste-profile.md")


def load():
    if os.path.isfile(JSON_PATH):
        try:
            return json.load(open(JSON_PATH, encoding="utf-8"))
        except Exception:
            pass
    return {"verdicts": [], "preferences": []}


def save(data):
    os.makedirs(HOME, exist_ok=True)
    json.dump(data, open(JSON_PATH, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    lines = ["# Taste profile (learned from user verdicts)", ""]
    fams = {}
    for v in data["verdicts"]:
        fams.setdefault(v["family"], {"accepted": 0, "rejected": 0, "notes": []})
        fams[v["family"]][v["verdict"]] += 1
        if v.get("note"):
            fams[v["family"]]["notes"].append(v["note"])
    lines.append("## Material families")
    for fam, t in sorted(fams.items()):
        lines.append(f"- {fam}: accepted {t['accepted']}x, rejected {t['rejected']}x" +
                     (f" - {'; '.join(t['notes'][:3])}" if t["notes"] else ""))
    if data["preferences"]:
        lines.append("")
        lines.append("## Stated preferences")
        for p in data["preferences"]:
            lines.append(f"- {p}")
    lines.append("")
    lines.append("## Verdict log")
    for v in data["verdicts"]:
        lines.append(f"- {v['date']} {v['verdict'].upper()} {v['family']} ({v['project']})" +
                     (f": {v['note']}" if v.get("note") else ""))
    open(MD_PATH, "w", encoding="utf-8").write("\n".join(lines) + "\n")


def cmd_record(args):
    data = load()
    data["verdicts"].append({
        "date": date.today().isoformat(), "verdict": args.verdict,
        "family": args.family, "project": args.project, "note": args.note or "",
    })
    save(data)
    print(f"recorded: {args.verdict} {args.family} ({args.project}) -> {JSON_PATH}")
    return 0


def cmd_prefer(args):
    data = load()
    data["preferences"].append(args.text)
    save(data)
    print(f"preference recorded -> {JSON_PATH}")
    return 0


def cmd_show(args):
    data = load()
    if not data["verdicts"] and not data["preferences"]:
        print("taste profile empty: record verdicts with `taste_profile.py record`")
        return 0
    fams = {}
    for v in data["verdicts"]:
        fams.setdefault(v["family"], {"accepted": 0, "rejected": 0})
        fams[v["family"]][v["verdict"]] += 1
    print("TASTE PROFILE - load before direction:")
    for fam, t in sorted(fams.items()):
        flag = "REJECTED-BEFORE" if t["rejected"] > t["accepted"] else ("ACCEPTED" if t["accepted"] else "mixed")
        print(f"  [{flag}] {fam}: accepted {t['accepted']}x rejected {t['rejected']}x")
    for p in data["preferences"]:
        print(f"  preference: {p}")
    print("Rule: never propose a REJECTED-BEFORE family without naming the conflict.")
    return 0


def cmd_export(args):
    data = load()
    payload = {"format": "slopbane-taste-profile/1",
               "verdicts": data["verdicts"], "preferences": data["preferences"]}
    text = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
    if args.path:
        open(args.path, "w", encoding="utf-8").write(text)
        print(f"exported {len(data['verdicts'])} verdicts, "
              f"{len(data['preferences'])} preferences -> {args.path}")
    else:
        sys.stdout.write(text)
    return 0


def cmd_import(args):
    try:
        incoming = json.load(open(args.path, encoding="utf-8"))
    except Exception as e:
        print(f"import failed: cannot read {args.path}: {e}", file=sys.stderr)
        return 1
    if not isinstance(incoming, dict) or "verdicts" not in incoming:
        print("import failed: not a slopbane taste profile export", file=sys.stderr)
        return 1
    if args.replace:
        data = {"verdicts": list(incoming.get("verdicts", [])),
                "preferences": list(incoming.get("preferences", []))}
        save(data)
        print(f"replaced profile: {len(data['verdicts'])} verdicts, "
              f"{len(data['preferences'])} preferences -> {JSON_PATH}")
        return 0
    data = load()
    seen = {(v.get("date"), v.get("verdict"), v.get("family"), v.get("project"))
            for v in data["verdicts"]}
    added = 0
    for v in incoming.get("verdicts", []):
        key = (v.get("date"), v.get("verdict"), v.get("family"), v.get("project"))
        if key not in seen:
            data["verdicts"].append(v)
            seen.add(key)
            added += 1
    prefs_added = 0
    for p in incoming.get("preferences", []):
        if p not in data["preferences"]:
            data["preferences"].append(p)
            prefs_added += 1
    save(data)
    print(f"merged: +{added} verdicts, +{prefs_added} preferences "
          f"(total {len(data['verdicts'])} verdicts) -> {JSON_PATH}")
    return 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("record")
    r.add_argument("--verdict", choices=["accepted", "rejected"], required=True)
    r.add_argument("--family", required=True)
    r.add_argument("--project", required=True)
    r.add_argument("--note", default="")
    r.set_defaults(fn=cmd_record)
    p = sub.add_parser("prefer")
    p.add_argument("text")
    p.set_defaults(fn=cmd_prefer)
    s = sub.add_parser("show")
    s.set_defaults(fn=cmd_show)
    e = sub.add_parser("export")
    e.add_argument("path", nargs="?", default="")
    e.set_defaults(fn=cmd_export)
    i = sub.add_parser("import")
    i.add_argument("path")
    i.add_argument("--replace", action="store_true")
    i.set_defaults(fn=cmd_import)
    args = ap.parse_args()
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
