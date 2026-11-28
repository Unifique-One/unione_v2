# UNIFIQUE ONE v1.0.0

Snapshot capturada em `2026-11-28T16:52:33+00:00` dos containers exatamente como estão em produção.
Domínio canônico: `csphere.cloud`. Rede Podman: `unione`. Valores de credenciais são exibidos como `<redacted>`.

## Containers

| Nome exato | Imagem | Digest | Restart | Aliases | Porta | Health |
| --- | --- | --- | --- | --- | --- | --- |
| `unione-cloudflared` | `docker.io/cloudflare/cloudflared:2025.11.1` | `sha256:89ee50efb1e9cb2ae30281a8a404fed95eb8f02f0a972617526f8c5b417acae2` | `unless-stopped` | `cloudflared` | `-` | - |
| `unione-collabora` | `docker.io/collabora/code:latest` | `sha256:a2f5d4e88addd46033d8440f7a13b82f7e6fe444bf8c6b5a3eadc789f0b5342b` | `unless-stopped` | `collabora` | `-` | healthy |
| `unione-coturn` | `docker.io/coturn/coturn:latest` | `sha256:ccdbc51e6f072130b0fc9eebda21f8d026d0a25581746c52557e887818011a3f` | `unless-stopped` | `turn` | `-` | - |
| `unione-nextcloud` | `docker.io/library/nextcloud:stable-apache` | `sha256:8aa4c77b39255e03788b3ea8c76b1a06a877d78d28f3f29fbc7287667f6407bf` | `unless-stopped` | `nextcloud` | `-` | - |
| `unione-postgres` | `docker.io/library/postgres:16-alpine` | `sha256:f2f98726820d0342055351c6e9d36e705f5bfffb3dd53ff556325114b08afb6d` | `unless-stopped` | `postgres` | `-` | - |
| `unione-redis` | `docker.io/library/redis:7-alpine` | `sha256:7f7d30b7fdd09467bac58198a1f166dd69789d348d4fe859cccb20e0cf287fbe` | `unless-stopped` | `redis` | `-` | - |
| `unione-status` | `docker.io/library/nginx:alpine` | `sha256:7fc0fb4af7bf006aeb31aea88069976060f8f0a0a86b667126742cc17f4e31ae` | `unless-stopped` | `status` | `-` | - |
| `unione-traefik` | `docker.io/library/traefik:v3.3` | `sha256:2cd5cc75530c8d07ae0587c743d23eb30cae2436d07017a5ff78498b1a43d09f` | `unless-stopped` | `traefik` | `80/tcp -> 8080` | - |

## Montagens

### `unione-collabora`

- `/opt/unione/stack/config/collabora/coolwsd.xml` → `/etc/coolwsd/coolwsd.xml` (ro,rprivate,rbind)
- `/opt/unione/stack/config/collabora/branding.css` → `/usr/share/coolwsd/browser/dist/branding.css` (ro,rprivate,rbind)
- `/opt/unione/stack/config/collabora/branding.js` → `/usr/share/coolwsd/browser/dist/branding.js` (ro,rprivate,rbind)
- `/opt/unione/stack/config/collabora/unione-symbol-dark.png` → `/usr/share/coolwsd/browser/dist/images/unione-symbol-dark.png` (ro,rprivate,rbind)
- `/opt/unione/stack/config/collabora/unione-symbol-light.png` → `/usr/share/coolwsd/browser/dist/images/unione-symbol-light.png` (ro,rprivate,rbind)

### `unione-coturn`

- `/opt/unione/stack/config/coturn.conf` → `/etc/coturn/turnserver.conf` (ro,rprivate,rbind)
- `anonymous` → `/var/lib/coturn` (rprivate,rw,nodev,exec,nosuid,rbind) (volume id `05773c9af06a06a06928f7987a080518bbb6fa7b5fab3a5e39a05997a508b010`)

### `unione-nextcloud`

- `/opt/unione/branding` → `/mnt/branding` (ro,rprivate,rbind)
- `unione-nextcloud` → `/var/www/html` (rprivate,nosuid,nodev,rbind)
- `/opt/unione/branding/nextcloud-apps/unifique_branding` → `/var/www/html/apps/unifique_branding` (ro,rprivate,rbind)
- `/opt/unione/branding/nextcloud-theme/unifique` → `/var/www/html/themes/unifique` (ro,rprivate,rbind)

### `unione-postgres`

- `unione-postgres` → `/var/lib/postgresql/data` (rprivate,nosuid,nodev,rbind)

### `unione-redis`

- `unione-redis` → `/data` (rprivate,nosuid,nodev,rbind)

### `unione-status`

- `/opt/unione/branding/integrations/services/status` → `/usr/share/nginx/html` (ro,rprivate,rbind)

### `unione-traefik`

- `/opt/unione/secrets/admin.htpasswd` → `/etc/traefik/admin.htpasswd` (ro,rprivate,rbind)
- `/opt/unione/traefik/dynamic` → `/etc/traefik/dynamic` (ro,rprivate,rbind)
- `/opt/unione/traefik/traefik.yml` → `/etc/traefik/traefik.yml` (ro,rprivate,rbind)

## Variáveis de runtime explícitas

### `unione-cloudflared`

- `TUNNEL_TOKEN=<redacted>`

### `unione-collabora`

- `domain=cloud\.csphere\.cloud|drive\.csphere\.cloud`
- `extra_params=--o:ssl.enable=false`

### `unione-nextcloud`

- `NEXTCLOUD_ADMIN_PASSWORD=<redacted>`
- `NEXTCLOUD_ADMIN_USER=admin`
- `NEXTCLOUD_TRUSTED_DOMAINS=cloud.csphere.cloud,drive.csphere.cloud,files.csphere.cloud,office.csphere.cloud,meet.csphere.cloud,calendar.csphere.cloud,contacts.csphere.cloud,forms.csphere.cloud,board.csphere.cloud,whiteboard.csphere.cloud,notes.csphere.cloud,tasks.csphere.cloud,projects.csphere.cloud,ai.csphere.cloud,id.csphere.cloud,auth.csphere.cloud,mail.csphere.cloud,status.csphere.cloud,admin.csphere.cloud,api.csphere.cloud`
- `POSTGRES_DB=unione`
- `POSTGRES_HOST=unione-postgres`
- `POSTGRES_PASSWORD=<redacted>`
- `POSTGRES_USER=unione`
- `REDIS_HOST=unione-redis`

### `unione-postgres`

- `NEXTCLOUD_ADMIN_PASSWORD=<redacted>`
- `NEXTCLOUD_ADMIN_USER=admin`
- `NEXTCLOUD_TRUSTED_DOMAINS=cloud.csphere.cloud,drive.csphere.cloud,files.csphere.cloud,office.csphere.cloud,meet.csphere.cloud,calendar.csphere.cloud,contacts.csphere.cloud,forms.csphere.cloud,board.csphere.cloud,whiteboard.csphere.cloud,notes.csphere.cloud,tasks.csphere.cloud,projects.csphere.cloud,ai.csphere.cloud,id.csphere.cloud,auth.csphere.cloud,mail.csphere.cloud,status.csphere.cloud,admin.csphere.cloud,api.csphere.cloud`
- `PHP_MEMORY_LIMIT=512M`
- `PHP_UPLOAD_LIMIT=512M`
- `POSTGRES_DB=unione`
- `POSTGRES_HOST=unione-postgres`
- `POSTGRES_PASSWORD=<redacted>`
- `POSTGRES_USER=unione`
- `REDIS_HOST=unione-redis`

## Arquivos de configuração versionados

| Função | Caminho no host | Repo | SHA-256 |
| --- | --- | --- | --- |
| Traefik static (live) | `/opt/unione/traefik/traefik.yml` | `traefik/traefik.yml` | `f5307fbb1e66ae07…` |
| Traefik dynamic (live) | `/opt/unione/traefik/dynamic/services.yml` | `traefik/dynamic/services.yml` | `b582752a1fe7a49f…` |
| Traefik static (quadlet copy) | `/opt/unione/traefik/traefik.yml` | `stack/traefik.yml` | `f5307fbb1e66ae07…` |
| Traefik dynamic (quadlet copy) | `/opt/unione/traefik/dynamic/services.yml` | `stack/services.yml` | `b582752a1fe7a49f…` |
| Collabora coolwsd.xml | `/opt/unione/stack/config/collabora/coolwsd.xml` | `stack/config/collabora/coolwsd.xml` | `19502f256dbea154…` |
| Collabora branding.js | `/opt/unione/stack/config/collabora/branding.js` | `stack/config/collabora/branding.js` | `76b5be1d55003658…` |
| Collabora branding.css | `/opt/unione/stack/config/collabora/branding.css` | `stack/config/collabora/branding.css` | `9066ffcf3cf2dc84…` |
| Collabora light logo | `/opt/unione/stack/config/collabora/unione-symbol-light.png` | `stack/config/collabora/unione-symbol-light.png` | `919c15e8f40ae458…` |
| Collabora dark logo | `/opt/unione/stack/config/collabora/unione-symbol-dark.png` | `stack/config/collabora/unione-symbol-dark.png` | `1319a536b5ec5f8c…` |
| Guest CSS | `/opt/unione/branding/nextcloud-theme/unifique/core/css/guest.css` | `branding/nextcloud-theme/unifique/core/css/guest.css` | `dae78fbf35e5ee03…` |
| Server CSS | `/opt/unione/branding/nextcloud-theme/unifique/core/css/server.css` | `branding/nextcloud-theme/unifique/core/css/server.css` | `818414226704706f…` |
| Guest footer | `/opt/unione/branding/nextcloud-theme/unifique/defaults.php` | `branding/nextcloud-theme/unifique/defaults.php` | `a1b89ab97ccc4c84…` |
| Branding JS | `/opt/unione/branding/nextcloud-apps/unifique_branding/js/branding.js` | `branding/nextcloud-apps/unifique_branding/js/branding.js` | `a38924fee55a06d2…` |
| Status page | `/opt/unione/branding/integrations/services/status/index.html` | `branding/integrations/services/status/index.html` | `157ebcf6376946b4…` |

## Estado funcional

- `verify-nextcloud.sh`, `verify-office.sh`, `verify-stack.sh`, `verify-dns.sh` e `verify-release.sh`: PASS.
- `richdocuments` 11.1.3 ativo; `user_saml` 8.5.0 instalado e desativado até o metadata do IdP.
- Login sem logo, sem linha acima do card, sem `Nextcloud`/AGPL e com os quatro ícones oficiais no rodapé.
- Sem Ollama; `ai.csphere.cloud` serve apenas o Assistant do Nextcloud.

## Pendências explícitas

- SSO/SAML: aguardando a URL de metadata do IdP para preencher `entityID`, SSO e certificado.
- Webmail: aguardando credenciais IMAP/SMTP de `mail.csphere.cloud`.
