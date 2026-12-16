#!/usr/bin/env python3
"""Gera assets/logo.svg, print.png e demo.gif (PIL, determinístico)."""
import os

from PIL import Image, ImageDraw, ImageFont

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
ASSETS = os.path.join(RAIZ, "assets")
FONTE = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONTE_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

PAPEL = (239, 230, 207)
VERDE = (76, 107, 60)
VERDE_ESC = (51, 73, 31)
LARANJA = (224, 123, 42)
TINTA = (51, 41, 26)
PEDRA = (216, 210, 196)
VERMELHO = (179, 64, 42)


def f(tam, bold=False):
    return ImageFont.truetype(FONTE_B if bold else FONTE, tam)


def mochila(d, cx, topo, escala=1.0, etiqueta="scratch"):
    w, h = 300 * escala, 380 * escala
    x0, y0 = cx - w / 2, topo
    d.polygon([(x0 + 30 * escala, y0 + h), (x0 + 62 * escala, y0 + 70 * escala),
               (cx, y0), (x0 + w - 62 * escala, y0 + 70 * escala), (x0 + w - 30 * escala, y0 + h)],
              fill=VERDE, outline=VERDE_ESC, width=max(2, int(5 * escala)))
    d.polygon([(x0 + 62 * escala, y0 + 70 * escala), (cx, y0), (x0 + w - 62 * escala, y0 + 70 * escala),
               (x0 + w - 72 * escala, y0 + 140 * escala), (cx, y0 + 100 * escala), (x0 + 72 * escala, y0 + 140 * escala)],
              fill=LARANJA, outline=(156, 82, 20), width=max(2, int(4 * escala)))
    d.rounded_rectangle([cx - 72 * escala, y0 + 205 * escala, cx + 72 * escala, y0 + 310 * escala],
                        radius=16 * escala, fill=(93, 127, 71), outline=VERDE_ESC, width=max(2, int(4 * escala)))
    d.rounded_rectangle([cx - 52 * escala, y0 + 118 * escala, cx + 52 * escala, y0 + 152 * escala],
                        radius=6 * escala, fill=(244, 236, 217), outline=(122, 92, 46), width=2)
    d.text((cx, y0 + 135 * escala), etiqueta, font=f(int(20 * escala), True), fill=TINTA, anchor="mm")
    d.text((cx, y0 + 245 * escala), "app 18 MB", font=f(int(19 * escala), True), fill=(253, 248, 232), anchor="mm")
    d.text((cx, y0 + 272 * escala), "+ certs", font=f(int(16 * escala)), fill=(223, 232, 207), anchor="mm")


def pedra(d, x, y, rotulo, peso):
    d.ellipse([x, y, x + 190, y + 74], fill=PEDRA, outline=(154, 146, 126), width=3)
    d.text((x + 95, y + 26), "✕ " + rotulo, font=f(19, True), fill=(92, 86, 72), anchor="mm")
    d.line([x + 38, y + 26, x + 152, y + 26], fill=VERMELHO, width=3)
    d.text((x + 95, y + 52), peso, font=f(16), fill=(92, 86, 72), anchor="mm")


def cena(peso_antes, peso_depois, nota, pedras_visiveis=6):
    img = Image.new("RGB", (1200, 760), PAPEL)
    d = ImageDraw.Draw(img)
    for r in range(120, 900, 90):  # curvas de nível do mapa
        d.ellipse([1050 - r, -r // 2, 1050 + r, r // 2], outline=(221, 208, 171), width=2)
    d.text((44, 34), "ARA 774 — Imagens Mínimas", font=f(38, True), fill=TINTA)
    d.text((44, 86), "mochila de trilha ultraleve: containers enxutos", font=f(22), fill=(107, 91, 62))
    mochila(d, 330, 170)
    d.line([90, 590, 580, 578], fill=(169, 143, 95), width=4)
    for x in range(100, 570, 34):
        d.line([x, 588, x + 16, 588], fill=PAPEL, width=4)
    # balança
    d.rounded_rectangle([120, 618, 320, 712], radius=10, fill=(248, 242, 223), outline=(169, 143, 95), width=3)
    d.rounded_rectangle([380, 618, 580, 712], radius=10, fill=(248, 242, 223), outline=(169, 143, 95), width=3)
    d.text((220, 640), "ANTES", font=f(15, True), fill=(122, 92, 46), anchor="mm")
    d.text((220, 678), peso_antes, font=f(30, True), fill=VERMELHO, anchor="mm")
    d.text((480, 640), "DEPOIS", font=f(15, True), fill=(122, 92, 46), anchor="mm")
    d.text((480, 678), peso_depois, font=f(30, True), fill=(63, 122, 58), anchor="mm")
    d.text((350, 668), "⚖ →", font=f(28), fill=TINTA, anchor="mm")
    d.text((700, 150), "ficou na trilha:", font=f(24, True), fill=(122, 92, 46))
    itens = [("python3", "60 MB"), ("git", "45 MB"), ("curl", "12 MB"),
             ("bash", "8 MB"), ("openssl", "6 MB"), ("tzdata", "3 MB")]
    for i, (nome, peso) in enumerate(itens[:pedras_visiveis]):
        pedra(d, 700 + (i % 2) * 230 + (30 if i % 2 else 0), 195 + (i // 2) * 105, nome, peso)
    d.text((700, 545), f"nota de enxutez: {nota}/100", font=f(28, True), fill=(63, 122, 58))
    d.text((700, 592), "base ubuntu → scratch", font=f(21), fill=TINTA)
    d.text((700, 626), "superfície: índice 137 → 0", font=f(21), fill=TINTA)
    d.text((44, 726), "127.0.0.1:7740 · local e privado · tamanhos aprox.", font=f(16), fill=(107, 91, 62))
    return img


def main():
    os.makedirs(ASSETS, exist_ok=True)
    logo = """<svg xmlns="http://www.w3.org/2000/svg" width="240" height="240" viewBox="0 0 240 240">
<rect width="240" height="240" rx="36" fill="#efe6cf"/>
<path d="M52 208 L78 66 Q120 34 162 66 L188 208 Z" fill="#4c6b3c" stroke="#33491f" stroke-width="6"/>
<path d="M78 66 Q120 34 162 66 L156 104 Q120 82 84 104 Z" fill="#e07b2a" stroke="#9c5214" stroke-width="5"/>
<rect x="88" y="130" width="64" height="56" rx="12" fill="#5d7f47" stroke="#33491f" stroke-width="5"/>
<rect x="92" y="92" width="56" height="26" rx="5" fill="#f4ecd9" stroke="#7a5c2e" stroke-width="3"/>
<text x="120" y="111" text-anchor="middle" font-family="DejaVu Sans, sans-serif" font-size="15" font-weight="bold" fill="#3a2e1c">774</text>
<path d="M28 220 Q80 210 130 218 T220 216" fill="none" stroke="#a98f5f" stroke-width="5" stroke-dasharray="12 9"/>
</svg>
"""
    with open(os.path.join(ASSETS, "logo.svg"), "w", encoding="utf-8") as fh:
        fh.write(logo)
    cena("230.5 MB", "18.2 MB", 96).save(os.path.join(ASSETS, "print.png"))
    quadros = [cena("230.5 MB", "230.5 MB", 12, 0),
               cena("230.5 MB", "125.4 MB", 48, 2),
               cena("230.5 MB", "63.3 MB", 74, 4),
               cena("230.5 MB", "18.2 MB", 96, 6),
               cena("230.5 MB", "18.2 MB", 96, 6)]
    quadros[0].save(os.path.join(ASSETS, "demo.gif"), save_all=True,
                    append_images=quadros[1:], duration=[900, 700, 700, 1400, 1400], loop=0)
    print("assets gerados: logo.svg, print.png, demo.gif")


if __name__ == "__main__":
    main()
