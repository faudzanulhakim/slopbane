#!/usr/bin/env python3
"""Copy voice drift: new copy should sound like the product, not
like a fresh model session.

Builds a voice profile from baseline copy (average sentence length,
buzzword density, formal-register share, exclamation rate) and
compares candidate copy against it. Drift beyond tolerance is
reported with the metric that moved.

Usage:
  voice_drift.py --baseline <dir> --check <dir>
Exit 0 in-voice, 2 drift. Stdlib only.
"""
import argparse
import os
import re
import sys

BUZZ = re.compile(r"\b(seamless|revolutionary|cutting-edge|game-changer|supercharge|unlock|elevate|empower|effortless|ultimate|powerful|delve|leverage|robust|streamline|transformative|holistic|world-class|state-of-the-art|synergy|reimagine|unleash|harness)\b", re.IGNORECASE)
FORMAL = re.compile(r"\b(utilize|facilitate|furthermore|moreover|additionally|comprehensive|innovative|solutions|platform|ecosystem|paradigm|methodology)\b", re.IGNORECASE)
EXTS = (".md", ".txt", ".html", ".htm", ".jsx", ".tsx", ".vue", ".svelte")


def read_copy(paths):
    texts = []
    for p in paths:
        if os.path.isdir(p):
            for root, dirs, fs in os.walk(p):
                dirs[:] = [d for d in dirs if d not in ("node_modules", ".git", "dist", "build")]
                for fn in fs:
                    if fn.lower().endswith(EXTS):
                        try:
                            texts.append(open(os.path.join(root, fn), encoding="utf-8", errors="replace").read())
                        except OSError:
                            pass
        elif os.path.isfile(p):
            texts.append(open(p, encoding="utf-8", errors="replace").read())
    joined = "\n".join(texts)
    joined = re.sub(r"<[^>]+>", " ", joined)
    joined = re.sub(r"\{[^}]*\}", " ", joined)
    return joined


def profile(text):
    sentences = [s for s in re.split(r"[.!?]+", text) if len(s.split()) >= 3]
    words = text.split()
    if not words or not sentences:
        return None
    return {
        "avg_sentence": sum(len(s.split()) for s in sentences) / len(sentences),
        "buzz_per_100": len(BUZZ.findall(text)) / len(words) * 100,
        "formal_per_100": len(FORMAL.findall(text)) / len(words) * 100,
        "exclaim_per_100": text.count("!") / len(words) * 100,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--baseline", required=True)
    ap.add_argument("--check", required=True)
    args = ap.parse_args()
    base = profile(read_copy([args.baseline]))
    cand = profile(read_copy([args.check]))
    if not base or not cand:
        print("voice drift: not enough copy to profile")
        return 1
    drift = []
    if abs(cand["avg_sentence"] - base["avg_sentence"]) > max(4, base["avg_sentence"] * 0.4):
        drift.append(f"sentence length {base['avg_sentence']:.1f} -> {cand['avg_sentence']:.1f} words")
    if cand["buzz_per_100"] > base["buzz_per_100"] + 0.5:
        drift.append(f"buzzword density {base['buzz_per_100']:.2f} -> {cand['buzz_per_100']:.2f} per 100 words")
    if cand["formal_per_100"] > base["formal_per_100"] + 0.8:
        drift.append(f"formal register {base['formal_per_100']:.2f} -> {cand['formal_per_100']:.2f} per 100 words")
    if cand["exclaim_per_100"] > base["exclaim_per_100"] + 0.5:
        drift.append(f"exclamation rate {base['exclaim_per_100']:.2f} -> {cand['exclaim_per_100']:.2f} per 100 words")
    if not drift:
        print("voice drift: candidate copy is in-voice")
        return 0
    for d in drift:
        print(f"[voice-drift] {d}")
    print(f"voice drift: {len(drift)} metric(s) moved; rewrite in the baseline voice")
    return 2


if __name__ == "__main__":
    sys.exit(main())
