#!/usr/bin/env python3
"""fingerprint_scan.py - one ranked AI-fingerprint report.

Runs the line detector, deep_scan and the AI-text worklist over a
project and merges them into a single report ranked by visibility:
production leftovers first, then surface tells, copy, code voice,
and the deep (system-level) fingerprints. See
references/fingerprint.md for the catalog and the de-fingerprint
pass order.

Usage: fingerprint_scan.py <path...> [--json] [--fail-over N]
Exit codes: 0 clean, 2 blocking findings, 1 usage error.
"""

import argparse
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

# Visibility tiers: what a reviewer notices first.
TIER1_PRODUCTION = {"scaffold-title", "scaffold-favicon", "missing-og-image",
                    "secret-in-client", "lorem", "placeholder-identity"}
TIER2_SURFACE = {"ai-gradient", "gradient-text", "glass-overuse", "glow-shadow",
                 "overused-font", "stock-font-pair", "familiar-palette",
                 "identical-cards", "nested-cards", "pill-everything",
                 "centered-hero", "eyebrow-chip", "tailwind-defaults",
                 "shadcn-defaults", "gradient-blob", "serif-accent-word",
                 "gradient-avatar", "placeholder-avatar", "stock-icon-lib",
                 "lucide-stock", "sparkle-icon", "emoji-icon", "side-tab",
                 "gradient-border", "tilted-mockup", "fade-up-everywhere",
                 "bounce-easing", "pulsing-dot", "marquee"}
TIER3_COPY = {"buzzword", "ai-opener", "triad-copy", "generic-cta",
              "hero-metric", "trusted-by", "fake-proof", "count-up-stats",
              "em-dash", "aphoristic-cadence"}
TIER4_CODE = {"ai-comment", "commented-code", "emoji-comment", "banner-comment",
              "step-narration", "empty-label-comment", "comment-density",
              "numbered-name", "empty-test", "generic-name", "mock-in-prod",
              "vague-todo", "console-log", "empty-catch", "any-type",
              "duplicate-block", "patch-script", "long-file", "index-key",
              "useeffect-fetch", "div-soup", "inline-style"}


def tier_of(rule):
    if rule in TIER1_PRODUCTION:
        return (1, "production leftovers")
    if rule in TIER2_SURFACE:
        return (2, "surface tells")
    if rule in TIER3_COPY:
        return (3, "copy tells")
    if rule in TIER4_CODE:
        return (4, "code voice")
    return (5, "other")


def run_json(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    try:
        return json.loads(r.stdout), r.returncode
    except (ValueError, TypeError):
        return None, r.returncode


def main():
    ap = argparse.ArgumentParser(description="AI fingerprint report: detector + deep scan + AI-text worklist, ranked by visibility")
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--fail-over", type=int, default=40,
                    help="exit 2 when the deep vibe score exceeds this (default 40)")
    args = ap.parse_args()

    py = sys.executable
    det, _ = run_json([py, os.path.join(HERE, "slopbane.py"), "--json"] + args.paths)
    deep, _ = run_json([py, os.path.join(HERE, "deep_scan.py"), "--json"] + args.paths)
    ait, _ = run_json([py, os.path.join(HERE, "ai_text_scan.py"), "--json"] + args.paths)
    if det is None or deep is None:
        print("error: a scanner failed to produce JSON", file=sys.stderr)
        return 1

    ranked = []
    blocking = 0
    for res in det.get("results", []):
        for f in res.get("findings", []):
            tier, label = tier_of(f["rule"])
            if f["severity"] in ("hard", "purpose"):
                blocking += 1
            ranked.append({"tier": tier, "tier_label": label, "rule": f["rule"],
                           "severity": f["severity"], "file": res["path"],
                           "line": f["line"], "message": f["message"]})
    ranked.sort(key=lambda x: (x["tier"], x["file"], x["line"]))

    report = {
        "detector_score": det.get("score"),
        "vibe_score": deep.get("vibe_score"),
        "subscores": deep.get("subscores"),
        "blocking_findings": blocking,
        "ranked_findings": ranked,
        "deep_findings": deep.get("findings", {}),
        "ai_text_candidates": (ait or {}).get("candidates", 0),
    }

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"fingerprint report: detector {report['detector_score']}/100, "
              f"deep vibe {report['vibe_score']}/100 {report['subscores']}, "
              f"{blocking} blocking, {report['ai_text_candidates']} AI-text candidates")
        current = None
        for f in ranked:
            if f["tier"] != current:
                current = f["tier"]
                print(f"\nTier {current}: {f['tier_label']}")
            print(f"  [{f['severity']}] {f['rule']}  {f['file']}:{f['line']}  {f['message']}")
        for name in ("tokens", "structure", "copy", "code"):
            for line in deep.get("findings", {}).get(name, []):
                if "skeleton fingerprint" in line:
                    continue
                print(f"  [deep:{name}] {line}")
        print("\nFix in tier order (references/fingerprint.md), then run the taste audit.")
    return 2 if blocking or (report["vibe_score"] or 0) > args.fail_over else 0


if __name__ == "__main__":
    sys.exit(main())
