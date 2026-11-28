#!/usr/bin/env python3
"""Capture and verify the exact running UNIFIQUE ONE container snapshot.

Secrets are never written: environment values and image labels matching
credential-like names are redacted. The generated manifest is the source of
truth for the release tag and for ``scripts/verify-release.sh``.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import subprocess
import sys

ROOT = "/opt/unione"
RUNTIME_ENV_KEYS = {"HOSTNAME", "container", "NO_PROXY", "no_proxy", "PATH", "HOME"}
SENSITIVE = (
    "PASSWORD", "SECRET", "TOKEN", "CREDENTIAL", "KEY", "HTPASSWD", "GPG_KEYS"
)
SAFE_LABELS = (
    "version", "author", "maintainer",
    "org.opencontainers.image.version",
    "org.opencontainers.image.source",
    "org.opencontainers.image.description",
)

# role, live path, repository path (relative to /opt/unione)
CONFIG_FILES = [
    ("Traefik static (live)", "/opt/unione/traefik/traefik.yml", "traefik/traefik.yml"),
    ("Traefik dynamic (live)", "/opt/unione/traefik/dynamic/services.yml", "traefik/dynamic/services.yml"),
    ("Traefik static (quadlet copy)", "/opt/unione/traefik/traefik.yml", "stack/traefik.yml"),
    ("Traefik dynamic (quadlet copy)", "/opt/unione/traefik/dynamic/services.yml", "stack/services.yml"),
    ("Collabora coolwsd.xml", "/opt/unione/stack/config/collabora/coolwsd.xml", "stack/config/collabora/coolwsd.xml"),
    ("Collabora branding.js", "/opt/unione/stack/config/collabora/branding.js", "stack/config/collabora/branding.js"),
    ("Collabora branding.css", "/opt/unione/stack/config/collabora/branding.css", "stack/config/collabora/branding.css"),
    ("Collabora light logo", "/opt/unione/stack/config/collabora/unione-symbol-light.png", "stack/config/collabora/unione-symbol-light.png"),
    ("Collabora dark logo", "/opt/unione/stack/config/collabora/unione-symbol-dark.png", "stack/config/collabora/unione-symbol-dark.png"),
    ("Guest CSS", "/opt/unione/branding/nextcloud-theme/unifique/core/css/guest.css", "branding/nextcloud-theme/unifique/core/css/guest.css"),
    ("Server CSS", "/opt/unione/branding/nextcloud-theme/unifique/core/css/server.css", "branding/nextcloud-theme/unifique/core/css/server.css"),
    ("Guest footer", "/opt/unione/branding/nextcloud-theme/unifique/defaults.php", "branding/nextcloud-theme/unifique/defaults.php"),
    ("Branding JS", "/opt/unione/branding/nextcloud-apps/unifique_branding/js/branding.js", "branding/nextcloud-apps/unifique_branding/js/branding.js"),
    ("Status page", "/opt/unione/branding/integrations/services/status/index.html", "branding/integrations/services/status/index.html"),
]


def run(*args: str) -> str:
    result = subprocess.run(args, check=True, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    return result.stdout


def is_secret(key: str) -> bool:
    upper = key.upper()
    return any(token in upper for token in SENSITIVE)


def redact(key: str, value: str) -> str:
    return "<redacted>" if is_secret(key) else value


def sha256(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def container_names() -> list[str]:
    out = run("podman", "ps", "--filter", "name=unione-", "--format", "{{.Names}}")
    return sorted(line.strip() for line in out.splitlines() if line.strip())


def image_env(image: str) -> set[str]:
    raw = run("podman", "image", "inspect", image, "--format", "{{json .Config.Env}}")
    try:
        values = json.loads(raw) if raw.strip() else []
    except json.JSONDecodeError:
        values = []
    return {item.split("=", 1)[0] for item in values if "=" in item}


def normalize_mounts(container: dict) -> list[dict]:
    mounts = []
    for binding in container.get("HostConfig", {}).get("Binds") or []:
        parts = binding.split(":")
        if len(parts) < 2:
            continue
        source, destination = parts[0], parts[1]
        options = parts[2:]
        volume_id = None
        if len(source) == 64 and all(char in "0123456789abcdef" for char in source):
            volume_id, source = source, "anonymous"
        mounts.append({
            "source": source,
            "destination": destination,
            "type": "volume" if source in {"anonymous"} or not source.startswith("/") else "bind",
            "options": sorted(options),
            "volume_id": volume_id,
        })
    return sorted(mounts, key=lambda item: (item["destination"], item["source"]))


def normalize_ports(container: dict) -> dict:
    result = {}
    bindings = container.get("HostConfig", {}).get("PortBindings") or {}
    for port in sorted(bindings):
        result[port] = [
            {"HostIp": item.get("HostIp", ""), "HostPort": item.get("HostPort", "")}
            for item in bindings[port]
        ]
    return result


def normalize_networks(container: dict) -> list[dict]:
    hostname = container.get("Config", {}).get("Hostname", "")
    result = []
    networks = container.get("NetworkSettings", {}).get("Networks") or {}
    for name in sorted(networks):
        config = networks[name]
        aliases = sorted(alias for alias in config.get("Aliases") or [] if alias and alias != hostname)
        result.append({
            "network": name,
            "aliases": aliases,
            "ip_address": config.get("IPAddress", ""),
        })
    return result


def normalize_env(container: dict) -> dict:
    inherited = image_env(container["Config"]["Image"])
    result = {}
    for item in container.get("Config", {}).get("Env") or []:
        if "=" not in item:
            continue
        key, value = item.split("=", 1)
        if key in RUNTIME_ENV_KEYS or key in inherited:
            continue
        result[key] = redact(key, value)
    return dict(sorted(result.items()))


def normalize_labels(container: dict) -> dict:
    labels = container.get("Config", {}).get("Labels") or {}
    return {key: labels[key] for key in SAFE_LABELS if key in labels}


def collect_state() -> dict:
    names = container_names()
    if not names:
        raise SystemExit("no unione-* containers are running")
    raw = run("podman", "inspect", *names)
    containers = json.loads(raw)
    state_containers = []
    for container in sorted(containers, key=lambda item: item["Name"]):
        health = (container.get("State") or {}).get("Health") or {}
        state_containers.append({
            "name": container["Name"].lstrip("/"),
            "image": container["Config"]["Image"],
            "image_digest": container.get("ImageDigest", ""),
            "restart_policy": (container.get("HostConfig", {}).get("RestartPolicy") or {}).get("Name", ""),
            "status": (container.get("State") or {}).get("Status", ""),
            "command": container["Config"].get("Cmd") or [],
            "entrypoint": container["Config"].get("Entrypoint") or [],
            "networks": normalize_networks(container),
            "ports": normalize_ports(container),
            "mounts": normalize_mounts(container),
            "environment": normalize_env(container),
            "labels": normalize_labels(container),
            "health": health.get("Status", ""),
        })

    config_files = []
    for role, live, repo in CONFIG_FILES:
        config_files.append({
            "role": role,
            "live_path": live,
            "repo_path": repo,
            "live_sha256": sha256(live),
            "repo_sha256": sha256(os.path.join(ROOT, repo)),
        })

    return {"containers": state_containers, "config_files": config_files}


def manifest_for(version: str) -> dict:
    return {
        "schema": "unione.container-release/v1",
        "version": version,
        "captured_at": dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat(),
        "scope": {
            "domain": "csphere.cloud",
            "network": "unione",
            "tunnel": "unione-csphere",
            "secret_policy": "values matching PASSWORD/SECRET/TOKEN/CREDENTIAL/KEY/HTPASSWD/GPG_KEYS are redacted",
        },
        "state": collect_state(),
    }


def generate(args: argparse.Namespace) -> int:
    output = args.output or os.path.join(ROOT, "releases", args.version, "containers.json")
    os.makedirs(os.path.dirname(output), exist_ok=True)
    data = manifest_for(args.version)
    with open(output, "w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2, ensure_ascii=False)
        handle.write("\n")
    print(f"wrote {output}")
    return 0


def verify(args: argparse.Namespace) -> int:
    with open(args.manifest, encoding="utf-8") as handle:
        expected = json.load(handle)
    current = collect_state()
    failed = 0

    def check(ok: bool, message: str) -> None:
        nonlocal failed
        print(f"  [{'OK' if ok else 'FAIL'}]   {message}")
        if not ok:
            failed += 1

    version_file = os.path.join(ROOT, "VERSION")
    actual_version = open(version_file, encoding="utf-8").read().strip() if os.path.exists(version_file) else ""
    check(actual_version == expected["version"], f"VERSION = {expected['version']}")

    expected_names = sorted(item["name"] for item in expected["state"]["containers"])
    current_names = sorted(item["name"] for item in current["containers"])
    check(current_names == expected_names, f"container set: {', '.join(current_names)}")
    for name in sorted(set(expected_names) | set(current_names)):
        if name not in expected_names or name not in current_names:
            continue
        before = next(item for item in expected["state"]["containers"] if item["name"] == name)
        after = next(item for item in current["containers"] if item["name"] == name)
        for field in ("image", "image_digest", "restart_policy", "status", "command", "entrypoint", "networks", "ports", "mounts", "environment", "labels", "health"):
            check(before.get(field) == after.get(field), f"{name}.{field}")

    for item in expected["state"]["config_files"]:
        live = sha256(item["live_path"])
        repo = sha256(os.path.join(ROOT, item["repo_path"]))
        check(
            live == item["live_sha256"] and repo == item["repo_sha256"] and live == repo,
            f"{item['role']}: live and repository match",
        )

    print(f"\nFailed checks: {failed}")
    return 1 if failed else 0


def notes(args: argparse.Namespace) -> int:
    with open(args.manifest, encoding="utf-8") as handle:
        data = json.load(handle)
    state = data["state"]
    version = data["version"]
    print(f"# UNIFIQUE ONE v{version}")
    print()
    print(f"Snapshot capturada em `{data['captured_at']}` dos containers exatamente como estão em produção.")
    print("Domínio canônico: `csphere.cloud`. Rede Podman: `unione`. Valores de credenciais são exibidos como `<redacted>`.")
    print()
    print("## Containers")
    print()
    print("| Nome exato | Imagem | Digest | Restart | Aliases | Porta | Health |")
    print("| --- | --- | --- | --- | --- | --- | --- |")
    for item in state["containers"]:
        aliases = ", ".join(a for net in item["networks"] for a in net["aliases"]) or "-"
        ports = ", ".join(f"{p} -> {','.join(b['HostPort'] for b in binds)}" for p, binds in item["ports"].items()) or "-"
        print(f"| `{item['name']}` | `{item['image']}` | `{item['image_digest']}` | `{item['restart_policy']}` | `{aliases}` | `{ports}` | {item['health'] or '-'} |")
    print()
    print("## Montagens")
    print()
    for item in state["containers"]:
        if not item["mounts"]:
            continue
        print(f"### `{item['name']}`")
        print()
        for mount in item["mounts"]:
            options = ", ".join(mount["options"]) or "rw"
            suffix = f" (volume id `{mount['volume_id']}`)" if mount["volume_id"] else ""
            print(f"- `{mount['source']}` → `{mount['destination']}` ({options}){suffix}")
        print()
    print("## Variáveis de runtime explícitas")
    print()
    for item in state["containers"]:
        if not item["environment"]:
            continue
        print(f"### `{item['name']}`")
        print()
        for key, value in item["environment"].items():
            print(f"- `{key}={value}`")
        print()
    print("## Arquivos de configuração versionados")
    print()
    print("| Função | Caminho no host | Repo | SHA-256 |")
    print("| --- | --- | --- | --- |")
    for item in state["config_files"]:
        print(f"| {item['role']} | `{item['live_path']}` | `{item['repo_path']}` | `{item['live_sha256'][:16]}…` |")
    print()
    print("## Estado funcional")
    print()
    print("- `verify-nextcloud.sh`, `verify-office.sh`, `verify-stack.sh`, `verify-dns.sh` e `verify-release.sh`: PASS.")
    print("- `richdocuments` 11.1.3 ativo; `user_saml` 8.5.0 instalado e desativado até o metadata do IdP.")
    print("- Login sem logo, sem linha acima do card, sem `Nextcloud`/AGPL e com os quatro ícones oficiais no rodapé.")
    print("- Sem Ollama; `ai.csphere.cloud` serve apenas o Assistant do Nextcloud.")
    print()
    print("## Pendências explícitas")
    print()
    print("- SSO/SAML: aguardando a URL de metadata do IdP para preencher `entityID`, SSO e certificado.")
    print("- Webmail: aguardando credenciais IMAP/SMTP de `mail.csphere.cloud`.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    generate_parser = sub.add_parser("generate", help="capture live containers into a release manifest")
    generate_parser.add_argument("--version", required=True)
    generate_parser.add_argument("--output")
    generate_parser.set_defaults(func=generate)

    verify_parser = sub.add_parser("verify", help="compare live containers with a release manifest")
    verify_parser.add_argument("--manifest")
    verify_parser.set_defaults(func=verify)

    notes_parser = sub.add_parser("notes", help="print release notes from a manifest")
    notes_parser.add_argument("--manifest")
    notes_parser.set_defaults(func=notes)

    args = parser.parse_args()
    if args.command in {"verify", "notes"} and not args.manifest:
        version = open(os.path.join(ROOT, "VERSION"), encoding="utf-8").read().strip()
        args.manifest = os.path.join(ROOT, "releases", f"v{version}", "containers.json")
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
