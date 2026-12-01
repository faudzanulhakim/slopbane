#!/usr/bin/env python3
"""Visual fingerprint: distance from slop measured on the RENDER.

Source fingerprints can be fooled by renaming classes and swapping
hex values. This renders the build and every slop exemplar at the
same viewport, hashes each screenshot (dHash), and reports the
nearest exemplar by Hamming distance. Within 10 bits of a template
render = template-close, whatever the code says.

Usage: visual_fingerprint.py <file.html> [--threshold 10]
Exit 0 far enough, 2 template-close, 1 infra error (no browser).
Stdlib only; screenshots via headless chrome (CHROME_BIN or caches).
"""
import argparse
import glob
import os
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from phash import dhash

HERE = os.path.dirname(os.path.abspath(__file__))
EXAMPLES = os.path.join(HERE, "..", "examples")


def find_chrome():
    env = os.environ.get("CHROME_BIN")
    if env and os.path.isfile(env):
        return env
    for cand in ("chromium", "chromium-browser", "google-chrome", "chrome-headless-shell"):
        p = shutil.which(cand)
        if p:
            return p
    for pat in (os.path.expanduser("~/workspace/tools/browsers/**/chrome-headless-shell"),
                os.path.expanduser("~/.cache/ms-playwright/**/chrome"),
                os.path.expanduser("~/.cache/puppeteer/**/chrome")):
        for hit in glob.glob(pat, recursive=True):
            if os.path.isfile(hit) and os.access(hit, os.X_OK):
                return hit
    return ""


def shoot(chrome, html, out):
    subprocess.run([chrome, "--headless", "--no-sandbox", "--disable-gpu",
                    "--force-prefers-reduced-motion", "--virtual-time-budget=8000",
                    "--window-size=1440,900", f"--screenshot={out}",
                    "file://" + os.path.abspath(html)],
                   capture_output=True, timeout=120)
    return os.path.isfile(out) and os.path.getsize(out) > 0


def exemplar_files():
    out = []
    for name in ("slop-sample.html", "vibe-sample.html"):
        p = os.path.join(EXAMPLES, name)
        if os.path.isfile(p):
            out.append(p)
    corpus = os.path.join(EXAMPLES, "exemplars")
    if os.path.isdir(corpus):
        out += [os.path.join(corpus, f) for f in sorted(os.listdir(corpus)) if f.endswith(".html")]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("html")
    ap.add_argument("--threshold", type=int, default=10)
    args = ap.parse_args()
    chrome = find_chrome()
    if not chrome:
        print("visual fingerprint: no chromium found (set CHROME_BIN)", file=sys.stderr)
        return 1
    tmp = tempfile.mkdtemp(prefix="visfp-")
    build_shot = os.path.join(tmp, "build.png")
    if not shoot(chrome, args.html, build_shot):
        print("visual fingerprint: build screenshot failed", file=sys.stderr)
        return 1
    bh = dhash(build_shot)
    nearest = (None, 65)
    for ex in exemplar_files():
        shot = os.path.join(tmp, os.path.basename(ex) + ".png")
        if not shoot(chrome, ex, shot):
            continue
        d = bin(bh ^ dhash(shot)).count("1")
        if d < nearest[1]:
            nearest = (os.path.basename(ex), d)
    name, dist = nearest
    if dist <= args.threshold:
        print(f"VISUAL FINGERPRINT FAIL: render is {dist} bits from template exemplar {name} (threshold {args.threshold})")
        return 2
    print(f"visual fingerprint: nearest template exemplar {name} at {dist} bits (threshold {args.threshold})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
