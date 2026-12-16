"""Núcleo do ARA 774 — Imagens Mínimas.

Escolhe a base de container mais enxuta compatível com a aplicação,
descarta/substitui pacotes e calcula tamanho e superfície antes/depois.
Tamanhos das bases são aproximações rotuladas (variam por versão/arquitetura).
"""
import copy

CERTS_COPIA_MB = 0.25  # ca-certificates copiado do builder (aprox.)

# Catálogo de bases. tamanho_mb e pacotes_base são aproximações de referência.
BASES = [
    {"id": "scratch", "nome": "scratch (vazia)", "imagem": "scratch",
     "tamanho_mb": 0.0, "shell": False, "gerenciador": None, "libc": "nenhuma",
     "certs": False, "pacotes_base": 0,
     "descricao": "Imagem vazia: só o que você copiar. Exige binário estático."},
    {"id": "distroless", "nome": "distroless/base", "imagem": "gcr.io/distroless/base-debian12:nonroot",
     "tamanho_mb": 22.0, "shell": False, "gerenciador": None, "libc": "glibc",
     "certs": True, "pacotes_base": 12,
     "descricao": "glibc + certs + tzdata, sem shell nem gerenciador de pacotes."},
    {"id": "alpine", "nome": "alpine", "imagem": "alpine:3.20",
     "tamanho_mb": 3.6, "shell": True, "gerenciador": "apk", "libc": "musl",
     "certs": False, "pacotes_base": 14,
     "descricao": "Musl libc e BusyBox: minúscula, mas wheels/binários glibc não rodam."},
    {"id": "debian-slim", "nome": "debian slim", "imagem": "debian:bookworm-slim",
     "tamanho_mb": 74.8, "shell": True, "gerenciador": "apt", "libc": "glibc",
     "certs": False, "pacotes_base": 90,
     "descricao": "Debian enxuto com glibc e apt; sem docs/locales pesados."},
    {"id": "ubuntu", "nome": "ubuntu", "imagem": "ubuntu:24.04",
     "tamanho_mb": 78.1, "shell": True, "gerenciador": "apt", "libc": "glibc",
     "certs": True, "pacotes_base": 110,
     "descricao": "Ubuntu completo: confortável para depurar, pesado para produção."},
    {"id": "debian", "nome": "debian (completa)", "imagem": "debian:bookworm",
     "tamanho_mb": 117.0, "shell": True, "gerenciador": "apt", "libc": "glibc",
     "certs": True, "pacotes_base": 140,
     "descricao": "Debian cheio, com ferramentas e docs que produção não usa."},
]
BASE_POR_ID = {b["id"]: b for b in BASES}


def _num(valor, campo):
    try:
        v = float(valor)
    except (TypeError, ValueError):
        raise ValueError(f"{campo} deve ser número")
    if v < 0:
        raise ValueError(f"{campo} não pode ser negativo")
    return v


def normalizar(entrada):
    if not isinstance(entrada, dict):
        raise ValueError("entrada deve ser um objeto JSON")
    pacotes = entrada.get("pacotes", [])
    if not isinstance(pacotes, list):
        raise ValueError("pacotes deve ser uma lista")
    norm = []
    for p in pacotes:
        if not isinstance(p, dict) or not str(p.get("nome", "")).strip():
            raise ValueError("cada pacote precisa de nome")
        alt = p.get("alternativa")
        alt_nome = alt_mb = None
        if isinstance(alt, dict):
            alt_nome = str(alt.get("nome", "")).strip() or None
            if alt.get("tamanho_mb") is not None:
                alt_mb = _num(alt["tamanho_mb"], "alternativa.tamanho_mb")
        elif isinstance(alt, str) and alt.strip():
            alt_nome = alt.strip()
            if p.get("alternativa_mb") is not None:
                alt_mb = _num(p["alternativa_mb"], "alternativa_mb")
        norm.append({
            "nome": str(p["nome"]).strip(),
            "tamanho_mb": _num(p.get("tamanho_mb", 0), "tamanho_mb"),
            "necessario": bool(p.get("necessario", True)),
            "alternativa": alt_nome,
            "alternativa_mb": alt_mb,
        })
    base_atual = str(entrada.get("base_atual", "debian")).strip().lower()
    if base_atual not in BASE_POR_ID and entrada.get("tamanho_atual_mb") is None:
        raise ValueError(f"base_atual desconhecida: {base_atual} (use {sorted(BASE_POR_ID)} ou tamanho_atual_mb)")
    libc = str(entrada.get("libc", "qualquer")).strip().lower()
    if libc not in ("musl", "glibc", "qualquer", "nenhuma"):
        raise ValueError("libc deve ser musl, glibc, qualquer ou nenhuma")
    return {
        "nome": str(entrada.get("nome", "minha-app")).strip() or "minha-app",
        "linguagem": str(entrada.get("linguagem", "go")).strip().lower() or "go",
        "binario_estatico": bool(entrada.get("binario_estatico", False)),
        "runtime_empacotado": bool(entrada.get("runtime_empacotado", False)),
        "precisa_shell": bool(entrada.get("precisa_shell", False)),
        "precisa_certs": bool(entrada.get("precisa_certs", False)),
        "precisa_gerenciador": bool(entrada.get("precisa_gerenciador", False)),
        "libc": libc,
        "tamanho_app_mb": _num(entrada.get("tamanho_app_mb", 10), "tamanho_app_mb"),
        "base_atual": base_atual,
        "tamanho_atual_mb": (_num(entrada["tamanho_atual_mb"], "tamanho_atual_mb")
                              if entrada.get("tamanho_atual_mb") is not None else None),
        "pacotes": norm,
    }


def motivos_incompativel(base, e):
    """Lista de motivos pelos quais a base não serve (vazia = compatível)."""
    motivos = []
    if e["precisa_shell"] and not base["shell"]:
        motivos.append("sem shell (a app/depuração precisa de shell)")
    if e["precisa_gerenciador"] and not base["gerenciador"]:
        motivos.append("sem gerenciador de pacotes")
    if base["id"] == "scratch" and not e["binario_estatico"]:
        motivos.append("scratch exige binário estático (sem libc nem runtime)")
    if base["id"] == "distroless" and not (e["binario_estatico"] or e["runtime_empacotado"]):
        motivos.append("distroless não traz runtime da linguagem (empacote o runtime ou use binário)")
    if not e["binario_estatico"] and e["libc"] in ("musl", "glibc") and base["libc"] not in (e["libc"],):
        motivos.append(f"libc {base['libc']} ≠ exigida ({e['libc']})")
    return motivos


def _superficie(base, n_pacotes):
    """Índice de superfície de ataque: pacotes + shell + gerenciador."""
    return {
        "pacotes": base["pacotes_base"] + n_pacotes,
        "shell": base["shell"],
        "gerenciador": base["gerenciador"],
        "indice": base["pacotes_base"] + n_pacotes + (10 if base["shell"] else 0)
                  + (10 if base["gerenciador"] else 0),
    }


def planejar(entrada):
    e = normalizar(entrada)
    avaliadas = []
    for b in BASES:
        motivos = motivos_incompativel(b, e)
        avaliadas.append({**b, "compativel": not motivos, "motivos": motivos})
    compativeis = [b for b in avaliadas if b["compativel"]]
    if not compativeis:  # não deve acontecer: debian/ubuntu cobrem quase tudo
        raise ValueError("nenhuma base do catálogo é compatível com os requisitos")
    escolhida = min(compativeis, key=lambda b: (b["tamanho_mb"], b["pacotes_base"]))

    mantidos, descartados, substituidos = [], [], []
    for p in e["pacotes"]:
        if not p["necessario"]:
            descartados.append({**p, "motivo": "não é necessário em runtime (fica no builder)",
                                "economia_mb": round(p["tamanho_mb"], 2)})
        elif p["nome"] in ("ca-certificates", "ca-certificates-bundle") and (escolhida["certs"] or e["precisa_certs"]):
            descartados.append({**p, "motivo": "certificados já vêm na base ou são copiados do builder",
                                "economia_mb": round(p["tamanho_mb"], 2)})
        elif p["alternativa"] and p["alternativa_mb"] is not None and p["alternativa_mb"] < p["tamanho_mb"]:
            substituidos.append({**p, "motivo": f"trocar por {p['alternativa']} (só runtime, sem headers/build)",
                                 "economia_mb": round(p["tamanho_mb"] - p["alternativa_mb"], 2)})
            mantidos.append({"nome": p["alternativa"], "tamanho_mb": p["alternativa_mb"],
                             "necessario": True, "alternativa": None, "alternativa_mb": None,
                             "via": f"substitui {p['nome']}"})
        else:
            mantidos.append({**p, "via": "mantido"})

    certs_extra = CERTS_COPIA_MB if (e["precisa_certs"] and not escolhida["certs"]
                                     and not any(m["nome"].startswith("ca-certificates") for m in mantidos)) else 0.0
    # Em alpine/debian-slim os certs entram como pacote; em scratch, cópia do builder.
    if certs_extra and escolhida["gerenciador"]:
        mantidos.append({"nome": "ca-certificates", "tamanho_mb": certs_extra, "necessario": True,
                         "alternativa": None, "alternativa_mb": None, "via": "certificados TLS"})
        certs_extra = 0.0

    base_atual = BASE_POR_ID.get(e["base_atual"])
    tamanho_base_atual = e["tamanho_atual_mb"] if e["tamanho_atual_mb"] is not None else base_atual["tamanho_mb"]
    antes = tamanho_base_atual + e["tamanho_app_mb"] + sum(p["tamanho_mb"] for p in e["pacotes"])
    depois = escolhida["tamanho_mb"] + e["tamanho_app_mb"] + sum(m["tamanho_mb"] for m in mantidos) + certs_extra
    reducao = antes - depois
    reducao_pct = (100 * reducao / antes) if antes > 0 else 0.0

    sup_antes = _superficie(base_atual or {"pacotes_base": 100, "shell": True, "gerenciador": "apt"},
                            len(e["pacotes"]))
    sup_depois = _superficie(escolhida, len(mantidos))

    nota = round(min(100.0,
                     max(0.0, reducao_pct) * 0.55
                     + (15 if not escolhida["shell"] else 0)
                     + (15 if not escolhida["gerenciador"] else 0)
                     + (15 if len(mantidos) <= 2 else 8 if len(mantidos) <= 5 else 0)))

    avisos = []
    if escolhida["id"] == "alpine":
        avisos.append("Alpine usa musl: confira wheels/binários nativos (muitos são glibc).")
    if not escolhida["shell"]:
        avisos.append("Sem shell não há `docker exec sh`: depure com logs e imagem :debug separada.")
    if certs_extra:
        avisos.append("Certificados TLS copiados do builder (ca-certificates.crt).")
    if mantidos and not escolhida["gerenciador"]:
        avisos.append("Base sem gerenciador: pacotes mantidos entram copiados do builder (multi-stage).")
    avisos.append("Fixe a base por digest (imagem@sha256:...) para builds reproduzíveis.")
    avisos.append("Rode como usuário não-root (USER 65534 ou nonroot).")

    return {
        "nome": e["nome"], "linguagem": e["linguagem"],
        "requisitos": {k: e[k] for k in ("binario_estatico", "runtime_empacotado", "precisa_shell",
                                         "precisa_certs", "precisa_gerenciador", "libc")},
        "base_atual": {"id": e["base_atual"], "tamanho_mb": round(tamanho_base_atual, 2)},
        "base_escolhida": {k: escolhida[k] for k in ("id", "nome", "imagem", "tamanho_mb", "shell",
                                                     "gerenciador", "libc", "certs", "descricao")},
        "bases_avaliadas": avaliadas,
        "tamanho_app_mb": e["tamanho_app_mb"],
        "mantidos": mantidos, "descartados": descartados, "substituidos": substituidos,
        "certs_copia_mb": certs_extra,
        "tamanho_antes_mb": round(antes, 2), "tamanho_depois_mb": round(depois, 2),
        "reducao_mb": round(reducao, 2), "reducao_pct": round(reducao_pct, 1),
        "superficie_antes": sup_antes, "superficie_depois": sup_depois,
        "nota_enxutez": nota,
        "dockerfile": _dockerfile(e, escolhida, mantidos, certs_extra),
        "avisos": avisos,
        "nota_tamanhos": "Tamanhos de base são aproximações de referência (variam por versão/arquitetura).",
    }


def _dockerfile(e, base, mantidos, certs_extra):
    linhas = ["# syntax=docker/dockerfile:1",
              "# --- builder: compila/instala tudo, nada daqui vai inteiro para produção ---",
              f"FROM {base['imagem'] if base['gerenciador'] else 'debian:bookworm-slim'} AS builder",
              "WORKDIR /build",
              f"# (build da app {e['nome']} em {e['linguagem']}; ferramentas e headers ficam aqui)",
              "COPY . .",
              "",
              "# --- produção: só o essencial ---",
              f"FROM {base['imagem']}"]
    nomes = [m["nome"] for m in mantidos]
    if nomes and base["gerenciador"] == "apk":
        linhas.append(f"RUN apk add --no-cache {' '.join(nomes)}")
    elif nomes and base["gerenciador"] == "apt":
        linhas.append("RUN apt-get update && apt-get install -y --no-install-recommends "
                      + " ".join(nomes) + " && rm -rf /var/lib/apt/lists/*")
    elif nomes:
        for n in nomes:
            linhas.append(f"# {n}: copiar do builder (base sem gerenciador)")
    if certs_extra:
        linhas.append("COPY --from=builder /etc/ssl/certs/ca-certificates.crt /etc/ssl/certs/")
    linhas += [f"COPY --from=builder /build/{e['nome']} /usr/local/bin/{e['nome']}",
               "USER 65534:65534",
               f'ENTRYPOINT ["/usr/local/bin/{e["nome"]}"]']
    return "\n".join(linhas)


DEMO_ENTRADA = {
    "nome": "api-pedidos", "linguagem": "go", "binario_estatico": True,
    "precisa_shell": False, "precisa_certs": True, "precisa_gerenciador": False,
    "libc": "nenhuma", "tamanho_app_mb": 18.0, "base_atual": "ubuntu",
    "pacotes": [
        {"nome": "python3", "tamanho_mb": 60.0, "necessario": False},
        {"nome": "git", "tamanho_mb": 45.0, "necessario": False},
        {"nome": "curl", "tamanho_mb": 12.0, "necessario": False},
        {"nome": "bash", "tamanho_mb": 8.0, "necessario": False},
        {"nome": "openssl", "tamanho_mb": 6.0, "necessario": False},
        {"nome": "tzdata", "tamanho_mb": 3.0, "necessario": False},
        {"nome": "ca-certificates", "tamanho_mb": 0.4, "necessario": True},
    ],
}


def relatorio_demo():
    return planejar(copy.deepcopy(DEMO_ENTRADA))


def resumo_texto(r):
    linhas = [f"🎒 ARA 774 — Imagens Mínimas · {r['nome']} ({r['linguagem']})",
              f"Base: {r['base_atual']['id']} ({r['base_atual']['tamanho_mb']:.1f} MB aprox.)"
              f" → {r['base_escolhida']['nome']} [{r['base_escolhida']['imagem']}]"
              f" ({r['base_escolhida']['tamanho_mb']:.1f} MB aprox.)",
              f"Tamanho: {r['tamanho_antes_mb']:.1f} MB → {r['tamanho_depois_mb']:.1f} MB"
              f"  (−{r['reducao_mb']:.1f} MB, −{r['reducao_pct']:.1f}%)",
              f"Superfície: índice {r['superficie_antes']['indice']} → {r['superficie_depois']['indice']}"
              f" (pacotes {r['superficie_antes']['pacotes']} → {r['superficie_depois']['pacotes']},"
              f" shell {'sim' if r['superficie_depois']['shell'] else 'não'},"
              f" gerenciador {r['superficie_depois']['gerenciador'] or 'nenhum'})",
              f"Nota de enxutez: {r['nota_enxutez']}/100", ""]
    if r["descartados"]:
        linhas.append("🪨 Ficou na trilha (descartado):")
        for d in r["descartados"]:
            linhas.append(f"  - {d['nome']} ({d['tamanho_mb']:.1f} MB) — {d['motivo']}")
    if r["substituidos"]:
        linhas.append("🔁 Trocado por versão leve:")
        for s in r["substituidos"]:
            linhas.append(f"  - {s['nome']} → {s['alternativa']} (−{s['economia_mb']:.1f} MB)")
    if r["mantidos"]:
        linhas.append("🎒 Na mochila (mantido): " + ", ".join(
            f"{m['nome']} ({m['tamanho_mb']:.1f} MB)" for m in r["mantidos"]))
    linhas += ["", "Dockerfile enxuto:", r["dockerfile"], "", "Avisos:"]
    linhas += [f"  • {a}" for a in r["avisos"]]
    linhas.append(r["nota_tamanhos"])
    return "\n".join(linhas) + "\n"


def grafico_svg():
    """Barras determinísticas: bases do catálogo + antes/depois da demo."""
    r = relatorio_demo()
    barras = [(b["nome"], b["tamanho_mb"], "#8a7a5c") for b in sorted(BASES, key=lambda b: b["tamanho_mb"])]
    barras += [("demo: antes", r["tamanho_antes_mb"], "#b3402a"),
               ("demo: depois", r["tamanho_depois_mb"], "#3f7a3a")]
    maximo = max(v for _, v, _ in barras) or 1
    largura, altura, x0, area = 880, 90 + 44 * len(barras), 190, 600
    partes = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{largura}" height="{altura}" '
              f'viewBox="0 0 {largura} {altura}" font-family="DejaVu Sans, sans-serif">',
              f'<rect width="{largura}" height="{altura}" fill="#f4ecd9"/>',
              '<text x="24" y="36" font-size="21" font-weight="bold" fill="#3a2e1c">'
              'ARA 774 — peso das bases e da demo (MB, aprox.)</text>']
    for i, (nome, valor, cor) in enumerate(barras):
        y = 60 + 44 * i
        w = max(2, round(area * valor / maximo))
        partes.append(f'<text x="{x0 - 10}" y="{y + 17}" font-size="14" text-anchor="end" fill="#3a2e1c">{nome}</text>')
        partes.append(f'<rect x="{x0}" y="{y}" width="{w}" height="24" rx="4" fill="{cor}"/>')
        partes.append(f'<text x="{x0 + w + 8}" y="{y + 17}" font-size="14" fill="#3a2e1c">{valor:.1f} MB</text>')
    partes.append("</svg>")
    return "\n".join(partes) + "\n"
