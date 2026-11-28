# Changelog

Todas as mudanças relevantes do UNIFIQUE ONE são documentadas aqui. Formato baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/).

## [Unreleased]

### Added

- `scripts/deploy/cleanup.sh`, `scripts/deploy/restore.sh`, `scripts/deploy/dns.py` e `scripts/deploy/verify.sh` para limpeza e restauração controlada do ambiente local, com backup automático e confirmação explícita.
- Documentação operacional em `scripts/deploy/README.md`.

## [1.0.0] — 2026-11-28

### Added

- Snapshot verificável dos oito containers em produção (`releases/v1.0.0/containers.json`) com nomes exatos, imagens, digests, restart policy, aliases, IPs, portas, mounts, environment sem segredos e hashes dos arquivos de configuração.
- `scripts/release/container_release.py` para gerar, verificar e renderizar notas da release.
- `scripts/verify-release.sh` para confirmar que a produção continua idêntica ao manifesto publicado.
- `richdocuments` 11.1.3 integrado ao Collabora com branding UNIFIQUE ONE via montagens read-only.
- `user_saml` 8.5.0 instalado e pronto, aguardando apenas a URL de metadata do IdP.

### Changed

- Quadlets Traefik e Cloudflare alinhados ao estado real: Traefik lê `/opt/unione/traefik/traefik.yml` e `/opt/unione/traefik/dynamic`, publica apenas `127.0.0.1:8080:80`; Cloudflared roda em modo token, sem mounts de host.
- Cópia versionada da configuração dinâmica do Traefik sincronizada byte a byte com o arquivo em produção.
- Login sem logo, sem linha decorativa acima do card e sem termos de identidade upstream ou aviso AGPL; rodapé com os quatro ícones oficiais.

### Fixed

- Linha horizontal externa acima do card de login: o `<header>` vazio remanescente passou a ser removido do DOM e oculto por CSS.

### Notes

- Nenhum segredo, token, certificado, backup ou `pt/domain.md` foi versionado.
- Nenhum outro domínio, zona DNS ou túnel foi alterado.
