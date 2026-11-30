#!/usr/bin/env python3
"""Post-edit detector hook for agent runtimes (Claude Code, Cursor, ...).

Reads the hook payload JSON on stdin, finds the edited file path,
runs the slopbane detector on that one file, and prints a compact
finding summary for the agent to act on. Silent on a clean file.
Always exits 0: the hook advises, it never blocks an edit.

Usage (wired by hooks/hooks.json in the plugin):
  hook_post_edit.py < payload.json
Stdlib only.
"""
# slopbane-disable console-log: hook script; printed findings are the product
import json
import os
import subprocess
import sys

EXTS = (".html", ".htm", ".css", ".js", ".jsx", ".ts", ".tsx", ".vue",
        ".svelte", ".py", ".go", ".rs", ".md", ".txt")


def edited_path(payload):
    ti = payload.get("tool_input") or payload.get("toolInput") or {}
    for key in ("file_path", "filePath", "path"):
        if ti.get(key):
            return ti[key]
    for key in ("file_path", "filePath", "path"):
        if payload.get(key):
            return payload[key]
    return None


def detector_cmd():
    here = os.path.dirname(os.path.abspath(__file__))
    rust = os.path.join(here, "..", "scripts-rust", "bin", "slopbane")
    if os.path.isfile(rust) and os.access(rust, os.X_OK):
        return [rust]
    return [sys.executable, os.path.join(here, "slopbane.py")]


def main():
    try:
        payload = json.load(sys.stdin)
    except (ValueError, OSError):
        return 0
    path = edited_path(payload)
    if not path or not path.lower().endswith(EXTS) or not os.path.isfile(path):
        return 0
    try:
        r = subprocess.run(detector_cmd() + ["--json", path],
                           capture_output=True, text=True, timeout=30)
        data = json.loads(r.stdout)
    except (OSError, ValueError, subprocess.SubprocessError):
        return 0
    findings = []
    for res in data.get("results", []):
        findings.extend(res.get("findings", []))
    if not findings:
        return 0
    score = data.get("score", "?")
    print(f"slopbane: {path} scores {score}/100, {len(findings)} finding(s). "
          "Fix or justify each before delivery:")
    for f in findings[:8]:
        print(f"  L{f.get('line', '?')} [{f.get('severity', '?')}] {f.get('rule', '?')}")
    if len(findings) > 8:
        print(f"  ... and {len(findings) - 8} more (run the detector for the full list)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
