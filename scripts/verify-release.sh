#!/usr/bin/env bash
# Verify that the running UNIFIQUE ONE containers still match the release
# manifest referenced by /opt/unione/VERSION. Read-only; changes nothing.
set -euo pipefail

ROOT=/opt/unione
RELEASE_DIR="$ROOT/releases/v$(tr -d '\n' < "$ROOT/VERSION")"
exec python3 "$ROOT/scripts/release/container_release.py" verify --manifest "${1:-$RELEASE_DIR/containers.json}"
