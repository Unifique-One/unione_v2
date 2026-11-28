#!/usr/bin/env bash
# Restore the 20 UNIFIQUE ONE CNAMEs and redeploy all containers locally.
# The DNS backup is read from /opt/unione/backups/dns-records-latest.json when
# it exists. If a hostname is absent from the backup, the tunnel ID file is
# used to recreate the canonical CNAME target.
set -euo pipefail

ROOT=/opt/unione

die() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }
log() { printf '[unione] %s\n' "$*"; }
warn() { printf '[unione] WARN: %s\n' "$*"; }

CONFIRM="${CONFIRM_UNIONE_RESTORE:-}"
if [[ "${1:-}" == "--yes" ]]; then
  CONFIRM=yes
fi
if [[ "$CONFIRM" != "yes" ]]; then
  die "confirm with --yes or CONFIRM_UNIONE_RESTORE=yes"
fi

DNS_SOURCE=""
if [[ "${2:-}" == --source=* ]]; then
  DNS_SOURCE="${2#--source=}"
fi

if [[ -n "$DNS_SOURCE" ]]; then
  python3 "$ROOT/scripts/deploy/dns.py" restore --source "$DNS_SOURCE"
else
  python3 "$ROOT/scripts/deploy/dns.py" restore
fi

bash "$ROOT/scripts/deploy-all.sh"
bash "$ROOT/scripts/apps/apply-office-sso.sh"

for verifier in \
  "$ROOT/scripts/verify-stack.sh" \
  "$ROOT/scripts/branding/verify-nextcloud.sh" \
  "$ROOT/scripts/apps/verify-office.sh" \
  "$ROOT/scripts/verify-dns.sh"; do
  log "running $(basename "$verifier")"
  bash "$verifier" || warn "$(basename "$verifier") reported failures"
done

if bash "$ROOT/scripts/verify-release.sh" >/tmp/opencode/unione-restore-release.log 2>&1; then
  log "release snapshot verified"
else
  warn "release snapshot differs after recreation; ephemeral IPs and the anonymous TURN volume may have changed"
  tail -5 /tmp/opencode/unione-restore-release.log
fi

log "restore complete"
