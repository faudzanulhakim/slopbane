#!/usr/bin/env python3
# slopbane-disable console-log: CLI harness; printed verdicts are the product
# slopbane-disable placeholder-identity: mutation snippets below name the placeholders they inject
# slopbane-disable lorem: mutation snippets below inject lorem on purpose
# slopbane-disable emoji-comment: mutation snippets below inject emoji bullets on purpose
"""Differential fuzz parity: 4 detector implementations, mutated inputs.

Selftest proves parity on fixtures. This harness proves it on inputs
nobody curated: seed files are mutated (slop snippets injected, lines
dropped/duplicated, colors and fonts swapped) with a seeded RNG, then
Python, Rust, Go and WASM detectors must agree on score and finding
identity (rule, line, severity, snippet) for every mutant. Comparing
only (score, count) is not enough: two implementations can agree on
score and count while disagreeing on which rule fired where. Any
disagreement saves the mutant for triage.

Usage: fuzz_parity.py [--n 50] [--seed 42] [--keep-dir dir]
Exit 0 full parity, 2 mismatches found, 1 infra error. Stdlib only
(node required for the WASM leg; skipped with a note if absent).
"""
import argparse
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)

SNIPPETS = [
    "<style>.x{background:linear-gradient(90deg,#8b5cf6,#6366f1);font-family:Inter,sans-serif}</style>",
    "<p>Lorem ipsum dolor sit amet, consectetur adipiscing elit.</p>",
    "<!-- leverage robust seamless cutting-edge solution -->",
    "<div style='box-shadow:0 0 40px #a855f7;border-radius:9999px'>🚀 Launch</div>",
    "<p>John Doe - john@example.com - 0812-3456-7890</p>",
    "<style>.y{animation:bounce 1s cubic-bezier(.68,-0.55,.27,1.55) infinite}</style>",
    "<script>console.log('debug'); function stub(){ return null; }</script>",
    "<h1>Welcome to our platform →</h1><p>It's not just a tool, it's a revolution.</p>",
    "<style>body{font-family:Roboto;color:#767676;background:#ffffff}</style>",
    "<ul><li>✅ Fast</li><li>✅ Secure</li><li>✅ Scalable</li></ul>",
    "# TODO: implement this properly later\nprint('=== START ===')",
    "<div class='card' style='border-left:4px solid #6366f1'>Feature</div>",
]
COLORS = ["#8b5cf6", "#111111", "#f4f1e8", "#00ff41", "#ff0000", "#1f4fd6", "#ffc700", "#767676"]
FONTS = ["Inter", "Roboto", "Archivo", "Georgia", "Space Mono", "Helvetica", "Poppins"]


def mutate(text, rng):
    lines = text.split("\n")
    for _ in range(rng.randint(1, 4)):
        op = rng.random()
        if op < 0.35:
            lines.insert(rng.randint(0, len(lines)), rng.choice(SNIPPETS))
        elif op < 0.55 and len(lines) > 4:
            del lines[rng.randint(0, len(lines) - 1)]
        elif op < 0.7 and lines:
            i = rng.randint(0, len(lines) - 1)
            lines.insert(i, lines[i])
        elif op < 0.85:
            text2 = "\n".join(lines)
            text2 = text2.replace(rng.choice(COLORS), rng.choice(COLORS))
            lines = text2.split("\n")
        else:
            text2 = "\n".join(lines)
            text2 = text2.replace(rng.choice(FONTS), rng.choice(FONTS))
            lines = text2.split("\n")
    return "\n".join(lines)


def run_json(cmd, path):
    r = subprocess.run(cmd + [path], capture_output=True, text=True, timeout=120)
    return json.loads(r.stdout)


def norm(report):
    """Full finding identity: (score, sorted finding tuples).

    Each finding is (basename, rule, line, severity, snippet). Two
    implementations that agree on score and count but not on which rule
    fired where (e.g. different severity for the same rule) must NOT
    pass as equal.
    """
    found = []
    for res in report.get("results", []) or []:
        for f in res.get("findings", []) or []:
            found.append((os.path.basename(res.get("path", "")),
                          f.get("rule"), f.get("line"),
                          f.get("severity"), f.get("snippet")))
    return report.get("score"), tuple(sorted(found, key=str))


def wasm_batch(files):
    node = shutil.which("node")
    wasm = os.path.join(SKILL, "scripts-rust", "wasm", "slopbane.wasm")
    loader = os.path.join(SKILL, "scripts-rust", "wasm", "slopbane.js")
    if not node or not os.path.isfile(wasm):
        return None
    script = (
        f'import {{ loadSlopbane }} from "file://{loader}";\n'
        'import { readFileSync } from "fs";\n'
        f'const sb = await loadSlopbane(readFileSync("{wasm}"));\n'
        'for (const f of process.argv.slice(2)) {\n'
        '  const r = sb.scan(f.split("/").pop(), readFileSync(f, "utf8"));\n'
        '  console.log(JSON.stringify({file: f, score: r.score, results: r.results}));\n'
        '}\n'
    )
    with tempfile.NamedTemporaryFile("w", suffix=".mjs", delete=False) as tf:
        tf.write(script)
        tf_path = tf.name
    try:
        r = subprocess.run([node, tf_path] + files, capture_output=True, text=True, timeout=300)
        out = {}
        for line in r.stdout.splitlines():
            d = json.loads(line)
            out[d["file"]] = norm(d)
        return out
    finally:
        os.unlink(tf_path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=50)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--keep-dir", default=None)
    args = ap.parse_args()
    rng = random.Random(args.seed)
    seeds = [os.path.join(SKILL, "examples", f) for f in ("slop-sample.html", "vibe-sample.html", "vibe-fixed.html", "clean-sample.html")]
    seeds = [s for s in seeds if os.path.isfile(s)]
    if not seeds:
        print("no seed fixtures found")
        return 1
    keep = args.keep_dir or tempfile.mkdtemp(prefix="fuzz-parity-")
    os.makedirs(keep, exist_ok=True)
    mutants = []
    for i in range(args.n):
        src = open(rng.choice(seeds), encoding="utf-8", errors="replace").read()
        p = os.path.join(keep, f"mutant-{i:03d}.html")
        open(p, "w", encoding="utf-8").write(mutate(src, rng))
        mutants.append(p)
    impls = {
        "python": [sys.executable, os.path.join(HERE, "slopbane.py"), "--json"],
        "rust": [os.path.join(SKILL, "scripts-rust", "bin", "slopbane"), "--json"],
        "go": [os.path.join(SKILL, "scripts-go", "bin", "slopbane"), "--json"],
    }
    wasm = wasm_batch(mutants)
    mismatches = 0
    for p in mutants:
        results = {}
        for name, cmd in impls.items():
            try:
                results[name] = norm(run_json(cmd, p))
            except Exception as e:
                results[name] = f"ERROR {e}"
        if wasm is not None:
            results["wasm"] = wasm.get(p, "MISSING")
        if len(set(results.values())) > 1:
            mismatches += 1
            # Compact summary only: the full identity tuples are large,
            # the saved mutant file carries the triage detail.
            summary = {name: (v[0], len(v[1])) if isinstance(v, tuple) else v
                       for name, v in results.items()}
            print(f"MISMATCH {os.path.basename(p)}: {summary}")
    legs = "python/rust/go" + ("/wasm" if wasm is not None else " (wasm skipped: no node)")
    print(f"fuzz parity: {args.n} mutants x {legs}, seed {args.seed}: {mismatches} mismatch(es); mutants in {keep}")
    return 2 if mismatches else 0


if __name__ == "__main__":
    sys.exit(main())
