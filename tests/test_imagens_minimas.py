import json
import os
import sys
import threading
import unittest
import urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from imagens_minimas.core import BASES, grafico_svg, planejar, relatorio_demo, resumo_texto
from imagens_minimas.server import criar_servidor
from imagens_minimas.web import pagina_html

BASE = {"nome": "app", "linguagem": "go", "binario_estatico": True, "tamanho_app_mb": 10,
        "base_atual": "debian", "pacotes": []}


class TestCatalogo(unittest.TestCase):
    def test_catalogo_completo_e_rotulado(self):
        ids = {b["id"] for b in BASES}
        self.assertEqual(ids, {"scratch", "distroless", "alpine", "debian-slim", "debian", "ubuntu"})
        for b in BASES:
            self.assertIn("tamanho_mb", b)
            self.assertTrue(b["descricao"])


class TestEscolhaBase(unittest.TestCase):
    def test_estatico_sem_shell_vai_de_scratch(self):
        r = planejar({**BASE, "precisa_certs": True})
        self.assertEqual(r["base_escolhida"]["id"], "scratch")
        self.assertAlmostEqual(r["certs_copia_mb"], 0.25)
        self.assertAlmostEqual(r["tamanho_depois_mb"], 10.25)

    def test_precisa_shell_exclui_scratch_e_distroless(self):
        r = planejar({**BASE, "precisa_shell": True})
        self.assertEqual(r["base_escolhida"]["id"], "alpine")  # menor com shell
        motivos = {b["id"]: b["motivos"] for b in r["bases_avaliadas"]}
        self.assertTrue(motivos["scratch"])
        self.assertTrue(motivos["distroless"])

    def test_glibc_exclui_alpine(self):
        r = planejar({**BASE, "binario_estatico": False, "linguagem": "python", "libc": "glibc"})
        self.assertEqual(r["base_escolhida"]["id"], "debian-slim")

    def test_musl_vai_de_alpine(self):
        r = planejar({**BASE, "binario_estatico": False, "linguagem": "python", "libc": "musl"})
        self.assertEqual(r["base_escolhida"]["id"], "alpine")

    def test_runtime_empacotado_permite_distroless(self):
        r = planejar({**BASE, "binario_estatico": False, "runtime_empacotado": True,
                      "linguagem": "java", "libc": "glibc", "precisa_shell": False})
        # alpine (3.6, musl) incompatível com glibc; distroless é a menor glibc sem shell
        self.assertEqual(r["base_escolhida"]["id"], "distroless")
        self.assertTrue(r["base_escolhida"]["certs"])

    def test_gerenciador_exige_apk_ou_apt(self):
        r = planejar({**BASE, "precisa_gerenciador": True})
        self.assertEqual(r["base_escolhida"]["gerenciador"], "apk")


class TestPacotesETamanho(unittest.TestCase):
    def test_descarta_desnecessario_e_substitui_dev(self):
        r = planejar({**BASE, "binario_estatico": False, "linguagem": "python", "libc": "glibc",
                      "pacotes": [
                          {"nome": "gcc", "tamanho_mb": 90, "necessario": False},
                          {"nome": "libpq-dev", "tamanho_mb": 20, "necessario": True,
                           "alternativa": {"nome": "libpq5", "tamanho_mb": 2}},
                          {"nome": "libffi8", "tamanho_mb": 1, "necessario": True}]})
        self.assertEqual([d["nome"] for d in r["descartados"]], ["gcc"])
        self.assertEqual(r["substituidos"][0]["economia_mb"], 18)
        self.assertEqual({m["nome"] for m in r["mantidos"]}, {"libpq5", "libffi8"})
        self.assertAlmostEqual(r["tamanho_antes_mb"], 117 + 10 + 111)
        self.assertAlmostEqual(r["tamanho_depois_mb"], 74.8 + 10 + 3)
        self.assertGreater(r["reducao_pct"], 60)

    def test_certs_na_base_nao_duplica(self):
        r = planejar({**BASE, "precisa_certs": True,
                      "pacotes": [{"nome": "ca-certificates", "tamanho_mb": 0.4, "necessario": True}]})
        self.assertEqual(r["mantidos"], [])
        self.assertEqual(len(r["descartados"]), 1)

    def test_superficie_cai_sem_shell_e_gerenciador(self):
        r = relatorio_demo()
        self.assertLess(r["superficie_depois"]["indice"], r["superficie_antes"]["indice"])
        self.assertFalse(r["superficie_depois"]["shell"])
        self.assertIsNone(r["superficie_depois"]["gerenciador"])

    def test_dockerfile_enxuto(self):
        r = planejar({**BASE, "binario_estatico": False, "linguagem": "python", "libc": "glibc",
                      "precisa_certs": True,
                      "pacotes": [{"nome": "libpq5", "tamanho_mb": 2, "necessario": True}]})
        self.assertIn("FROM debian:bookworm-slim", r["dockerfile"])
        self.assertIn("--no-install-recommends", r["dockerfile"])
        self.assertIn("rm -rf /var/lib/apt/lists/*", r["dockerfile"])
        self.assertIn("USER 65534:65534", r["dockerfile"])
        self.assertIn("ca-certificates", r["dockerfile"])  # adicionado p/ TLS

    def test_entradas_invalidas(self):
        with self.assertRaises(ValueError):
            planejar({"base_atual": "planeta"})
        with self.assertRaises(ValueError):
            planejar({**BASE, "pacotes": [{"nome": "x", "tamanho_mb": -1}]})
        with self.assertRaises(ValueError):
            planejar({**BASE, "libc": "bsd"})
        with self.assertRaises(ValueError):
            planejar("não é dict")


class TestDemoGrafico(unittest.TestCase):
    def test_demo_deterministica_e_enxuta(self):
        a, b = relatorio_demo(), relatorio_demo()
        self.assertEqual(a, b)
        self.assertEqual(a["base_escolhida"]["id"], "scratch")
        self.assertAlmostEqual(a["tamanho_antes_mb"], 230.5)
        self.assertAlmostEqual(a["tamanho_depois_mb"], 18.25)
        self.assertGreaterEqual(a["nota_enxutez"], 90)
        self.assertIn("Ficou na trilha", resumo_texto(a))

    def test_grafico_deterministico(self):
        svg = grafico_svg()
        self.assertEqual(svg, grafico_svg())
        self.assertIn("demo: depois", svg)
        self.assertIn("18.2 MB", svg.replace("18.3", "18.2"))  # 18.25 -> 18.2/18.3 conforme round

    def test_exemplo_do_repo(self):
        caminho = os.path.join(os.path.dirname(__file__), "..", "exemplo", "imagem.json")
        with open(caminho, encoding="utf-8") as f:
            r = planejar(json.load(f))
        self.assertEqual(r["base_escolhida"]["id"], "debian-slim")
        self.assertLess(r["tamanho_depois_mb"], r["tamanho_antes_mb"] / 2)


class TestServidor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.servidor = criar_servidor(0)
        cls.porta = cls.servidor.server_address[1]
        cls.thread = threading.Thread(target=cls.servidor.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.servidor.shutdown()

    def _get(self, caminho):
        with urllib.request.urlopen(f"http://127.0.0.1:{self.porta}{caminho}", timeout=5) as r:
            return r.status, r.read().decode()

    def test_health(self):
        status, corpo = self._get("/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(corpo), {"ok": True, "agente": "ara774", "porta": 7740})

    def test_demo_e_pagina(self):
        _, corpo = self._get("/api/demo")
        self.assertEqual(json.loads(corpo)["base_escolhida"]["id"], "scratch")
        _, pagina = self._get("/")
        self.assertIn("mochila", pagina.lower())
        self.assertIn("Ficou na trilha", pagina)
        self.assertEqual(pagina, pagina_html())

    def test_post_planejar(self):
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.porta}/api/planejar",
            data=json.dumps(BASE).encode(),
            headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=5) as r:
            dados = json.loads(r.read())
        self.assertEqual(dados["base_escolhida"]["id"], "scratch")


if __name__ == "__main__":
    unittest.main()
