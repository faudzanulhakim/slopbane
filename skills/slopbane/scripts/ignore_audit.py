#!/usr/bin/env python3
"""Stale-suppression audit: a waiver that no longer waives anything rots.

Finds every `slopbane-disable <rule>` suppression in the target files,
runs the detector, and reports suppressions whose rule produces no
finding in that file anymore (the code changed, the waiver stayed).
Stale waivers hide future regressions: remove them.

Usage: ignore_audit.py <file-or-dir> [...]
Exit 0 no stale waivers, 2 stale waivers found, 1 infra error.
Stdlib only.
"""
# slopbane-disable console-log: CLI checker; printed verdicts are the product
import json
import os
import re
import subprocess
import sys

SUPPRESS_RX = re.compile(r"slopbane-disable\s+([a-z0-9-]+)")
EXTS = (".html", ".htm", ".css", ".js", ".jsx", ".ts", ".tsx", ".vue",
        ".svelte", ".py", ".go", ".rs", ".md", ".txt")


def iter_files(paths):
    for p in paths:
        if os.path.isdir(p):
            for root, _dirs, names in os.walk(p):
                if "node_modules" in root or "/.git" in root:
                    continue
                for n in names:
                    if n.lower().endswith(EXTS):
                        yield os.path.join(root, n)
        elif os.path.isfile(p):
            yield p


def detector_cmd():
    here = os.path.dirname(os.path.abspath(__file__))
    rust = os.path.join(here, "..", "scripts-rust", "bin", "slopbane")
    if os.path.isfile(rust) and os.access(rust, os.X_OK):
        return [rust]
    return [sys.executable, os.path.join(here, "slopbane.py")]


def main():
    paths = sys.argv[1:]
    if not paths:
        print("usage: ignore_audit.py <file-or-dir> [...]", file=sys.stderr)
        return 1
    files = list(iter_files(paths))
    suppressed = {}
    for f in files:
        text = open(f, encoding="utf-8", errors="replace").read()
        rules = SUPPRESS_RX.findall(text)
        if rules:
            suppressed[f] = set(rules)
    if not suppressed:
        print("ignore audit: no suppressions found")
        return 0
    stale = []
    for f, rules in suppressed.items():
        # Temporarily neutralize this file's suppressions by scanning a copy
        # is overkill; instead ask the detector with suppressions disabled
        # via a temp copy with the markers stripped.
        import tempfile
        text = open(f, encoding="utf-8", errors="replace").read()
        stripped = SUPPRESS_RX.sub("slopbane-xdisable", text)
        with tempfile.NamedTemporaryFile("w", suffix=os.path.splitext(f)[1],
                                         delete=False, encoding="utf-8") as tf:
            tf.write(stripped)
            tmp = tf.name
        try:
            r = subprocess.run(detector_cmd() + ["--json", tmp],
                               capture_output=True, text=True, timeout=60)
            data = json.loads(r.stdout)
        except (OSError, ValueError, subprocess.SubprocessError):
            os.unlink(tmp)
            print(f"ignore audit: detector failed on {f}", file=sys.stderr)
            return 1
        os.unlink(tmp)
        live_rules = set()
        for res in data.get("results", []):
            for fd in res.get("findings", []):
                live_rules.add(fd.get("rule"))
        for rule in sorted(rules):
            if rule not in live_rules:
                stale.append(f"{f}: suppression for '{rule}' matches no finding anymore")
    if stale:
        print(f"IGNORE AUDIT FAIL: {len(stale)} stale suppression(s):")
        for line in stale:
            print(f"  {line}")
        return 2
    print(f"ignore audit: all {sum(len(v) for v in suppressed.values())} suppression(s) still match live findings")
    return 0


if __name__ == "__main__":
    sys.exit(main())
