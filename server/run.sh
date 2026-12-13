#!/bin/bash
# Launcher: creates a private virtualenv with the `mcp` package on first use, then starts the server on stdio.
set -e
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV="${AMR_VENV:-${XDG_CACHE_HOME:-$HOME/.cache}/ai-math-research-kit/venv}"
if [ ! -x "$VENV/bin/python" ] || ! "$VENV/bin/python" -c "import mcp" 2>/dev/null; then
  python3 -m venv "$VENV" >&2
  "$VENV/bin/pip" install -q -r "$HERE/requirements.txt" >&2
fi
exec "$VENV/bin/python" "$HERE/amr_server.py"
