#!/usr/bin/env python3
"""Demo-data realism check: does the sample data read as generated?

Field lesson (2026-11-28, code fingerprint round): AI-written demo data
gives itself away - placeholder names, round-number clusters, lorem
text, example.com emails, prices like 100/50/25, users named Test.
Real data is lumpy: odd prices, uneven counts, specific names.

Scans HTML/JS/JSON/text for:
  - lorem ipsum and placeholder copy
  - placeholder people (John Doe, Jane Doe, Test User, Admin User)
  - example.com / test@test emails, 123-456 phone patterns
  - round-number clusters: >=6 of {10,25,50,75,100,200,500,1000} as data values
  - sequential IDs everywhere (item-1..item-9 as visible copy)

Usage: data_realism.py <project-or-file> [...]
Exit 0 clean, 2 findings, 1 infra error. Stdlib only.
"""
# slopbane-disable placeholder-identity: the patterns below name the placeholders they hunt
# slopbane-disable lorem: the pattern below names the placeholder copy it hunts
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from deep_scan import iter_files, read_text

PATTERNS = [
    ("lorem-ipsum", re.compile(r"lorem ipsum|dolor sit amet", re.I), "lorem placeholder copy"),
    ("placeholder-person", re.compile(r"\b(John Doe|Jane Doe|Test User|Admin User|Sample User|Nama Pengguna|Pengguna Contoh)\b"), "placeholder person name"),
    ("placeholder-email", re.compile(r"[\w.]+@(example\.com|test\.com|email\.com|domain\.com)|test@test"), "placeholder email"),
    ("placeholder-phone", re.compile(r"123[- ]456|0812[- ]?3456|\+1 555"), "placeholder phone number"),
    ("todo-copy", re.compile(r"\b(TODO|FIXME|XXX):?\s*(isi|tulis|ganti|fill|write|replace)", re.I), "unfinished copy marker"),
]
ROUND = re.compile(r"(?<![\w.])((?:10|25|50|75|100|200|500|1000)(?:[.,]0+)?)(?![\w%])")
SEQ = re.compile(r"\b(item|product|produk|user|pengguna|data)[- ]?([1-9])\b", re.I)


def scan(path):
    findings = []
    text = read_text(path)
    # Numeric checks run on visible copy only: CSS values and JS constants
    # are code, not data. Strip style/script blocks and tags.
    text_nocss = re.sub(r"<style.*?</style>", "", text, flags=re.S | re.I)
    text_nocss = re.sub(r"<script.*?</script>", "", text_nocss, flags=re.S | re.I)
    text_nocss = re.sub(r"<[^>]+>", " ", text_nocss)
    for name, rx, msg in PATTERNS:
        for m in rx.finditer(text):
            line = text[:m.start()].count("\n") + 1
            findings.append(f"{path}:{line} [{name}] {msg}: {m.group(0)[:40]}")
    rounds = ROUND.findall(text_nocss)
    if len(rounds) >= 8:
        findings.append(f"{path}:1 [round-number-cluster] {len(rounds)} round data values (10/25/50/100...) - real data is lumpy")
    seqs = SEQ.findall(text_nocss)
    if len(seqs) >= 4:
        findings.append(f"{path}:1 [sequential-placeholder] {len(seqs)} sequential placeholder names (item-1, item-2...)")
    return findings


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    all_findings = []
    for p in iter_files(sys.argv[1:]):
        if p.lower().endswith((".html", ".htm", ".js", ".jsx", ".ts", ".tsx", ".json", ".vue", ".svelte", ".py")):
            all_findings += scan(p)
    for f in all_findings:
        print(f)
    print(f"data realism: {len(all_findings)} finding(s)")
    return 2 if all_findings else 0


if __name__ == "__main__":
    sys.exit(main())
