#!/bin/sh
# Build slopbane. Needs Go 1.23+ (https://go.dev/dl). No dependencies.
#   ./build.sh          build for this machine into ./bin/
#   ./build.sh --all    cross-compile linux/amd64, windows/amd64, darwin/arm64, darwin/amd64
set -e
cd "$(dirname "$0")"
export CGO_ENABLED=0
mkdir -p bin
if [ "$1" = "--all" ]; then
  GOOS=linux   GOARCH=amd64 go build -trimpath -ldflags="-s -w" -o bin/slopbane .
  GOOS=windows GOARCH=amd64 go build -trimpath -ldflags="-s -w" -o bin/slopbane.exe .
  GOOS=darwin  GOARCH=arm64 go build -trimpath -ldflags="-s -w" -o bin/slopbane-darwin-arm64 .
  GOOS=darwin  GOARCH=amd64 go build -trimpath -ldflags="-s -w" -o bin/slopbane-darwin-amd64 .
else
  go build -trimpath -ldflags="-s -w" -o bin/slopbane .
fi
ls -lh bin/
