# 🎒 ARA 774 — Imagens Mínimas

![demo](assets/demo.gif)

![logo](assets/logo.svg)

**Containers enxutos: só entra na mochila o que a viagem pede.**

O ARA 774 planeja a imagem de container mais leve que a sua aplicação realmente
precisa. Ele conhece um catálogo de bases (scratch, distroless, alpine,
debian-slim, debian, ubuntu — tamanhos **aproximados e rotulados**, pois variam
por versão e arquitetura), descarta o que é ferramenta de build, troca pacotes
`-dev` pela versão só-runtime, calcula tamanho e superfície de ataque
antes/depois, dá uma nota de enxutez e escreve o Dockerfile enxuto multi-stage.
Tudo local e privado: só biblioteca padrão do Python, sem rede externa, sem
telemetria — o servidor escuta apenas em `127.0.0.1:7740`.

![print da interface](assets/print.png)

## O que ele faz

- **Escolhe a base mínima compatível** a partir dos requisitos reais:
  binário estático, precisa de shell, precisa de gerenciador de pacotes,
  certificados TLS, libc exigida (musl × glibc) e runtime empacotado.
  Cada base recusada vem com o motivo ("sem shell", "libc musl ≠ glibc"…).
- **Descarta pacotes desnecessários** (git, curl, vim, compilador…) — ficam no
  builder do multi-stage, não na imagem de produção.
- **Substitui pacotes pesados** pela alternativa leve (`libpq-dev` → `libpq5`).
- **Calcula antes/depois**: tamanho total, redução em MB e %, e superfície de
  ataque (nº de pacotes + shell + gerenciador) como índice comparável.
- **Nota de enxutez 0–100** e **Dockerfile enxuto** pronto: multi-stage,
  `--no-install-recommends`/`apk --no-cache`, limpeza das listas do apt,
  certificados copiados quando a base não os traz e `USER` não-root.
- **Interface mochila de trilha ultraleve**: a mochila com a etiqueta da base,
  a balança antes/depois e as pedras pesadas descartadas ao lado, riscadas.

## Demo (saída real)

```text
$ ./bin/ara774 demo
🎒 ARA 774 — Imagens Mínimas · api-pedidos (go)
Base: ubuntu (78.1 MB aprox.) → scratch (vazia) [scratch] (0.0 MB aprox.)
Tamanho: 230.5 MB → 18.2 MB  (−212.2 MB, −92.1%)
Superfície: índice 137 → 0 (pacotes 117 → 0, shell não, gerenciador nenhum)
Nota de enxutez: 96/100

🪨 Ficou na trilha (descartado):
  - python3 (60.0 MB) — não é necessário em runtime (fica no builder)
  - git (45.0 MB) — não é necessário em runtime (fica no builder)
  - curl (12.0 MB) — não é necessário em runtime (fica no builder)
  - bash (8.0 MB) — não é necessário em runtime (fica no builder)
  - openssl (6.0 MB) — não é necessário em runtime (fica no builder)
  - tzdata (3.0 MB) — não é necessário em runtime (fica no builder)
  - ca-certificates (0.4 MB) — certificados já vêm na base ou são copiados do builder

Dockerfile enxuto:
# syntax=docker/dockerfile:1
# --- builder: compila/instala tudo, nada daqui vai inteiro para produção ---
FROM debian:bookworm-slim AS builder
WORKDIR /build
# (build da app api-pedidos em go; ferramentas e headers ficam aqui)
COPY . .

# --- produção: só o essencial ---
FROM scratch
COPY --from=builder /etc/ssl/certs/ca-certificates.crt /etc/ssl/certs/
COPY --from=builder /build/api-pedidos /usr/local/bin/api-pedidos
USER 65534:65534
ENTRYPOINT ["/usr/local/bin/api-pedidos"]
```

![gráfico de pesos](assets/grafico.svg)

## Como rodar

Requer Python 3.10+. Sem dependências.

```bash
./bin/ara774 demo                          # plano de exemplo determinístico
./bin/ara774 planejar exemplo/imagem.json  # planeja a partir do seu JSON
./bin/ara774 planejar --json imagem.json   # relatório em JSON
./bin/ara774 grafico assets/grafico.svg    # gráfico SVG de pesos
./bin/ara774 serve                         # interface em http://127.0.0.1:7740
./bin/ara774 --version
```

### Formato de entrada

```json
{
  "nome": "loja-api", "linguagem": "python", "binario_estatico": false,
  "runtime_empacotado": false, "precisa_shell": false, "precisa_certs": true,
  "precisa_gerenciador": false, "libc": "glibc", "tamanho_app_mb": 85.0,
  "base_atual": "debian",
  "pacotes": [
    {"nome": "gcc", "tamanho_mb": 90.0, "necessario": false},
    {"nome": "libpq-dev", "tamanho_mb": 20.0, "necessario": true,
     "alternativa": {"nome": "libpq5", "tamanho_mb": 2.0}}
  ]
}
```

`base_atual` aceita `scratch`, `distroless`, `alpine`, `debian-slim`, `debian`
ou `ubuntu` (ou informe `tamanho_atual_mb`). No exemplo acima o plano troca
debian (117 MB) por debian-slim, descarta gcc/curl/vim, troca `libpq-dev` por
`libpq5` e cai de 359.4 MB para 162.1 MB (−54.9%).

## API JSON (só localhost)

| Rota | Descrição |
|---|---|
| `GET /api/health` | `{"ok": true, "agente": "ara774", "porta": 7740}` |
| `GET /api/demo` | plano determinístico de exemplo |
| `POST /api/planejar` | corpo = JSON de entrada; devolve o plano completo |

## Testes

```bash
make check   # 18 testes (núcleo, demo/gráfico determinísticos, servidor) + diff do gráfico
```

## Privacidade

Local e privado por desenho: nenhum dado sai da máquina, sem CDN, sem
telemetria, servidor somente em `127.0.0.1:7740`. Os tamanhos das bases são
aproximações de referência para planejar — confira o tamanho final com
`docker images` depois do build.

## Licença

MIT © 2026 allyxzs — veja [LICENSE](LICENSE).
