#!/usr/bin/env bash
# Serve the city browser. It must be http rather than file:// — a page opened from the
# filesystem cannot fetch its own data.
set -euo pipefail
cd "$(dirname "$0")/.."

PORT="${1:-8765}"
PY="${PY:-.venv/bin/python}"
[ -x "$PY" ] || PY=python3

if [ ! -f web/data/city-2026.json ]; then
  echo "exporting city data first..."
  "$PY" tools/export_web.py --year 2026
fi

echo "Black Rock City 2026 (WebGL) → http://localhost:${PORT}/"
echo "drag orbit · WASD walk · click a camp · R overhead"
exec "$PY" -m http.server "$PORT" --directory web
