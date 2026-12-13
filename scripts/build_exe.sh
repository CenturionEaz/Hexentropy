#!/usr/bin/env bash
set -e

echo "======================================================="
echo "Building Hex Entropy Desktop Binary (Linux / macOS)"
echo "======================================================="

python3 scripts/build_exe.py
echo ""
echo "Build completed successfully!"
echo "Binary available in dist/"
