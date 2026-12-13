#!/bin/bash
# One Lean run with a hard memory cap and a time limit.
# usage: LAKE_DIR=/path/to/lean/project [LEAN_MEM=7G] [LEAN_TIMEOUT=1200] leanrun.sh /abs/path/file.lean
# Start every Lean worker through this script (rule 8: engineer the resource limits). Never end processes by pattern (no pkill -f).
set -u
: "${LAKE_DIR:?set LAKE_DIR to the Lean project directory}"
MEM="${LEAN_MEM:-7G}"; TMO="${LEAN_TIMEOUT:-1200}"
cd "$LAKE_DIR" || exit 2
if command -v systemd-run >/dev/null 2>&1 && systemd-run --user --scope --quiet true 2>/dev/null; then
  exec systemd-run --user --scope --quiet -p MemoryMax="$MEM" -p MemorySwapMax=0 nice timeout "$TMO" lake env lean "$@"
else
  echo "warning: no systemd-run --user; running WITHOUT a hard memory cap (virtual-memory limit only)" >&2
  LIM_KB=$(( ${MEM%G} * 1024 * 1024 * 3 ))
  ulimit -v "$LIM_KB" 2>/dev/null || true
  exec nice timeout "$TMO" lake env lean "$@"
fi
