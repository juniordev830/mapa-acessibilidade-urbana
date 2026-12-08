import json
from pathlib import Path
import subprocess
import sys
import unittest


APP = Path(__file__).with_name("app.py")
EMPATES = "percursos_empatados_na_primeira_posicao"


class EmpatesCliTest(unittest.TestCase):
    def rodar(self, percursos, *opcoes):
        return subprocess.run(
            [sys.executable, str(APP), "-", *opcoes],
            input=json.dumps({"percursos": percursos}), text=True,
            capture_output=True, check=True,
        ).stdout

    def test_empate_exige_as_duas_contagens_e_preserva_desempate_legado(self):
        obstaculo = {"local": "Ponto fictício", "tipo": "Desnível", "impeditiva": False}
        percursos = [
            {"nome": "Trecho Z", "barreiras": [obstaculo, obstaculo]},
            {"nome": "Trecho B", "barreiras": [obstaculo]},
            {"nome": "Trecho A", "barreiras": [obstaculo]},
            {"nome": "Trecho C", "barreiras": [{**obstaculo, "impeditiva": True}]},
        ]

        relatorio = json.loads(self.rodar(percursos, "--sem-links"))
        self.assertEqual(relatorio["menos_barreiras_registradas"], "Trecho A")
        self.assertEqual(relatorio[EMPATES], ["Trecho A", "Trecho B"])
        self.assertEqual(
            [item["nome"] for item in relatorio["percursos"]],
            ["Trecho A", "Trecho B", "Trecho Z", "Trecho C"],
        )
        self.assertNotIn(EMPATES, json.loads(self.rodar(percursos, "--totais")))
        self.assertNotIn(EMPATES, self.rodar(percursos, "--sem-links", "--csv"))
        self.assertNotIn(EMPATES, json.loads(self.rodar(percursos[1:2], "--sem-links")))
