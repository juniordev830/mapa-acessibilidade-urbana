import csv
import io
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent


class ExportacaoCliTest(unittest.TestCase):
    def test_exemplo_completo(self):
        comando = [sys.executable, str(ROOT / "app.py"), str(ROOT / "exemplo.json")]
        dados = subprocess.check_output([*comando, '--csv']).decode("utf-8")
        linhas = list(csv.reader(io.StringIO(dados), delimiter=";"))
        self.assertEqual(linhas[0], ['percurso', 'local', 'tipo', 'impeditiva', 'rota', 'mapa_barreira'])
        self.assertTrue(all(len(linha) == len(linhas[0]) for linha in linhas))
        self.assertIn('rampa interrompida', [celula for linha in linhas[1:] for celula in linha])

    def test_prefixos_de_planilha_preservam_o_texto_original(self):
        from relatorio_csv import celula

        for prefixo in ("＝", "＋", "－", "＠", "\t", "\r", "\n"):
            with self.subTest(prefixo=prefixo):
                texto = prefixo + "Referência"
                self.assertEqual(celula(texto), "'" + texto)
        self.assertEqual(celula("  ＝Referência"), "'  ＝Referência")
        self.assertEqual(celula("João － registro"), "João － registro")

    def test_celulas_com_formulas_e_numeros_negativos(self):
        from relatorio_csv import celula

        self.assertEqual(celula(" =A1"), "' =A1")
        self.assertEqual(celula(-2), -2)
        self.assertEqual(celula("João"), "João")

    def test_exporta_so_impeditivas_sem_enderecos_de_rota(self):
        dados = {"percursos": [
            {"nome": "C", "barreiras": [
                {"local": "Calçada 1", "tipo": "Desnível", "impeditiva": True},
                {"local": "Calçada 2", "tipo": "Obra", "impeditiva": False},
                {"local": "Calçada 3", "tipo": "Degrau", "impeditiva": True},
            ]},
            {"nome": "A", "barreiras": []},
            {"nome": "B", "barreiras": [
                {"local": "Travessia 1", "tipo": "Rampa bloqueada", "impeditiva": True},
            ]},
        ]}
        comando = [sys.executable, str(ROOT / "app.py"), "-", "--csv", "--sem-links"]
        resultado = subprocess.run([*comando, "--impeditivas"],
                                   input=json.dumps(dados).encode(), capture_output=True)
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        linhas = list(csv.reader(io.StringIO(resultado.stdout.decode("utf-8")), delimiter=";"))
        self.assertEqual(linhas, [
            ["percurso", "local", "tipo", "impeditiva"],
            ["B", "Travessia 1", "Rampa bloqueada", "sim"],
            ["C", "Calçada 1", "Desnível", "sim"],
            ["C", "Calçada 3", "Degrau", "sim"],
        ])
        dados["percursos"] = dados["percursos"][1:2]
        vazio = subprocess.run([*comando, "--impeditivas"],
                               input=json.dumps(dados).encode(), capture_output=True)
        self.assertEqual(vazio.returncode, 0, vazio.stderr)
        self.assertEqual(list(csv.reader(io.StringIO(vazio.stdout.decode("utf-8")),
                                         delimiter=";")), linhas[:1])

    def test_so_impeditivas_requer_csv(self):
        resultado = subprocess.run(
            [sys.executable, str(ROOT / "app.py"), str(ROOT / "exemplo.json"), "--impeditivas"],
            capture_output=True)
        self.assertEqual(resultado.returncode, 2)
        self.assertFalse(resultado.stdout)
        self.assertIn("--impeditivas requer --csv", resultado.stderr.decode("utf-8"))

    def test_so_impeditivas_mantem_colunas_de_links_quando_pedidas(self):
        resultado = subprocess.run(
            [sys.executable, str(ROOT / "app.py"), str(ROOT / "exemplo.json"),
             "--csv", "--impeditivas"], capture_output=True)
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        linhas = list(csv.reader(io.StringIO(resultado.stdout.decode("utf-8")), delimiter=";"))
        self.assertEqual(linhas[0], ["percurso", "local", "tipo", "impeditiva", "rota", "mapa_barreira"])
        self.assertGreater(len(linhas), 1)
        for linha in linhas[1:]:
            self.assertEqual(linha[3], "sim")
            self.assertTrue(linha[4].startswith("https://www.google.com/maps/"))
            self.assertTrue(linha[5].startswith("https://www.google.com/maps/"))
