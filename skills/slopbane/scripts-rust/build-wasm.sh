#!/bin/sh
# Build slopbane (Rust) for the browser: wasm32-unknown-unknown.
#   ./build-wasm.sh   -> wasm/slopbane.wasm + wasm/slopbane.js
# Needs: rustup target add wasm32-unknown-unknown
set -e
cd "$(dirname "$0")"
mkdir -p wasm
RUSTFLAGS="-C link-arg=--export=slopbane_alloc -C link-arg=--export=slopbane_free -C link-arg=--export=slopbane_scan" \
  cargo build --release --target wasm32-unknown-unknown
TGT="${CARGO_TARGET_DIR:-target}"
cp "$TGT/wasm32-unknown-unknown/release/slopbane.wasm" wasm/slopbane.wasm
ls -lh wasm/
