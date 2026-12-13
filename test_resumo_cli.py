import json
from pathlib import Path
import subprocess
import sys
import unittest


class ResumoPercursosTest(unittest.TestCase):
    def executar(self, data, *flags):
        return subprocess.run(
            [sys.executable, str(Path(__file__).with_name("app.py")), "-", *flags],
            input=json.dumps(data), capture_output=True, text=True, check=False,
        )

    def test_resumo_preserva_ordem_empate_e_rotas_sem_barreiras(self):
        data = {"percursos": [
            {"nome": "C", "barreiras": [
                {"local": "Local fictício reservado", "tipo": "Observação privada",
                 "impeditiva": True},
                {"local": "Outro local", "tipo": "Degrau", "impeditiva": False},
            ]},
            {"nome": "B", "barreiras": []},
            {"nome": "A", "barreiras": []},
        ], "origem": "Origem reservada", "diagnostico": True}
        resultado = self.executar(data, "--resumo-percursos")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertEqual(json.loads(resultado.stdout), {
            "percursos": [
                {"nome": "A", "total_barreiras_registradas": 0, "impeditivas": 0},
                {"nome": "B", "total_barreiras_registradas": 0, "impeditivas": 0},
                {"nome": "C", "total_barreiras_registradas": 2, "impeditivas": 1},
            ],
            "menos_barreiras_registradas": "A",
            "percursos_empatados_na_primeira_posicao": ["A", "B"],
        })
        self.assertNotIn("reservada", resultado.stdout)
        self.assertNotIn("Observação privada", resultado.stdout)

    def test_resumo_vazio_e_formatos_incompativeis(self):
        data = {"percursos": []}
        result = self.executar(data, "--resumo-percursos", "--sem-links")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {
            "percursos": [], "menos_barreiras_registradas": None,
        })
        for flag in ("--csv", "--totais", "--diagnostico", "--impeditivas"):
            with self.subTest(flag=flag):
                invalid = self.executar(data, "--resumo-percursos", flag)
                self.assertEqual(invalid.returncode, 2)
                self.assertEqual(invalid.stdout, "")
