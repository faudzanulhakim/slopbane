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
import signal
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from phash import dhash
from deep_scan import decode_png


def color_hist(png_path):
    """64-bucket RGB histogram (4 levels per channel), normalized."""
    try:
        w, h, channels, colortype, palette, rows = decode_png(png_path)
    except Exception:
        return None
    hist = [0] * 64
    total = 0
    ystep = max(1, h // 100)
    xstep = max(1, w // 200)
    for y in range(0, h, ystep):
        row = rows[y]
        for x in range(0, w, xstep):
            i = x * channels
            if colortype == 3 and palette:
                r, g, b = palette[row[i]]
            elif colortype == 0:
                r = g = b = row[i]
            else:
                r, g, b = row[i], row[i + 1], row[i + 2]
            hist[(r >> 6) * 16 + (g >> 6) * 4 + (b >> 6)] += 1
            total += 1
    if not total:
        return None
    return [v / total for v in hist]


def hist_dist(a, b):
    if a is None or b is None:
        return 1.0
    return sum(abs(x - y) for x, y in zip(a, b)) / 2.0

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
    # Chrome runs in its own session so a timeout kills the whole
    # Chrome tree, not just the main process (same leak as
    # ship_gate.run: plain subprocess.run orphans Chrome's children).
    proc = subprocess.Popen(
        [chrome, "--headless", "--no-sandbox", "--disable-gpu",
         "--force-prefers-reduced-motion", "--virtual-time-budget=8000",
         "--window-size=1440,900", f"--screenshot={out}",
         "file://" + os.path.abspath(html)],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        start_new_session=True)
    try:
        proc.wait(timeout=120)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, signal.SIGTERM)
        except (ProcessLookupError, PermissionError):
            pass
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                pass
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                pass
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
    b_hist = color_hist(build_shot)
    nearest = (None, 65, 1.0)
    for ex in exemplar_files():
        shot = os.path.join(tmp, os.path.basename(ex) + ".png")
        if not shoot(chrome, ex, shot):
            continue
        d = bin(bh ^ dhash(shot)).count("1")
        hd = hist_dist(b_hist, color_hist(shot))
        if d < nearest[1]:
            nearest = (os.path.basename(ex), d, hd)
    name, dist, hd = nearest
    # dHash alone flickers near the threshold; a near dHash PLUS a near
    # color distribution is a stronger template signal than either alone.
    if dist <= args.threshold or (dist <= args.threshold + 4 and hd <= 0.12):
        print(f"VISUAL FINGERPRINT FAIL: render is {dist} bits from template exemplar {name} "
              f"(threshold {args.threshold}), color histogram distance {hd:.2f}")
        return 2
    print(f"visual fingerprint: nearest template exemplar {name} at {dist} bits "
          f"(threshold {args.threshold}), color histogram distance {hd:.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
