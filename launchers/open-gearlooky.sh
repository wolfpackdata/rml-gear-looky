#!/usr/bin/env bash
# Build RML Gear Looky, then open dist/index.html with the OS default opener.
# Usage: launchers/open-gearlooky.sh [--clean] [--out DIR]
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root"

py=python3
command -v "$py" >/dev/null 2>&1 || py=python
"$py" -m gearlooky build "$@"

out="${GEARLOOKY_OUT:-dist}"
while [ $# -gt 0 ]; do
  case "$1" in
    --out) out="$2"; shift 2 ;;
    *) shift ;;
  esac
done
case "$out" in /*|[A-Za-z]:*) ;; *) out="$root/$out" ;; esac
index="$out/index.html"

if command -v open >/dev/null 2>&1 && [ "$(uname)" = "Darwin" ]; then
  open "$index"
elif command -v xdg-open >/dev/null 2>&1; then
  xdg-open "$index"
elif command -v start >/dev/null 2>&1 || [ -n "${WINDIR:-}" ]; then
  cmd.exe /c start "" "$(cygpath -w "$index" 2>/dev/null || echo "$index")"
else
  echo "Built $index - open it in your browser."
fi
