import json
from pathlib import Path
import subprocess
import sys
import unittest
from unicodedata import normalize

from app import run

ROOT = Path(__file__).resolve().parent


class UnicodeRelatorioTests(unittest.TestCase):
    def test_rejeita_o_mesmo_nome_com_acento_composto_ou_decomposto(self):
        nomes = ("Praça", normalize("NFD", "PRAÇA"))
        entrada = {"percursos": [{"nome": nome, "barreiras": []} for nome in nomes]}
        with self.assertRaisesRegex(ValueError, "Percurso repetido"):
            run(entrada, incluir_links=False)

    def test_cli_consolida_tipos_equivalentes_sem_mudar_os_rotulos(self):
        tipos = ("Obstrução", normalize("NFD", "OBSTRUÇÃO"))
        entrada = {
            "diagnostico": True,
            "percursos": [{
                "nome": "Trecho de teste",
                "barreiras": [
                    {"local": f"Ponto {indice}", "tipo": tipo, "impeditiva": indice == 0}
                    for indice, tipo in enumerate(tipos)
                ],
            }],
        }
        resultado = subprocess.run(
            [sys.executable, str(ROOT / "app.py"), "-", "--sem-links"],
            input=json.dumps(entrada), capture_output=True, text=True, encoding="utf-8",
            check=True,
        )
        relatorio = json.loads(resultado.stdout)
        self.assertEqual(relatorio["barreiras_por_tipo"],
                         {"obstrução": {"total": 2, "impeditivas": 1}})
        self.assertEqual([b["tipo"] for b in relatorio["percursos"][0]["barreiras"]],
                         list(tipos))

    def test_cli_rejeita_unicode_incompleto_antes_de_escrever_relatorio(self):
        entrada = {"percursos": [
            {"nome": "Trecho A", "barreiras": []},
            {"nome": "Trecho B", "barreiras": [
                {"local": "Ponto " + chr(0xD800), "tipo": "Desnível", "impeditiva": False},
            ]},
        ]}
        for formato in (("--sem-links",), ("--sem-links", "--csv"), ("--totais",)):
            with self.subTest(formato=formato):
                resultado = subprocess.run(
                    [sys.executable, str(ROOT / "app.py"), "-", *formato],
                    input=json.dumps(entrada).encode(), capture_output=True,
                )
                self.assertEqual(resultado.returncode, 2)
                self.assertEqual(resultado.stdout, b"")
                self.assertIn("caractere Unicode incompleto", resultado.stderr.decode())
                self.assertNotIn(b"Traceback", resultado.stderr)

    def test_cli_preserva_unicode_valido_no_json_e_csv(self):
        nome = "Trecho fictício " + chr(0x1F331)
        entrada = {"percursos": [{"nome": nome, "barreiras": []}]}
        for formato in ((), ("--csv",)):
            with self.subTest(formato=formato):
                resultado = subprocess.run(
                    [sys.executable, str(ROOT / "app.py"), "-", "--sem-links", *formato],
                    input=json.dumps(entrada).encode(), capture_output=True, check=True,
                )
                self.assertIn(nome, resultado.stdout.decode())

    def test_cli_totais_por_tipo_nao_expoe_percursos_ou_locais(self):
        entrada = {"percursos": [{"nome": "Trecho fictício", "barreiras": [
            {"local": "Ponto fictício", "tipo": "Desnível", "impeditiva": True},
            {"local": "Outro ponto", "tipo": "DESNÍVEL", "impeditiva": False},
        ]}]}
        r = subprocess.run(
            [sys.executable, str(ROOT / "app.py"), "-", "--contagem-por-tipo"],
            input=json.dumps(entrada), capture_output=True, text=True, encoding="utf-8",
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout), {"desnível": {"total": 2, "impeditivas": 1}})
        self.assertNotIn("fictício", r.stdout)
        self.assertNotIn("google_maps", r.stdout)
        vazio = subprocess.run(
            [sys.executable, str(ROOT / "app.py"), "-", "--contagem-por-tipo"],
            input='{"percursos":[]}', capture_output=True, text=True, encoding="utf-8",
        )
        self.assertEqual(vazio.returncode, 0, vazio.stderr)
        self.assertEqual(json.loads(vazio.stdout), {})
