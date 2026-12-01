#!/usr/bin/env python3
"""Rule miner: learn candidate rules from the user's eye.

When the user rejects a build that passed every gate, the gates have
a blind spot. This tool diffs the rejected build's fingerprint
against accepted builds (and the slop corpus) and proposes candidate
rules: patterns present in the rejected build, absent in accepted
ones. Candidates are proposals for the user to approve, never rules
applied silently.

Usage: rule_miner.py <rejected-project> [--accepted <dir> ...]
       [--out <file>]
Writes a markdown candidate list (default stdout). Exit 0 always
unless infra error (1). Stdlib only.
"""
import argparse
import collections
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from convergence import fingerprint, iter_texts

HERE = os.path.dirname(os.path.abspath(__file__))


def visible_text(project):
    texts = []
    for path, text in iter_texts([project]):
        if path.lower().endswith((".html", ".htm")):
            t = re.sub(r"<script.*?</script>|<style.*?</style>", " ", text, flags=re.S | re.I)
            t = re.sub(r"<[^>]+>", " ", t)
            texts.append(t)
    return " ".join(texts)


def headings(project):
    out = []
    for path, text in iter_texts([project]):
        if path.lower().endswith((".html", ".htm")):
            for m in re.findall(r"<h[12][^>]*>(.*?)</h[12]>", text, flags=re.S | re.I):
                out.append(re.sub(r"<[^>]+>", "", m).strip().lower())
    return [h for h in out if h]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rejected")
    ap.add_argument("--accepted", nargs="*", default=[])
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    try:
        rfp = fingerprint(args.rejected)
        afps = [fingerprint(a) for a in args.accepted]
    except (OSError, ValueError) as e:
        print(f"rule miner infra error: {e}", file=sys.stderr)
        return 1

    candidates = []

    def only_in_rejected(key, label):
        rset = set(rfp.get(key) or [])
        aset = set()
        for a in afps:
            aset |= set(a.get(key) or [])
        for v in sorted(rset - aset):
            candidates.append(f"- candidate: {label} `{v}` appears in the rejected build, in no accepted build")

    only_in_rejected("colors", "palette color")
    only_in_rejected("fonts", "font family")

    rmat = rfp.get("material") or {}
    for k, v in sorted(rmat.items()):
        if afps and all((a.get("material") or {}).get(k) != v for a in afps):
            candidates.append(f"- candidate: material trait `{k}={v}` differs from every accepted build")

    if rfp.get("skeleton"):
        acc_skels = {a.get("skeleton") for a in afps}
        if rfp["skeleton"] not in acc_skels:
            candidates.append(f"- candidate: section skeleton `{rfp['skeleton']}` not seen in accepted builds")

    rheads = headings(args.rejected)
    aheads = set()
    for a in args.accepted:
        aheads |= set(headings(a))
    for h in rheads:
        words = [w for w in re.split(r"\W+", h) if len(w) > 3]
        if words and not any(all(w in ah for w in words[:2]) for ah in aheads):
            candidates.append(f"- candidate: heading pattern `{h[:60]}` has no counterpart in accepted builds")

    rtext = visible_text(args.rejected).lower()
    atext = " ".join(visible_text(a).lower() for a in args.accepted)
    rwords = collections.Counter(w for w in re.findall(r"[a-z]{5,}", rtext))
    awords = set(re.findall(r"[a-z]{5,}", atext))
    distinctive = [w for w, c in rwords.most_common(40) if c >= 2 and w not in awords]
    for w in distinctive[:8]:
        candidates.append(f"- candidate: copy word `{w}` recurs in the rejected build, absent in accepted copy")

    lines = [
        f"# Rule candidates mined from rejected build: {os.path.basename(os.path.abspath(args.rejected))}",
        "",
        "Each candidate is a pattern the gates currently miss. Approve one",
        "by turning it into a detector rule or a doctrine bullet; reject",
        "the rest. Nothing here applies until a human says so.",
        "",
    ] + (candidates or ["- no distinctive pattern found; the rejection may be taste, not a rule"])
    out = "\n".join(lines) + "\n"
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(out)
        print(f"wrote {len(candidates)} candidate(s) to {args.out}")
    else:
        print(out, end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
