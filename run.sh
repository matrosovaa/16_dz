#!/usr/bin/env sh
# Usage: ./run.sh [input-file] [output-file]
set -eu
ROOT="$(cd "$(dirname "$0")" && pwd)"
INPUT="${1:-$ROOT/examples/network.yaml.src}"
OUTPUT="${2:-result.yaml}"
python3 "$ROOT/src/main.py" --output "$OUTPUT" < "$INPUT"
