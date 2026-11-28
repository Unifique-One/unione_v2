#!/usr/bin/env bash
# Verify either the clean local state or the restored UNIFIQUE ONE stack.
# Does not change anything.
set -uo pipefail

ROOT=/opt/unione
MODE="${1:-clean}"
fail=0

case "$MODE" in
  clean)
    expected_containers=0
    expected_dns=0
    ;;
  restored)
    expected_containers=8
    expected_dns=20
    ;;
  *)
    printf 'usage: %s clean|restored\n' "$0" >&2
    exit 2
    ;;
esac

containers="$(podman ps -a --filter name=unione- --format '{{.Names}}' | wc -l)"
dns="$(python3 "$ROOT/scripts/deploy/dns.py" count 2>/dev/null || printf 'error')"

printf 'UNIFIQUE ONE deploy state: %s\n' "$MODE"
if [[ "$containers" == "$expected_containers" ]]; then
  printf '  [OK]   containers: %s\n' "$containers"
else
  printf '  [FAIL] containers: %s, expected %s\n' "$containers" "$expected_containers"
  fail=$((fail + 1))
fi
if [[ "$dns" == "$expected_dns" ]]; then
  printf '  [OK]   UNIFIQUE ONE CNAMEs: %s\n' "$dns"
else
  printf '  [FAIL] UNIFIQUE ONE CNAMEs: %s, expected %s\n' "$dns" "$expected_dns"
  fail=$((fail + 1))
fi

printf 'Failed checks: %s\n' "$fail"
exit "$fail"
