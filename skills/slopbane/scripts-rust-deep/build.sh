#!/bin/sh
# Build slopbane-deep (Rust port of deep_scan.py tokens/structure/copy/code-js).
#   ./build.sh   -> bin/slopbane-deep
# The Python AST code analysis and PNG shot analysis stay in deep_scan.py.
set -e
cd "$(dirname "$0")"
mkdir -p bin
cargo build --release
TGT="${CARGO_TARGET_DIR:-target}"
cp "$TGT/release/slopbane-deep" bin/slopbane-deep
ls -lh bin/
