#!/usr/bin/env python3
"""Turn a filled DESIGN.md into a compact builder-ready spec block.

Field lesson: the artifact builder (and any external coding agent)
never sees this skill - it receives only the request text. Handing it
the whole DESIGN.md works but bloats the handoff; handing it nothing
means it guesses the direction. This extracts the binding parts -
direction decision, tokens, material system, signature decisions,
taken/developed/refused, seed layout consequence, reference skeletons
- into one paste-ready brief with a hard-constraints footer.

Usage:
  builder_brief.py <project-dir> [--out <file>]
Prints to stdout by default. Exit 2 when DESIGN.md is missing or has
no tokens/signature sections (run kickoff + design_gate first).
Stdlib only.
"""
import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design_tokens

SECTIONS = [
    ("Direction decision", r"direction decision"),
    ("Visual traits", r"visual traits"),
    ("Material system", r"material system"),
    ("Tokens", r"^tokens\b|design tokens"),
    ("Signature decisions", r"signature decisions"),
    ("Seed layout consequence", r"seed layout consequence"),
    ("Reference skeletons", r"reference skeletons"),
    ("Taken / developed / refused", r"taken|developed|refused|diambil|dikembangkan|ditolak"),
]

FOOTER = """HARD CONSTRAINTS (detector fails the build otherwise):
- No em-dash character anywhere. No outline:none - use :focus-visible.
- No emoji as icons; one inline-SVG icon family.
- Spacing on a 4px grid; radius scale <= 4 steps; shadow scale <= 3 steps; font sizes <= 7 steps.
- No centered hero. No gradient text. Hover feedback on every interactive element.
- Follow the tokens and signature decisions above exactly; do not substitute a generic template."""


def extract_sections(text):
    """Split markdown into {heading_lower: body} on ## headings."""
    parts = re.split(r"(?m)^##\s+", text)
    out = {}
    for part in parts[1:]:
        head, _, body = part.partition("\n")
        out[head.strip().lower()] = body.strip()
    return out


def find(sections, pattern):
    rx = re.compile(pattern, re.I)
    for head, body in sections.items():
        if rx.search(head):
            return body
    return ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--out", default="")
    args = ap.parse_args()
    design = os.path.join(args.project, "DESIGN.md")
    if not os.path.isfile(design):
        print(f"builder_brief: no DESIGN.md in {args.project} - run kickoff.py first",
              file=sys.stderr)
        return 2
    text = open(design, encoding="utf-8").read()
    sections = extract_sections(text)

    decision = ""
    m = re.search(r"(?im)^\s*[-*]?\s*direction decision:\s*(.+)$", text)
    if m:
        decision = m.group(1).strip()

    blocks = ["BUILD SPEC (from DESIGN.md - follow exactly; do not invent a different direction):"]
    if decision:
        blocks.append(f"Direction decision: {decision}")
    # Tokens live in the frontmatter (single source of truth); render
    # them as CSS variables with their jobs. The legacy ## Tokens
    # section is the fallback for older projects.
    read = design_tokens.read_tokens(text)
    tokens_body = ""
    if read["source"] == "frontmatter":
        lines = []
        for group in design_tokens.GROUPS:
            for name, fields in read["tokens"].get(group, {}).items():
                var = design_tokens.css_var_name(group, name)
                line = f"- {var}: {fields.get('value', '')}"
                if fields.get("substitute"):
                    line += f" (substitute: {fields['substitute']})"
                if fields.get("job"):
                    line += f" - {fields['job']}"
                lines.append(line)
        tokens_body = "\n".join(lines)
    got_core = False
    for label, pattern in SECTIONS:
        body = tokens_body if label == "Tokens" and tokens_body \
            else find(sections, pattern)
        if body:
            if label in ("Tokens", "Signature decisions"):
                got_core = True
            blocks.append(f"## {label}\n{body}")
    if not got_core:
        print("builder_brief: DESIGN.md lacks Tokens/Signature decisions - "
              "fill it and pass design_gate --strict first", file=sys.stderr)
        return 2
    blocks.append(FOOTER)
    brief = "\n\n".join(blocks) + "\n"
    if args.out:
        open(args.out, "w", encoding="utf-8").write(brief)
        print(f"builder brief written -> {args.out} ({len(brief)} chars)")
    else:
        sys.stdout.write(brief)
    return 0


if __name__ == "__main__":
    sys.exit(main())
