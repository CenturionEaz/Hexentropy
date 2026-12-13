#!/usr/bin/env bash
set -e

echo "======================================================="
echo "Building Hex Entropy for Web (pygbag WASM)"
echo "======================================================="

# Verify pygbag is installed, or install it on the fly
if ! python3 -m pip show pygbag > /dev/null 2>&1; then
    echo "Installing pygbag for WebAssembly build..."
    python3 -m pip install pygbag
fi

echo "Building static WebAssembly package..."
python3 -m pygbag --build --template hexentropy/web/index_template.html hexentropy

echo ""
echo "Web build finished!"
echo "Static in-browser artifacts compiled to: build/web/"
echo "To preview locally in your browser, run:"
echo "    python3 -m http.server --directory build/web/ 8000"
echo "and open http://localhost:8000 in your browser."
