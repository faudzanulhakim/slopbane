#!/usr/bin/env python3
"""Perceptual hash anti-template: does this page *look* like a stock
template, whatever its code says?

Computes a 64-bit dHash of a screenshot and compares it against a
registry of reference hashes (~/.slopbane/phash-registry.json).
Register known template renders once; later pages within Hamming
distance 10 of any reference are flagged as template-close.

Usage:
  phash.py --register <shot.png|jpg|webp> --label "generic saas landing"
  phash.py --check <shot.png|jpg|webp> [--threshold 10]
  phash.py --list
Exit 0 ok, 2 template-close, 1 infra error. PNG decodes with the
stdlib; JPG/WebP need Pillow (pip install Pillow) and fail with a
clear message without it.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from deep_scan import decode_png

REG = os.path.expanduser("~/.slopbane/phash-registry.json")


def load_image(path):
    """Decode an image to RGB rows: (width, height, rows), each row a list
    of (r, g, b) tuples. PNG decodes with the stdlib decoder; JPG/WebP
    use Pillow when importable and raise a clear ValueError without it,
    instead of the old bare 'not a PNG' traceback."""
    ext = os.path.splitext(path)[1].lower()
    if ext == ".png":
        width, height, channels, colortype, palette, prow = decode_png(path)
        rows = []
        for row in prow:
            line = []
            for x in range(width):
                off = x * channels
                if colortype == 3:
                    rgb = palette[row[off]] if palette else (row[off],) * 3
                elif colortype == 0:
                    rgb = (row[off],) * 3
                else:
                    rgb = tuple(row[off:off + 3])
                line.append(rgb)
            rows.append(line)
        return width, height, rows
    try:
        from PIL import Image
    except ImportError:
        raise ValueError(
            f"{ext or 'this image type'} needs Pillow to decode "
            "(pip install Pillow) or convert the file to PNG")
    with Image.open(path) as im:
        im = im.convert("RGB")
        w, h = im.size
        px = list(im.getdata())
        return w, h, [px[y * w:(y + 1) * w] for y in range(h)]


def dhash(path):
    width, height, rows = load_image(path)
    gray = [[0.299 * r + 0.587 * g + 0.114 * b for (r, g, b) in row]
            for row in rows]
    small = []
    for y in range(8):
        row = []
        for x in range(9):
            sx = min(width - 1, int(x * width / 9))
            sy = min(height - 1, int(y * height / 8))
            row.append(gray[sy][sx])
        small.append(row)
    bits = 0
    for y in range(8):
        for x in range(8):
            bits = (bits << 1) | (1 if small[y][x] > small[y][x + 1] else 0)
    return bits


def load():
    if os.path.isfile(REG):
        try:
            return json.load(open(REG))
        except (ValueError, OSError):
            return []
    return []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--register", metavar="IMAGE")
    ap.add_argument("--check", metavar="IMAGE")
    ap.add_argument("--label", default="")
    ap.add_argument("--threshold", type=int, default=10)
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args()
    items = load()
    if args.list:
        for it in items:
            print(f"{it['hash']:016x}  {it['label']}")
        print(f"{len(items)} reference(s)")
        return 0
    target = args.register or args.check
    if not target:
        ap.print_help()
        return 1
    try:
        h = dhash(target)
    except Exception as e:
        print(f"phash: cannot decode {target} ({e})")
        return 1
    if args.register:
        items.append({"hash": h, "label": args.label or os.path.basename(target)})
        os.makedirs(os.path.dirname(REG), exist_ok=True)
        with open(REG, "w") as f:
            json.dump(items, f, indent=2)
        print(f"registered {h:016x} ({args.label or target})")
        return 0
    worst = None
    for it in items:
        d = bin(h ^ it["hash"]).count("1")
        if worst is None or d < worst[0]:
            worst = (d, it)
    if worst is None:
        print("phash: registry empty; register template references first")
        return 0
    if worst[0] <= args.threshold:
        print(f"TEMPLATE-CLOSE: distance {worst[0]} from '{worst[1]['label']}' (threshold {args.threshold}). "
              "The layout reads as that template; change the skeleton, not the paint.")
        return 2
    print(f"phash: closest reference '{worst[1]['label']}' at distance {worst[0]} (threshold {args.threshold})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
