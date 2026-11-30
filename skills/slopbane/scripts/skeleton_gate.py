#!/usr/bin/env python3
"""Skeleton divergence gate: layout convergence is measurable.

Field lesson (2026-11-28): builds kept passing every gate while copying
the category flagship's layout skeleton (sidebar + hero card + panels).
Color/font convergence checks cannot see that. This gate extracts the
layout skeleton of a build (ordered region tokens from the HTML),
compares it against skeletons of previously registered builds and
against reference skeletons recorded in DESIGN.md, and fails when the
build's skeleton is too close to any of them.

Reference skeletons are written by the agent from viewed screenshots,
one per line in DESIGN.md under "## Reference skeletons":
  - mercury: sidebar topbar hero chart accounts actions panels table

Usage:
  skeleton_gate.py --check <project> [--threshold 0.7]
  skeleton_gate.py --band <project> [--lead <name>] [--floor 0.35] [--threshold 0.7]
  skeleton_gate.py --register <project>
  skeleton_gate.py --show <project>
Exit 0 pass, 2 too similar, 1 infra error. Stdlib only.

--band (field lesson 2026-11-30: reference-led builds kept failing the
eye because the builder flattened the reference into its own template
center - neither following the grammar nor diverging on purpose). It
compares the build skeleton against the LEAD reference skeleton (first
entry in DESIGN.md "Reference skeletons", or --lead <name>) and requires
a band: at or above --floor (the grammar was actually followed) and
below --threshold (not a clone). Below floor = reference ignored;
above threshold = clone. Both fail.
"""
import argparse
import json
import os
import re
import sys

REGISTRY = os.environ.get("SLOPBANE_SKELETON_REGISTRY",
                          os.path.expanduser("~/.slopbane/skeletons.json"))
LANDMARKS = {
    "aside": "sidebar", "header": "topbar", "nav": "nav", "main": "main",
    "section": "section", "article": "article", "table": "table",
    "form": "form", "footer": "footer",
}
HINTS = ["hero", "panel", "card", "chart", "list", "grid", "drawer", "modal",
         "tabs", "toolbar", "stat", "accounts", "actions", "sidebar", "topbar"]


def find_html(project):
    for name in ("index.html", "index.htm"):
        p = os.path.join(project, name)
        if os.path.isfile(p):
            return p
    for root, _dirs, files in os.walk(project):
        for f in sorted(files):
            if f.lower().endswith((".html", ".htm")):
                return os.path.join(root, f)
    return None


def skeleton(html):
    tokens = []
    for m in re.finditer(r"<(aside|header|nav|main|section|article|table|form|footer|div|ul|ol)\b([^>]*)>", html, re.I):
        tag, attrs = m.group(1).lower(), m.group(2)
        tok = None
        cm = re.search(r'class\s*=\s*["\']([^"\']+)["\']', attrs)
        if cm:
            words = cm.group(1).lower().replace("-", " ").replace("_", " ").split()
            for w in words:
                for h in HINTS:
                    if w.startswith(h):
                        tok = h
                        break
                if tok:
                    break
        if tok is None:
            tok = LANDMARKS.get(tag)
        if tok and (not tokens or tokens[-1] != tok):
            tokens.append(tok)
    return tokens[:28]


CHROME = {"sidebar", "nav", "topbar", "footer", "main"}


def content_skeleton(tokens):
    return [t for t in tokens if t not in CHROME]


def lcs_len(a, b):
    dp = [0] * (len(b) + 1)
    for x in a:
        prev = 0
        for j, y in enumerate(b, 1):
            cur = dp[j]
            dp[j] = prev + 1 if x == y else max(dp[j], dp[j - 1])
            prev = cur
    return dp[len(b)]


def similarity(a, b):
    a, b = content_skeleton(a), content_skeleton(b)
    if not a or not b:
        return 0.0
    # longest common subsequence over content tokens, Dice-normalized;
    # chrome (sidebar/topbar/nav) is excluded: every app has it, the
    # convergence that matters is the main-content region order
    return 2 * lcs_len(a, b) / (len(a) + len(b))


def containment(build, lead):
    # Fraction of the lead reference's content regions that appear, in
    # order, in the build. Dice punishes a build that extends the
    # reference with more sections; containment measures only whether
    # the reference grammar was followed.
    b, l = content_skeleton(build), content_skeleton(lead)
    if not l:
        return 0.0
    return lcs_len(b, l) / len(l)


def load_registry():
    try:
        return json.load(open(REGISTRY, encoding="utf-8"))
    except (OSError, ValueError):
        return {}


REF_ALIASES = {"header": "topbar", "navbar": "nav", "navigation": "nav"}


def normalize_ref_tokens(toks):
    # Reference skeletons are written free-form from screenshots
    # ("hero-checklist glowing-trust-card counted-pills"); map each token
    # into the same hint vocabulary the build extractor emits so the band
    # comparison measures grammar, not spelling.
    out = []
    for t in toks:
        t = REF_ALIASES.get(t, t)
        mapped = None
        for part in t.replace("_", "-").split("-"):
            for h in HINTS:
                if part.startswith(h):
                    mapped = h
                    break
            if mapped:
                break
        tok = mapped or t
        if not out or out[-1] != tok:
            out.append(tok)
    return out


def reference_skeletons(project):
    path = os.path.join(project, "DESIGN.md")
    if not os.path.isfile(path):
        return {}
    text = open(path, encoding="utf-8", errors="replace").read()
    m = re.search(r"^##.*reference skeletons\s*$(.*?)(?=^##|\Z)", text, re.I | re.M | re.S)
    if not m:
        return {}
    out = {}
    for line in m.group(1).splitlines():
        lm = re.match(r"\s*[-*]\s*([\w .-]+):\s*(.+)", line)
        if lm:
            toks = [t for t in re.split(r"[\s,>]+", lm.group(2).strip().lower()) if t]
            if toks:
                out[lm.group(1).strip()] = toks
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check")
    ap.add_argument("--band")
    ap.add_argument("--lead")
    ap.add_argument("--floor", type=float, default=0.35)
    ap.add_argument("--register")
    ap.add_argument("--show")
    ap.add_argument("--threshold", type=float, default=0.7)
    args = ap.parse_args()
    project = args.check or args.band or args.register or args.show
    if not project:
        ap.print_usage(sys.stderr)
        return 1
    html_path = find_html(project)
    if not html_path:
        print(f"skeleton gate: no HTML file in {project}")
        return 1
    skel = skeleton(open(html_path, encoding="utf-8", errors="replace").read())
    name = os.path.basename(os.path.abspath(project))
    if args.show:
        print(f"{name}: {' '.join(skel)}")
        return 0
    if args.register:
        reg = load_registry()
        reg[name] = skel
        os.makedirs(os.path.dirname(REGISTRY), exist_ok=True)
        json.dump(reg, open(REGISTRY, "w", encoding="utf-8"), indent=2)
        print(f"registered {name}: {' '.join(skel)}")
        return 0
    if args.band:
        refs = reference_skeletons(project)
        if not refs:
            print("skeleton band: no reference skeletons recorded in DESIGN.md")
            return 1
        lead_name = args.lead or next(iter(refs))
        if lead_name not in refs:
            print(f"skeleton band: lead reference '{lead_name}' not in DESIGN.md (have: {', '.join(refs)})")
            return 1
        lead_toks = normalize_ref_tokens(refs[lead_name])
        s = similarity(skel, lead_toks)
        c = containment(skel, lead_toks)
        print(f"{name} skeleton: {' '.join(skel)}")
        print(f"lead reference {lead_name}: {' '.join(lead_toks)} (recorded: {' '.join(refs[lead_name])})")
        print(f"containment {c:.0%} (floor {args.floor:.0%}), dice {s:.0%} (clone at {args.threshold:.0%})")
        if c < args.floor:
            print("SKELETON BAND FAIL: below floor - the lead reference grammar was ignored; rebuild following it")
            return 2
        if s >= args.threshold:
            print("SKELETON BAND FAIL: at/above threshold - clone of the reference; diverge the shell")
            return 2
        print("SKELETON BAND PASS: follows the reference grammar without cloning it")
        return 0
    worst = (0.0, None)
    compared = False
    for other, toks in load_registry().items():
        if other == name:
            continue
        compared = True
        s = similarity(skel, toks)
        if s > worst[0]:
            worst = (s, f"previous build {other}")
    for ref, toks in reference_skeletons(project).items():
        compared = True
        s = similarity(skel, toks)
        if s > worst[0]:
            worst = (s, f"reference {ref}")
    print(f"{name} skeleton: {' '.join(skel)}")
    if not compared:
        print("skeleton gate: nothing to compare against (register builds, record reference skeletons)")
        return 0
    if worst[1] is None:
        print("closest: none (0% skeleton overlap)")
        print("SKELETON GATE PASS")
        return 0
    print(f"closest: {worst[1]} at {worst[0]:.0%} (threshold {args.threshold:.0%})")
    if worst[0] >= args.threshold:
        print("SKELETON GATE FAIL: layout skeleton converges; change the shell, not the colors")
        return 2
    print("SKELETON GATE PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
