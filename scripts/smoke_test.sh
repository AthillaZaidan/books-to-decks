#!/usr/bin/env bash
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
python_bin="${PYTHON:-python3}"
out="$(mktemp -d)"
trap 'rm -rf "$out"' EXIT

"$python_bin" "$here/scripts/build_deck.py" "$here/examples/showcase.yaml" "$out/showcase.pptx" | tee "$out/log"
grep -q "no layout warnings" "$out/log"
test -s "$out/showcase.pptx"
echo "smoke test passed"
