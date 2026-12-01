#!/usr/bin/env python3
"""Divergence: how far is this build from known slop, per axis?

Convergence.py measures distance to previous builds. This measures
distance to the slop corpus: the skill's own known-bad exemplars
(examples/slop-sample.html, vibe-sample.html) fingerprinted the same
way (palette, type, skeleton, material). A build can be far from
yesterday's project and still sit next to the template everyone
recognizes; this is the number that says so.

Report: per-axis similarity to the nearest slop exemplar, the
composite distance-from-slop (1 - similarity), and the nearest
registered project for context. Exit 2 when similarity to any slop
exemplar exceeds 0.5 - the build is closer to the template than to
anything of its own.

Usage: divergence.py <project> [--json]
Exit 0 far enough, 2 too close to slop, 1 infra error. Stdlib only.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from convergence import fingerprint, similarity, load as load_registry

HERE = os.path.dirname(os.path.abspath(__file__))
EXAMPLES = os.path.join(HERE, "..", "examples")
SLOP_EXEMPLARS = ["slop-sample.html", "vibe-sample.html"]


def exemplar_paths():
    paths = [os.path.join(EXAMPLES, n) for n in SLOP_EXEMPLARS]
    corpus_dir = os.path.join(EXAMPLES, "exemplars")
    if os.path.isdir(corpus_dir):
        paths += [os.path.join(corpus_dir, f) for f in sorted(os.listdir(corpus_dir))
                  if f.endswith(".html")]
    return [p for p in paths if os.path.isfile(p)]


def axes(a, b):
    def jac(x, y):
        x, y = set(x), set(y)
        if not x and not y:
            return 1.0
        return round(len(x & y) / max(1, len(x | y)), 3)
    ma, mb = a.get("material") or {}, b.get("material") or {}
    keys = ["shadow", "radius", "mono_labels", "dashed_separators", "border_density"]
    m = round(sum(1 for k in keys if ma.get(k) == mb.get(k) and k in ma) / len(keys), 3) if ma and mb else 0.0
    return {
        "colors": jac(a["colors"], b["colors"]),
        "fonts": jac(a["fonts"], b["fonts"]),
        "skeleton": 1.0 if a["skeleton"] == b["skeleton"] and a["skeleton"] else 0.0,
        "material": m,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    try:
        fp = fingerprint(args.project)
    except (OSError, ValueError) as e:
        print(f"divergence infra error: {e}", file=sys.stderr)
        return 1
    corpus = []
    for path in exemplar_paths():
        corpus.append((os.path.basename(path), fingerprint(path)))
    if not corpus:
        print("divergence infra error: no slop exemplars found in examples/", file=sys.stderr)
        return 1
    nearest_slop = max(corpus, key=lambda c: similarity(fp, c[1]))
    slop_sim = similarity(fp, nearest_slop[1])
    registry = [r for r in load_registry() if r.get("project") != fp["project"]]
    nearest_prev = None
    if registry:
        best = max(registry, key=lambda r: similarity(fp, r))
        nearest_prev = {"project": best["project"], "similarity": similarity(fp, best)}
    report = {
        "project": fp["project"],
        "nearest_slop_exemplar": nearest_slop[0],
        "slop_similarity": slop_sim,
        "distance_from_slop": round(1 - slop_sim, 3),
        "axes_vs_slop": axes(fp, nearest_slop[1]),
        "nearest_registered": nearest_prev,
        "pass": slop_sim <= 0.5,
    }
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        verdict = "DIVERGENCE PASS" if report["pass"] else "DIVERGENCE FAIL"
        print(f"{verdict}: distance from slop {report['distance_from_slop']:.2f} "
              f"(nearest exemplar {nearest_slop[0]}, similarity {slop_sim:.2f})")
        ax = report["axes_vs_slop"]
        print(f"  axes vs slop: colors {ax['colors']:.2f}, fonts {ax['fonts']:.2f}, "
              f"skeleton {ax['skeleton']:.2f}, material {ax['material']:.2f}")
        if nearest_prev:
            print(f"  nearest registered project: {nearest_prev['project']} "
                  f"(similarity {nearest_prev['similarity']:.2f})")
        if not report["pass"]:
            worst = max(ax, key=ax.get)
            print(f"  closest axis is {worst}; change that first - a new palette on the same skeleton is still the template")
    return 0 if report["pass"] else 2


if __name__ == "__main__":
    sys.exit(main())
