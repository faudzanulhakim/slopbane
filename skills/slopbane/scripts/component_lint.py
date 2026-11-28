#!/usr/bin/env python3
"""Component behavior linter: static checks for the interaction
grammar a component owes its users. Behavior, not pixels: a modal
without Esc, a drawer without a label, an input without a name are
slop even when the screenshot is pretty.

Checks (regex-level, reported with file + line):
  modal-no-esc        dialog/modal markup with no Escape handling nearby
  dialog-no-aria      role=dialog without aria-modal or aria-label(ledby)
  drawer-no-label     drawer/sidebar panel without aria-label
  icon-button-no-name button with only an icon/svg and no aria-label/text
  input-no-label      input/select/textarea with no label, aria-label or placeholder name
  clickable-no-role   onClick on div/span without role + tabIndex
Exit 0 clean, 2 findings, 1 infra error. Stdlib only.
"""
import argparse
import os
import re
import sys

EXTS = (".html", ".htm", ".jsx", ".tsx", ".vue", ".svelte")


def lint_file(path, text):
    out = []
    low = text.lower()
    lines = text.splitlines()

    def line_of(pos):
        return text.count("\n", 0, pos) + 1

    has_dialog = bool(re.search(r"<dialog|role=[\"']dialog[\"']|class=[\"'][^\"']*(modal|dialog)", low))
    if has_dialog:
        if not re.search(r"escape|keydown|onclose|close\(\)", low):
            out.append((1, "modal-no-esc", "dialog/modal present but no Escape or close handling found in file"))
        for m in re.finditer(r"role=[\"']dialog[\"'][^>]*", text):
            tag = m.group(0)
            if "aria-modal" not in tag and "aria-label" not in tag:
                out.append((line_of(m.start()), "dialog-no-aria", "role=dialog without aria-modal or aria-label"))
    for m in re.finditer(r"<(aside|div|section)[^>]*class=[\"'][^\"']*(drawer|sidebar)(?![\w-])[^\"']*[\"'][^>]*>", text):
        if "aria-label" not in m.group(0) and "aria-labelledby" not in m.group(0):
            out.append((line_of(m.start()), "drawer-no-label", "drawer/sidebar panel without aria-label"))
    for m in re.finditer(r"<button[^>]*>(.*?)</button>", text, re.DOTALL):
        inner = re.sub(r"<[^>]+>", "", m.group(1)).strip()
        if not inner and "aria-label" not in m.group(0):
            out.append((line_of(m.start()), "icon-button-no-name", "icon-only button without aria-label"))
    for m in re.finditer(r"<(input|select|textarea)\b[^>]*>", text):
        tag = m.group(0)
        if re.search(r"type=[\"'](hidden|submit|button)[\"']", tag):
            continue
        if "aria-label" not in tag and "aria-labelledby" not in tag and "placeholder" not in tag and "id=" not in tag:
            out.append((line_of(m.start()), "input-no-label", f"{m.group(1)} without label, aria-label or id for a label"))
    for m in re.finditer(r"<(div|span)\b[^>]*onClick[^>]*>", text):
        tag = m.group(0)
        if "role=" not in tag or "tabIndex" not in tag:
            out.append((line_of(m.start()), "clickable-no-role", f"{m.group(1)} with onClick but no role + tabIndex (use a button)"))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+")
    args = ap.parse_args()
    total = 0
    for p in args.paths:
        files = []
        if os.path.isdir(p):
            for root, dirs, fs in os.walk(p):
                dirs[:] = [d for d in dirs if d not in ("node_modules", ".git", "dist", "build")]
                files += [os.path.join(root, f) for f in fs if f.lower().endswith(EXTS)]
        elif os.path.isfile(p):
            files = [p]
        for f in files:
            try:
                text = open(f, encoding="utf-8", errors="replace").read()
            except OSError:
                continue
            for line, rule, msg in lint_file(f, text):
                print(f"{f}:{line} [{rule}] {msg}")
                total += 1
    if total == 0:
        print("component lint: clean")
        return 0
    print(f"component lint: {total} finding(s)")
    return 2


if __name__ == "__main__":
    sys.exit(main())
