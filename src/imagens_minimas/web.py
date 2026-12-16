"""Página: mochila de trilha ultraleve — o pesado fica na beira do caminho."""
import json

from .core import relatorio_demo


def pagina_html():
    demo = relatorio_demo()
    descartados = "".join(
        f'<div class="pedra"><span class="x">✕</span><b>{d["nome"]}</b><small>{d["tamanho_mb"]:.0f} MB</small></div>'
        for d in demo["descartados"])
    return f"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ARA 774 — Imagens Mínimas</title>
<style>
*{{box-sizing:border-box}} body{{margin:0;font-family:Georgia,'Times New Roman',serif;color:#33291a;
background:#efe6cf;background-image:repeating-radial-gradient(circle at 85% -10%,transparent 0 46px,#ddd0ab 46px 47px,transparent 47px 92px)}}
header{{padding:22px 30px 6px}} h1{{margin:0;font-size:30px;letter-spacing:.5px}}
.sub{{font-style:italic;color:#6b5b3e;margin-top:4px}}
main{{display:grid;grid-template-columns:400px 1fr 300px;gap:20px;padding:18px 30px 30px;align-items:start}}
@media(max-width:1000px){{main{{grid-template-columns:1fr}}}}
.mapa{{background:#f8f2df;border:2px solid #a98f5f;border-radius:6px;padding:16px 18px;box-shadow:3px 4px 0 #cbb98d}}
.mapa h2{{margin:0 0 10px;font-size:17px;text-transform:uppercase;letter-spacing:2px;color:#7a5c2e}}
label{{display:block;margin:9px 0 3px;font-size:14px}} select,textarea,input[type=number]{{
width:100%;padding:7px;border:1px solid #a98f5f;border-radius:4px;background:#fffdf4;font-family:inherit}}
.checks label{{display:inline-block;margin-right:14px}} textarea{{height:130px;font-family:monospace;font-size:12px}}
button{{margin-top:14px;background:#3f7a3a;color:#fdf8e8;border:none;padding:11px 22px;font-size:16px;
border-radius:5px;cursor:pointer;font-family:inherit;box-shadow:0 3px 0 #2b5527}} button:hover{{background:#4c8c46}}
.cena{{text-align:center}} .balanca{{display:flex;justify-content:center;gap:26px;margin-top:6px}}
.prato{{background:#f8f2df;border:2px solid #a98f5f;border-radius:8px;padding:10px 18px;min-width:150px}}
.prato b{{font-size:26px;display:block}} .prato small{{text-transform:uppercase;letter-spacing:1px;color:#7a5c2e}}
.antes b{{color:#b3402a}} .depois b{{color:#3f7a3a}}
.nota{{margin-top:12px;font-size:17px}} .nota b{{font-size:24px;color:#3f7a3a}}
.pedra{{background:#d8d2c4;border:2px solid #9a927e;border-radius:48% 52% 55% 45%/60% 55% 45% 40%;
padding:12px 8px;margin:10px 4px;text-align:center;color:#5c5648;transform:rotate(-2deg)}}
.pedra:nth-child(even){{transform:rotate(2.5deg);margin-left:34px}}
.pedra b{{text-decoration:line-through}} .pedra small{{display:block}} .pedra .x{{color:#b3402a;font-weight:bold;margin-right:6px}}
pre{{background:#2e2a20;color:#e8dfc4;padding:14px;border-radius:6px;overflow:auto;font-size:12.5px;text-align:left}}
#resultado{{margin-top:16px}} .aviso{{font-size:13.5px;color:#6b5b3e}}
footer{{padding:0 30px 22px;font-size:13px;color:#6b5b3e;font-style:italic}}
</style></head><body>
<header><h1>🎒 ARA 774 — Imagens Mínimas</h1>
<div class="sub">Mochila de trilha ultraleve: containers enxutos — só entra o que a viagem pede, o pesado fica na beira do caminho. Tudo local, nada sai da máquina.</div></header>
<main>
<section class="mapa"><h2>🧭 Rota da viagem</h2>
<label>Nome da app <input id="nome" value="api-pedidos" style="width:100%;padding:7px;border:1px solid #a98f5f;border-radius:4px;background:#fffdf4"></label>
<label>Linguagem <select id="linguagem"><option>go</option><option>rust</option><option>python</option><option>node</option><option>java</option><option>c</option></select></label>
<label>Base atual <select id="base_atual"><option>ubuntu</option><option>debian</option><option>debian-slim</option><option>alpine</option><option>distroless</option><option>scratch</option></select></label>
<label>Tamanho da app (MB) <input type="number" id="tamanho_app_mb" value="18" min="0" step="0.5"></label>
<label>libc exigida <select id="libc"><option>nenhuma</option><option>qualquer</option><option>glibc</option><option>musl</option></select></label>
<div class="checks">
<label><input type="checkbox" id="binario_estatico" checked> binário estático</label>
<label><input type="checkbox" id="precisa_certs" checked> precisa de certs TLS</label>
<label><input type="checkbox" id="precisa_shell"> precisa de shell</label>
<label><input type="checkbox" id="precisa_gerenciador"> precisa de gerenciador</label>
<label><input type="checkbox" id="runtime_empacotado"> runtime empacotado</label></div>
<label>Pacotes (JSON: nome, tamanho_mb, necessario, alternativa)</label>
<textarea id="pacotes">{json.dumps([
    {"nome": "python3", "tamanho_mb": 60, "necessario": False},
    {"nome": "git", "tamanho_mb": 45, "necessario": False},
    {"nome": "curl", "tamanho_mb": 12, "necessario": False},
    {"nome": "bash", "tamanho_mb": 8, "necessario": False},
    {"nome": "ca-certificates", "tamanho_mb": 0.4, "necessario": True},
], ensure_ascii=False, indent=1)}</textarea>
<button onclick="planejar()">🎒 Arrumar a mochila</button>
<div id="resultado"></div></section>

<section class="cena mapa"><h2 style="text-align:left">🥾 A mochila</h2>
<svg viewBox="0 0 360 430" width="330" role="img" aria-label="Mochila de trilha ultraleve">
<path d="M70 400 L110 120 Q180 60 250 120 L290 400 Z" fill="#4c6b3c" stroke="#33491f" stroke-width="5"/>
<path d="M110 120 Q180 60 250 120 L242 190 Q180 150 118 190 Z" fill="#e07b2a" stroke="#9c5214" stroke-width="4"/>
<rect x="128" y="230" width="104" height="96" rx="16" fill="#5d7f47" stroke="#33491f" stroke-width="4"/>
<rect x="128" y="230" width="104" height="30" rx="14" fill="#e07b2a" stroke="#9c5214" stroke-width="3"/>
<path d="M96 400 Q60 300 84 190 M264 400 Q300 300 276 190" fill="none" stroke="#33491f" stroke-width="9" stroke-linecap="round"/>
<rect x="150" y="150" width="60" height="34" rx="6" fill="#f4ecd9" stroke="#7a5c2e" stroke-width="3"/>
<text x="180" y="173" text-anchor="middle" font-size="17" font-weight="bold" fill="#3a2e1c" id="etiqueta">{demo['base_escolhida']['id']}</text>
<text x="180" y="282" text-anchor="middle" font-size="15" fill="#fdf8e8" id="dentro">app {demo['tamanho_app_mb']:.0f} MB</text>
<text x="180" y="304" text-anchor="middle" font-size="13" fill="#dfe8cf" id="dentro2">+ certs copiados</text>
<path d="M30 412 Q120 398 200 410 T340 408" fill="none" stroke="#a98f5f" stroke-width="4" stroke-dasharray="10 8"/>
</svg>
<div class="balanca">
<div class="prato antes"><small>antes</small><b id="antes">{demo['tamanho_antes_mb']:.1f} MB</b></div>
<div style="align-self:center;font-size:26px">⚖️ →</div>
<div class="prato depois"><small>depois</small><b id="depois">{demo['tamanho_depois_mb']:.1f} MB</b></div></div>
<div class="nota">Nota de enxutez <b id="nota">{demo['nota_enxutez']}/100</b> ·
<span id="reducao">−{demo['reducao_pct']:.1f}% de peso</span></div>
<div class="aviso" id="superficie">Superfície: índice {demo['superficie_antes']['indice']} → {demo['superficie_depois']['indice']}</div>
</section>

<aside class="mapa"><h2>🪨 Ficou na trilha</h2><div id="descartados">{descartados}</div>
<p class="aviso">Ferramenta de build, shell de depuração e runtime que a app não usa pesam na subida e abrem superfície de ataque. Ficam no builder — a mochila leva só o essencial.</p></aside>
</main>
<footer>ARA 774 · 127.0.0.1:7740 · tamanhos de base são aproximações de referência · API: GET /api/health · GET /api/demo · POST /api/planejar</footer>
<script>
async function planejar(){{
  const corpo={{nome:document.getElementById('nome').value,
    linguagem:document.getElementById('linguagem').value,
    base_atual:document.getElementById('base_atual').value,
    tamanho_app_mb:parseFloat(document.getElementById('tamanho_app_mb').value||0),
    libc:document.getElementById('libc').value,
    binario_estatico:document.getElementById('binario_estatico').checked,
    precisa_certs:document.getElementById('precisa_certs').checked,
    precisa_shell:document.getElementById('precisa_shell').checked,
    precisa_gerenciador:document.getElementById('precisa_gerenciador').checked,
    runtime_empacotado:document.getElementById('runtime_empacotado').checked,
    pacotes:JSON.parse(document.getElementById('pacotes').value||'[]')}};
  const r=await fetch('/api/planejar',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify(corpo)}});
  const d=await r.json();
  if(!r.ok){{document.getElementById('resultado').innerHTML='<p class="aviso">⚠️ '+(d.erro||'erro')+'</p>';return;}}
  document.getElementById('etiqueta').textContent=d.base_escolhida.id;
  document.getElementById('dentro').textContent='app '+d.tamanho_app_mb.toFixed(0)+' MB';
  document.getElementById('dentro2').textContent=d.mantidos.length?('+ '+d.mantidos.map(m=>m.nome).join(', ')):(d.certs_copia_mb?'+ certs copiados':'só a app');
  document.getElementById('antes').textContent=d.tamanho_antes_mb.toFixed(1)+' MB';
  document.getElementById('depois').textContent=d.tamanho_depois_mb.toFixed(1)+' MB';
  document.getElementById('nota').textContent=d.nota_enxutez+'/100';
  document.getElementById('reducao').textContent='−'+d.reducao_pct.toFixed(1)+'% de peso';
  document.getElementById('superficie').textContent='Superfície: índice '+d.superficie_antes.indice+' → '+d.superficie_depois.indice+
    ' · base '+d.base_escolhida.imagem;
  document.getElementById('descartados').innerHTML=d.descartados.map(x=>
    '<div class="pedra"><span class="x">✕</span><b>'+x.nome+'</b><small>'+x.tamanho_mb.toFixed(0)+' MB — '+x.motivo+'</small></div>').join('')
    ||'<p class="aviso">Nada descartado: mochila já enxuta.</p>';
  document.getElementById('resultado').innerHTML='<pre>'+d.dockerfile.replace(/</g,'&lt;')+'</pre>'+
    d.avisos.map(a=>'<p class="aviso">• '+a+'</p>').join('');
}}
</script></body></html>"""
