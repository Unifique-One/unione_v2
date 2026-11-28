# UNIFIQUE ONE deploy, cleanup e restore

Este diretório concentra os scripts de mudança de estado do ambiente local. Todos são idempotentes e restritos ao domínio `csphere.cloud`.

## Scripts existentes

| Caminho | Função |
| --- | --- |
| `stack/scripts/deploy.sh` | Cria rede, volumes e containers com `podman run --replace`. |
| `scripts/deploy-all.sh` | Implantação completa, inclui Tunnel e verificação dos hostnames. |
| `scripts/branding/apply-nextcloud-branding.sh` | Aplica tema, extensão, theming e cachebuster. |
| `scripts/apps/apply-office-sso.sh` | Configura editor e prepara o SSO/SAML. |

## Scripts deste diretório

| Caminho | Função |
| --- | --- |
| `dns.py` | Lista, conta, faz backup, remove e restaura somente as 20 CNAMEs UNIFIQUE ONE. |
| `cleanup.sh` | Remove os 8 containers e as 20 CNAMEs após confirmação explícita. |
| `restore.sh` | Restaura as CNAMEs e reaplica a implantação completa após confirmação explícita. |
| `verify.sh` | Valida o estado atual nos modos `clean` e `restored`. |

## Limpeza

A limpeza preserva volumes nomeados, rede, segredos, token do Tunnel, configurações e release remota. Antes de excluir, grava backups em `/opt/unione/backups/`.

```bash
bash /opt/unione/scripts/deploy/cleanup.sh --yes
```

A confirmação também pode vir do ambiente:

```bash
CONFIRM_UNIONE_CLEANUP=yes bash /opt/unione/scripts/deploy/cleanup.sh
```

Não use `podman rm -fv`. Isso apagaria os volumes com dados.

## Restauração

```bash
bash /opt/unione/scripts/deploy/restore.sh --yes
```

Para usar um backup específico:

```bash
bash /opt/unione/scripts/deploy/restore.sh --yes --source=/opt/unione/backups/dns-records-20261128T000000Z.json
```

O restore usa `dns-records-latest.json` por padrão. Se um hostname não estiver no backup, o ID do Tunnel em `/opt/unione/secrets/cloudflare.tunnel.id` é usado para montar o alvo canônico.

Após recriar os containers, IPs e o volume anônimo do TURN podem mudar. O `verify-release.sh` pode acusar essa diferença porque o manifesto `v1.0.0` é uma snapshot exata no tempo. A funcionalidade é validada pelos outros verificadores.

## Verificação

Estado limpo:

```bash
bash /opt/unione/scripts/deploy/verify.sh clean
```

Estado restaurado:

```bash
bash /opt/unione/scripts/deploy/verify.sh restored
```

## Segurança

- O token da Cloudflare é lido de `/opt/unione/secrets/cloudflare.token` e nunca é exibido.
- `dns.py` considera somente os 20 hostnames UNIFIQUE ONE e somente CNAMEs que apontam para `.cfargotunnel.com`.
- Registros inesperados com o mesmo nome são ignorados e sinalizados.
- Nenhum outro domínio, zona, túnel ou registro é alterado.
