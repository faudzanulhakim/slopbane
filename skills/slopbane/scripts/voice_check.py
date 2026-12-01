#!/usr/bin/env python3
"""Voice fingerprint: does the copy sound generated?

Generated prose has measurable habits: sentences of near-uniform
length (low burstiness), the same sentence openers repeated, and a
narrow vocabulary (low type-token ratio). Human copy varies. This
check measures those three on visible text.

Usage: voice_check.py <file-or-dir> [...]
Exit 0 clean, 2 findings, 1 infra error. Stdlib only.
"""
import os
import re
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from convergence import iter_texts


def visible_text(project):
    texts = []
    for path, text in iter_texts([project]):
        if path.lower().endswith((".html", ".htm", ".md", ".txt")):
            t = re.sub(r"<script.*?</script>|<style.*?</style>", " ", text, flags=re.S | re.I)
            t = re.sub(r"<[^>]+>", " ", t)
            texts.append(t)
    return " ".join(texts)


def check(text):
    findings = []
    sentences = [s.strip() for s in re.split(r"[.!?]+", text) if len(s.strip().split()) >= 3]
    if len(sentences) >= 8:
        lengths = [len(s.split()) for s in sentences]
        mean = statistics.mean(lengths)
        burst = (statistics.pstdev(lengths) / mean) if mean else 0
        if burst < 0.35:
            findings.append(f"low burstiness {burst:.2f} over {len(sentences)} sentences (uniform sentence length)")
        openers = [tuple(s.lower().split()[:2]) for s in sentences]
        top = max(set(openers), key=openers.count)
        share = openers.count(top) / len(openers)
        if share >= 0.3 and openers.count(top) >= 3:
            findings.append(f"repeated sentence opener '{' '.join(top)}' in {share:.0%} of sentences")
    words = re.findall(r"[a-zA-Z]{3,}", text.lower())
    if len(words) >= 120:
        ttr = len(set(words)) / len(words)
        if ttr < 0.35:
            findings.append(f"low lexical diversity (type-token ratio {ttr:.2f} over {len(words)} words)")
    return findings


def main():
    if len(sys.argv) < 2:
        print("usage: voice_check.py <file-or-dir> [...]", file=sys.stderr)
        return 1
    all_findings = []
    for target in sys.argv[1:]:
        text = visible_text(target)
        for f in check(text):
            all_findings.append(f"{os.path.basename(target)}: {f}")
    if all_findings:
        print(f"voice check: {len(all_findings)} finding(s)")
        for f in all_findings:
            print(f"  - {f}")
        return 2
    print("voice check: clean")
    return 0


if __name__ == "__main__":
    sys.exit(main())
