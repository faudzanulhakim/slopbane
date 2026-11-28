#!/usr/bin/env python3
"""State coverage checker: every async surface owes loading, empty
and error states. A component that only renders the happy path is
unfinished, however it looks with data.

Finds files that fetch data (fetch/axios/useQuery/useSWR/async
loaders) and checks the same file for loading, empty and error
handling markers. Missing states are reported per file.

Usage: state_check.py <paths>
Exit 0 covered, 2 missing states. Stdlib only.
"""
import argparse
import os
import re
import sys

FETCH = re.compile(r"\b(fetch\(|axios\.|useQuery|useSWR|useMutation|async function|await fetch)")
LOADING = re.compile(r"(loading|isLoading|pending|skeleton|spinner)", re.IGNORECASE)
EMPTY = re.compile(r"(empty|no results|no data|nothing here|length === 0|\.length == 0|isEmpty)", re.IGNORECASE)
ERROR = re.compile(r"(error|isError|catch\s*\(|failed|retry)", re.IGNORECASE)
EXTS = (".jsx", ".tsx", ".vue", ".svelte", ".html", ".htm", ".js", ".ts")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+")
    args = ap.parse_args()
    files = []
    for p in args.paths:
        if os.path.isdir(p):
            for root, dirs, fs in os.walk(p):
                dirs[:] = [d for d in dirs if d not in ("node_modules", ".git", "dist", "build")]
                files += [os.path.join(root, f) for f in fs if f.lower().endswith(EXTS)]
        elif os.path.isfile(p):
            files.append(p)
    findings = 0
    async_files = 0
    for f in files:
        try:
            text = open(f, encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        if not FETCH.search(text):
            continue
        async_files += 1
        missing = []
        if not LOADING.search(text):
            missing.append("loading")
        if not EMPTY.search(text):
            missing.append("empty")
        if not ERROR.search(text):
            missing.append("error")
        if missing:
            print(f"{f}: fetches data but no {'/'.join(missing)} state")
            findings += 1
    if findings == 0:
        print(f"state check: {async_files} async file(s), all carry loading/empty/error")
        return 0
    print(f"state check: {findings} file(s) missing states")
    return 2


if __name__ == "__main__":
    sys.exit(main())
