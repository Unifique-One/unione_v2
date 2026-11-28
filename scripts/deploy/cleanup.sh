#!/usr/bin/env bash
# Remove the eight UNIFIQUE ONE containers and the 20 UNIFIQUE ONE CNAMEs.
# Scope is limited to csphere.cloud. Volumes, network, secrets and the tunnel
# are preserved. Backups are written before anything is deleted.
set -euo pipefail

ROOT=/opt/unione
BACKUP_DIR="$ROOT/backups"
CONTAINERS=(
  unione-cloudflared
  unione-traefik
  unione-nextcloud
  unione-collabora
  unione-coturn
  unione-status
  unione-redis
  unione-postgres
)

die() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }
log() { printf '[unione] %s\n' "$*"; }

CONFIRM="${CONFIRM_UNIONE_CLEANUP:-}"
if [[ "${1:-}" == "--yes" ]]; then
  CONFIRM=yes
fi
if [[ "$CONFIRM" != "yes" ]]; then
  die "confirm with --yes or CONFIRM_UNIONE_CLEANUP=yes"
fi

mkdir -p "$BACKUP_DIR"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"

existing=()
for name in "${CONTAINERS[@]}"; do
  podman container exists "$name" >/dev/null 2>&1 && existing+=("$name")
done

if [[ "${#existing[@]}" -gt 0 ]]; then
  podman inspect "${existing[@]}" > "$BACKUP_DIR/containers-$STAMP.json"
  cp "$BACKUP_DIR/containers-$STAMP.json" "$BACKUP_DIR/containers-latest.json"
  log "container backup: $BACKUP_DIR/containers-$STAMP.json"
fi

for name in "${CONTAINERS[@]}"; do
  if podman container exists "$name" >/dev/null 2>&1; then
    podman rm -f "$name" >/dev/null
    log "removed $name"
  else
    log "absent $name"
  fi
done

python3 "$ROOT/scripts/deploy/dns.py" delete

log "cleanup complete"
log "remaining containers: $(podman ps -a --format '{{.Names}}' | wc -l)"
log "remaining UNIFIQUE ONE CNAMEs: $(python3 "$ROOT/scripts/deploy/dns.py" count)"
