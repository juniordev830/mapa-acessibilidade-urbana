import csv
import io
import json
from pathlib import Path
import subprocess
import sys
import unittest

from app import run


SCRIPT = Path(__file__).with_name("app.py")


class SemLinksTests(unittest.TestCase):
    def exemplo(self):
        return {
            "diagnostico": True,
            "percursos": [
                {"nome": "Trajeto A", "barreiras": [
                    {"local": "Trecho 1", "tipo": "rampa", "impeditiva": True},
                ]},
                {"nome": "Trajeto B", "barreiras": []},
            ],
        }

    def executar(self, dados, *args):
        resultado = subprocess.run(
            [sys.executable, str(SCRIPT), "-", "--sem-links", *args],
            input=json.dumps(dados).encode("utf-8"), capture_output=True, timeout=10,
        )
        self.assertEqual(resultado.returncode, 0, resultado.stderr.decode("utf-8"))
        return resultado.stdout.decode("utf-8")

    def test_json_omite_urls_sem_exigir_dados_da_rota(self):
        dados = self.exemplo()
        saida = self.executar(dados)
        self.assertNotIn("google_maps", saida)
        self.assertNotIn("maps.google", saida)
        self.assertEqual(json.loads(saida), run(dados, incluir_links=False))
        self.assertEqual(json.loads(saida)["menos_barreiras_registradas"], "Trajeto B")

    def test_csv_sem_links_mantem_observacoes_e_percursos_vazios(self):
        saida = self.executar(self.exemplo(), "--csv")
        linhas = list(csv.reader(io.StringIO(saida), delimiter=";"))
        self.assertEqual(linhas, [
            ["percurso", "local", "tipo", "impeditiva"],
            ["Trajeto B", "", "", ""],
            ["Trajeto A", "Trecho 1", "rampa", "sim"],
        ])
