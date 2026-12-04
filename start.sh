#!/usr/bin/env sh
# Double-click (or run ./start.sh) to open the interactive analyzer.
cd "$(dirname "$0")" || exit 1
mkdir -p data
if command -v python3 >/dev/null 2>&1; then PY=python3; elif command -v python >/dev/null 2>&1; then PY=python
else echo "Python 3 not found: https://www.python.org/downloads/"; exit 1; fi
UI_LANG="${1:-$(echo "${LANG:-en}" | cut -c1-2)}"
[ "$UI_LANG" = "tr" ] || UI_LANG=en
exec "$PY" -m igrowth.wizard "$UI_LANG"
