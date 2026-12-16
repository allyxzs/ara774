import json
import sys

from .core import grafico_svg, planejar, relatorio_demo, resumo_texto
from .server import PORTA, servir

VERSAO = "1.0.0"
USO = f"""ARA 774 — Imagens Mínimas (mochila de trilha ultraleve)
Containers enxutos: base mínima compatível, pacotes pesados fora. Nada sai da máquina.

Uso:
  ara774 demo                    plano determinístico de exemplo
  ara774 planejar [imagem.json]  planeja a partir de um JSON (sem arquivo: stdin)
  ara774 planejar --json arq     relatório em JSON
  ara774 grafico [arquivo]       gera o SVG de pesos (ou stdout)
  ara774 serve                   interface web em http://127.0.0.1:{PORTA}
  ara774 --version | --help
"""


def main(argv=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] in ("--help", "-h", "ajuda"):
        print(USO)
        return 0
    comando, resto = args[0], args[1:]
    try:
        if comando in ("--version", "-v"):
            print("ara774", VERSAO)
        elif comando == "demo":
            print(resumo_texto(relatorio_demo()), end="")
        elif comando == "grafico":
            if resto:
                with open(resto[0], "w", encoding="utf-8") as f:
                    f.write(grafico_svg())
            else:
                print(grafico_svg(), end="")
        elif comando == "serve":
            servir()
        elif comando == "planejar":
            json_out = "--json" in resto
            resto = [a for a in resto if a != "--json"]
            texto = open(resto[0], encoding="utf-8").read() if resto and resto[0] != "-" else sys.stdin.read()
            rel = planejar(json.loads(texto))
            print(json.dumps(rel, ensure_ascii=False, indent=2) if json_out else resumo_texto(rel), end="\n" if json_out else "")
        else:
            print("comando desconhecido:", comando, file=sys.stderr)
            print(USO)
            return 1
    except (ValueError, OSError) as e:
        print(f"erro: {e}", file=sys.stderr)
        return 1
    return 0
