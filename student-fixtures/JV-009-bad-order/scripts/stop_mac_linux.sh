#!/usr/bin/env bash
# UNVERIFIED — stops process on SERVER_PORT (default 8080).
set -euo pipefail
PORT="${SERVER_PORT:-8080}"
if command -v lsof >/dev/null 2>&1; then
  lsof -ti:"$PORT" | xargs -r kill
elif command -v fuser >/dev/null 2>&1; then
  fuser -k "$PORT/tcp" || true
else
  echo "Install lsof or fuser to stop port $PORT"
  exit 1
fi