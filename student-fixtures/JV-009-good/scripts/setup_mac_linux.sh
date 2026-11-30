#!/usr/bin/env bash
# UNVERIFIED on macOS/Linux in Phase 2.
set -euo pipefail
cd "$(dirname "$0")/../app"
chmod +x mvnw
./mvnw -q -DskipTests package