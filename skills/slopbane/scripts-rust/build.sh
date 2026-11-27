#!/bin/sh
# Build slopbane (Rust). Needs a Rust toolchain (https://rustup.rs).
#   ./build.sh          build for this machine into ./bin/
#   ./build.sh --all    also try windows/darwin targets if their
#                       toolchains are installed (rustup target add ...)
set -e
cd "$(dirname "$0")"
mkdir -p bin
cargo build --release
cp "${CARGO_TARGET_DIR:-target}/release/slopbane" bin/slopbane
if [ "$1" = "--all" ]; then
  for t in x86_64-pc-windows-gnu aarch64-apple-darwin x86_64-apple-darwin; do
    if rustup target list --installed 2>/dev/null | grep -q "^$t$"; then
      cargo build --release --target "$t" || echo "skip $t (linker missing?)"
    else
      echo "skip $t (run: rustup target add $t)"
    fi
  done
  cp target/x86_64-pc-windows-gnu/release/slopbane.exe bin/slopbane.exe 2>/dev/null || true
  cp target/aarch64-apple-darwin/release/slopbane bin/slopbane-darwin-arm64 2>/dev/null || true
  cp target/x86_64-apple-darwin/release/slopbane bin/slopbane-darwin-amd64 2>/dev/null || true
fi
ls -lh bin/
