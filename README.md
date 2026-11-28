# UNIFIQUE ONE

Plataforma de colaboração da Unifique, publicada em `csphere.cloud`.

A identidade canônica do produto é **UNIFIQUE ONE**. A interface usa os ativos oficiais da Unifique, o tipo Plus Jakarta Sans e a paleta aprovada: `#212492`, `#F5EC5A` e `#1067CE`. Nenhum termo de produto upstream aparece no conteúdo visível da aplicação.

## Visão geral

Fluxo de entrada: Cloudflare Tunnel -> `unione-cloudflared` -> `unione-traefik` -> serviços na rede Podman `unione`.

- Domínio canônico: `csphere.cloud`. Portal principal: `cloud.csphere.cloud`.
- O Tunnel aponta para `http://traefik:80` na rede interna. Nenhuma porta 80 ou 443 é publicada diretamente na VM.
- `unione-traefik` publica apenas `127.0.0.1:8080` para validação local. Dashboard e API do proxy não são expostos.
- Ollama não faz parte do stack. `ai.csphere.cloud` entrega somente a interface do Assistant.
- O proxy reverso é Traefik. Nenhum outro domínio, zona DNS ou túnel é alterado por este repositório.

## Release atual

**v1.0.0** é a primeira release versionada do stack completo.

- Snapshot exata dos containers: `releases/v1.0.0/containers.json`
- Notas da release: `releases/v1.0.0/RELEASE_NOTES.md`
- Histórico: `CHANGELOG.md`
- Commit: `d00cedc`
- Tag: `v1.0.0`
- Release publicada: https://github.com/Unifique-One/unione_v2/releases/tag/v1.0.0
- Pacote distribuído: `unione-v1.0.0-stack.zip`

Para confirmar que a produção continua idêntica ao manifesto publicado:

```bash
bash /opt/unione/scripts/verify-release.sh
```

### Containers versionados

| Nome exato | Função | Alias na rede |
| --- | --- | --- |
| `unione-postgres` | Banco de dados | `postgres` |
| `unione-redis` | Cache e filas | `redis` |
| `unione-nextcloud` | Aplicação UNIFIQUE ONE | `nextcloud` |
| `unione-collabora` | Editor de documentos | `collabora` |
| `unione-coturn` | Servidor TURN | `turn` |
| `unione-status` | Página de status | `status` |
| `unione-traefik` | Proxy reverso | `traefik` |
| `unione-cloudflared` | Conector do Tunnel | `cloudflared` |

O manifesto registra nomes, imagens, digests, restart policy, aliases, IPs, portas, mounts, comandos, variáveis explícitas com segredos redactados e hashes dos arquivos de configuração.

## Hostnames em `csphere.cloud`

| Host | Acesso |
| --- | --- |
| `cloud.csphere.cloud` | Aplicação completa, host canônico |
| `drive.csphere.cloud` | Arquivos |
| `files.csphere.cloud` | Arquivos |
| `office.csphere.cloud` | Collabora, protocolo WOPI |
| `meet.csphere.cloud` | Conversas |
| `calendar.csphere.cloud` | Agenda |
| `contacts.csphere.cloud` | Contatos |
| `forms.csphere.cloud` | Formulários |
| `board.csphere.cloud` | Quadros |
| `whiteboard.csphere.cloud` | Lousa branca |
| `notes.csphere.cloud` | Notas |
| `tasks.csphere.cloud` | Tarefas |
| `projects.csphere.cloud` | Quadros, visão de projetos |
| `ai.csphere.cloud` | Assistant, sem backend de IA local |
| `id.csphere.cloud` | Login e identidade |
| `auth.csphere.cloud` | Login e identidade |
| `mail.csphere.cloud` | Webmail, aguardando credenciais IMAP e SMTP |
| `api.csphere.cloud` | OCS, WebDAV, CalDAV e CardDAV |
| `admin.csphere.cloud` | Administração, protegida por basic auth |
| `status.csphere.cloud` | Página de status |

## Instalação e operação

Use os arquivos versionados em `stack/` e `scripts/`. Os quadlets ficam em `stack/*.container` e `stack/apps/*.container`. A alternativa direta é `stack/scripts/deploy.sh`. O script completo de implantação é `scripts/deploy-all.sh`.

Os scripts de limpeza, restauração, DNS e verificação de estado estão versionados em `scripts/deploy/` e documentados em `scripts/deploy/README.md`.

```bash
bash /opt/unione/scripts/deploy-all.sh
bash /opt/unione/scripts/verify-stack.sh
```

### Segredos locais

Os arquivos abaixo são necessários no host e nunca entram no repositório:

- `/etc/unione/cloudflared/tunnel.env`, contendo `TUNNEL_TOKEN`, modo `0600`.
- `/opt/unione/secrets/admin.htpasswd`, usado pelo basic auth do host administrativo.
- `/opt/unione/stack/env/nextcloud.env`, modo `0600`.
- `/opt/unione/stack/env/coturn.env`, modo `0600`.

O conector do Tunnel roda em modo token, com o comando `tunnel --no-autoupdate run`, e não monta arquivos de host.

### Quadlets

```bash
sudo cp /opt/unione/stack/unione.network /etc/containers/systemd/
sudo cp /opt/unione/stack/*.container /etc/containers/systemd/
sudo cp /opt/unione/stack/apps/*.container /etc/containers/systemd/
sudo systemctl daemon-reload
sudo systemctl enable --now unione-network.service
sudo systemctl enable --now traefik.service cloudflared.service
```

Use os nomes dos containers `unione-*` em comandos `podman`. As unidades systemd são geradas a partir dos nomes dos arquivos.

## Rede e proxy

`stack/unione.network` cria a rede compartilhada `unione`. O alias `traefik` é obrigatório porque o ingress do Tunnel aponta para `http://traefik:80`. A configuração dinâmica em `/opt/unione/traefik/dynamic/services.yml` possui cópia byte a byte em `stack/services.yml`.

A aplicação atrás do proxy usa `overwriteprotocol=https` e `overwritehost=cloud.csphere.cloud`. A lista de domínios confiáveis inclui os 20 hostnames da tabela anterior.

## Integrações

### Editor de documentos

O app `richdocuments` 11.1.3 está ativo e integrado ao Collabora:

- Servidor interno para o editor: `http://collabora:9980`
- Navegador para o editor: `https://office.csphere.cloud`
- Callback WOPI: `https://cloud.csphere.cloud`
- Discovery: `/hosting/discovery` responde normalmente

O branding do editor é aplicado por montagens read-only. O nome exibido é UNIFIQUE ONE, o destino do logo e da ajuda é `https://unifique.com.br`, e os símbolos transparentes são os mesmos do tema. Os créditos legais do editor são preservados.

### SSO e SAML

O app `user_saml` 8.5.0 está instalado e desativado. Ele será habilitado quando a URL de metadata do IdP for fornecida. O entity ID do provedor de serviços será `https://id.csphere.cloud/apps/user_saml/saml/metadata`, com `auth.csphere.cloud` como alias.

```bash
SAML_METADATA_URL=https://seu-idp/metadata.xml \
  bash /opt/unione/scripts/apps/apply-office-sso.sh
```

### E-mail

A interface de webmail está disponível em `mail.csphere.cloud`. A ativação completa depende das credenciais IMAP e SMTP de `mail.csphere.cloud`.

## Identidade visual

O tema e a extensão de branding são montados read-only em `/var/www/html/themes/unifique` e `/var/www/html/apps/unifique_branding`. Nenhum arquivo do core é editado.

- Nome do produto: UNIFIQUE ONE.
- Logos oficiais transparentes, com variantes clara e escura conforme o fundo.
- Rodapé do login com quatro ícones oficiais: WhatsApp, Telegram, E-mail e Área do Cliente.
- Links externos gerais apontam para `https://unifique.com.br`, com exceções explícitas para WhatsApp, Telegram, e-mail e `https://servicos.unifique.com.br/`.
- Temas claro e escuro com contraste validado. Fundo azul usa texto branco e fundo claro usa texto escuro.
- Página de login sem logo acima do card, sem linha decorativa e sem descrição comercial.

## Segurança

- Nenhum segredo, token, certificado, backup ou arquivo `pt/domain.md` é versionado.
- PostgreSQL, Redis, socket do Podman e SSH nunca são publicados no Tunnel.
- Versionamentos futuros devem registrar digests das imagens e revisar atualizações deliberadamente.
- WAF, Access e autenticação das aplicações são configurados fora deste repositório.
- O host administrativo é protegido por basic auth no Traefik.
- Testes de login, upload, download, WebSocket e bloqueio administrativo fazem parte da validação operacional.

## Verificação

```bash
bash /opt/unione/scripts/verify-release.sh
bash /opt/unione/scripts/branding/verify-nextcloud.sh
bash /opt/unione/scripts/apps/verify-office.sh
bash /opt/unione/scripts/verify-stack.sh
bash /opt/unione/scripts/verify-dns.sh
```

Estado atual de todas as verificações: zero falhas. Os 20 CNAMEs em `csphere.cloud` estão confirmados e proxied.

## Versionamento

Repositório: https://github.com/Unifique-One/unione_v2.git

Identidade autorizada para commits: `rsdenck <piptr@protonmail.com>`.

Quando `gh auth status` não estiver autenticado, o push é feito com `GH_TOKEN` lido de `/root/.bashrc` em uma URL HTTPS temporária. O token nunca é gravado no repositório. Somente containers com o padrão `unione-*` são versionados.

A publicação de uma release segue a sequência:

```bash
python3 scripts/release/container_release.py generate --version 1.0.0
bash scripts/verify-release.sh
git tag -a v1.0.0 -m "UNIFIQUE ONE v1.0.0"
git push origin main --follow-tags
```

## Pendências externas

- SSO/SAML: URL de metadata do IdP.
- Webmail: credenciais IMAP e SMTP de `mail.csphere.cloud`.

Nenhuma dessas pendências altera a release v1.0.0 nem o estado exato dos containers publicado no manifesto.
