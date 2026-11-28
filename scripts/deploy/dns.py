#!/usr/bin/env python3
"""Manage only the 20 UNIFIQUE ONE CNAME records in csphere.cloud.

The Cloudflare token is read from /opt/unione/secrets/cloudflare.token and is
never printed or stored in this repository. No other domain, zone or hostname
is touched.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import shutil
import sys
import urllib.error
import urllib.request
from typing import Optional

TOKEN_FILE = "/opt/unione/secrets/cloudflare.token"
ZONE = "55be15abb8ba4040efd0ae0e88216c01"
HOSTS = "cloud drive files office meet calendar contacts forms board whiteboard notes tasks projects ai id auth mail status admin api".split()
TARGETS = {f"{host}.csphere.cloud" for host in HOSTS}
BACKUP_DIR = "/opt/unione/backups"
TUNNEL_ID_FILE = "/opt/unione/secrets/cloudflare.tunnel.id"
API = f"https://api.cloudflare.com/client/v4/zones/{ZONE}/dns_records"


def die(message: str) -> "NoReturn":
    print(f"ERROR: {message}", file=sys.stderr)
    raise SystemExit(1)


def read_token() -> str:
    if not os.path.isfile(TOKEN_FILE):
        die(f"missing {TOKEN_FILE}")
    token = open(TOKEN_FILE, encoding="utf-8").read().strip()
    if not token:
        die(f"empty {TOKEN_FILE}")
    return token


def api(url: str, method: str = "GET", payload: Optional[dict] = None) -> dict:
    data = None
    headers = {
        "Authorization": f"Bearer {read_token()}",
        "Accept": "application/json",
    }
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(url, headers=headers, method=method, data=data)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            result = json.load(response)
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", "replace")
        die(f"HTTP {exc.code} on {method} {url}: {body[:300]}")
    if not result.get("success"):
        die(f"Cloudflare API error: {result.get('errors')}")
    return result


def fetch_all() -> list[dict]:
    result = api(f"{API}?per_page=200")
    return result.get("result", [])


def is_unione_record(record: dict) -> bool:
    return (
        record.get("name") in TARGETS
        and record.get("type") == "CNAME"
        and str(record.get("content", "")).endswith(".cfargotunnel.com")
    )


def backup_records() -> str:
    os.makedirs(BACKUP_DIR, exist_ok=True)
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    timestamped = os.path.join(BACKUP_DIR, f"dns-records-{stamp}.json")
    latest = os.path.join(BACKUP_DIR, "dns-records-latest.json")
    records = fetch_all()
    for path in (timestamped, latest):
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(records, handle, indent=2)
            handle.write("\n")
    return timestamped


def latest_backup() -> str:
    legacy = os.path.join(BACKUP_DIR, "dns-records-before-cleanup.json")
    current = os.path.join(BACKUP_DIR, "dns-records-latest.json")
    if os.path.isfile(current):
        return current
    if os.path.isfile(legacy):
        return legacy
    die("no DNS backup found. Run 'dns.py backup' first or provide --from")


def cmd_backup(args: argparse.Namespace) -> int:
    path = backup_records()
    print(f"backup written: {path}")
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    for record in sorted(fetch_all(), key=lambda item: item.get("name", "")):
        if record.get("name") in TARGETS:
            print(f"{record['name']} {record['type']} {record['content']} proxied={record.get('proxied')}")
    return 0


def cmd_count(args: argparse.Namespace) -> int:
    print(sum(1 for record in fetch_all() if is_unione_record(record)))
    return 0


def cmd_delete(args: argparse.Namespace) -> int:
    path = backup_records()
    print(f"backup written: {path}")
    records = fetch_all()
    selected = [record for record in records if is_unione_record(record)]
    for record in records:
        if record.get("name") in TARGETS and not is_unione_record(record):
            print(f"SKIP unexpected record: {record.get('name')} {record.get('type')} {record.get('content')}")
    found = {record.get("name") for record in selected}
    for name in sorted(TARGETS - found):
        print(f"MISSING hostname: {name}")
    for record in sorted(selected, key=lambda item: item.get("name", "")):
        api(f"{API}/{record['id']}", method="DELETE")
        print(f"deleted {record['name']}")
    remaining = sum(1 for record in fetch_all() if is_unione_record(record))
    print(f"remaining UNIFIQUE ONE records: {remaining}")
    return 0


def tunnel_target() -> str:
    if not os.path.isfile(TUNNEL_ID_FILE):
        die(f"missing {TUNNEL_ID_FILE}")
    tunnel_id = open(TUNNEL_ID_FILE, encoding="utf-8").read().strip()
    if not tunnel_id:
        die(f"empty {TUNNEL_ID_FILE}")
    return f"{tunnel_id}.cfargotunnel.com"


def cmd_restore(args: argparse.Namespace) -> int:
    source = args.source or latest_backup()
    with open(source, encoding="utf-8") as handle:
        backup = json.load(handle)
    saved = {
        record["name"]: record
        for record in backup
        if is_unione_record(record)
    }
    default_target = tunnel_target()
    existing = {
        record.get("name"): record
        for record in fetch_all()
        if record.get("name") in TARGETS
    }
    for name in sorted(TARGETS):
        if name in existing:
            print(f"exists  {name}")
            continue
        record = saved.get(name, {})
        content = record.get("content") or default_target
        api(API, method="POST", payload={
            "type": "CNAME",
            "name": name,
            "content": content,
            "proxied": True,
            "ttl": 1,
        })
        print(f"created {name} -> {content}")
    remaining = sum(1 for record in fetch_all() if is_unione_record(record))
    print(f"restored UNIFIQUE ONE records: {remaining}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("backup", help="back up all records in the csphere.cloud zone").set_defaults(func=cmd_backup)
    sub.add_parser("list", help="list the 20 UNIFIQUE ONE records").set_defaults(func=cmd_list)
    sub.add_parser("count", help="print the number of UNIFIQUE ONE CNAMEs").set_defaults(func=cmd_count)
    sub.add_parser("delete", help="delete only the 20 UNIFIQUE ONE CNAMEs").set_defaults(func=cmd_delete)
    restore = sub.add_parser("restore", help="recreate the 20 UNIFIQUE ONE CNAMEs")
    restore.add_argument("--source", help=f"backup JSON file, default: {BACKUP_DIR}/dns-records-latest.json")
    restore.set_defaults(func=cmd_restore)
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
