#!/usr/bin/env bash
set -euo pipefail

PORT="${1:-8000}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "Starting WebGuard local lab server on http://127.0.0.1:${PORT}/"
echo "Serving directory: ${SCRIPT_DIR}"
echo "Press Ctrl+C to stop."
cd "${SCRIPT_DIR}"
python3 -m http.server "${PORT}" --bind 127.0.0.1
