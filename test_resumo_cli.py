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

    def test_sem_nomes_preserva_ordem_contagens_e_empates(self):
        data = {"origem": "origem fictícia", "destino": "destino fictício",
                "diagnostico": True, "percursos": [
                    {"nome": "Percurso 1", "barreiras": [
                        {"local": "local fictício", "tipo": "tipo fictício", "impeditiva": True},
                    ]},
                    {"nome": "Bairro B", "barreiras": []},
                    {"nome": "Bairro A", "barreiras": []},
                ]}
        result = self.executar(data, "--resumo-percursos", "--sem-nomes")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {
            "percursos": [
                {"nome": "Percurso 1", "total_barreiras_registradas": 0, "impeditivas": 0},
                {"nome": "Percurso 2", "total_barreiras_registradas": 0, "impeditivas": 0},
                {"nome": "Percurso 3", "total_barreiras_registradas": 1, "impeditivas": 1},
            ],
            "menos_barreiras_registradas": "Percurso 1",
            "percursos_empatados_na_primeira_posicao": ["Percurso 1", "Percurso 2"],
        })

    def test_sem_nomes_exige_resumo_e_mantem_vazio(self):
        data = {"percursos": []}
        result = self.executar(data, "--resumo-percursos", "--sem-nomes")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {
            "percursos": [], "menos_barreiras_registradas": None,
        })
        for flags in ((), ("--csv",), ("--totais",), ("--diagnostico",)):
            with self.subTest(flags=flags):
                invalid = self.executar(data, "--sem-nomes", *flags)
                self.assertEqual(invalid.returncode, 2)
                self.assertEqual(invalid.stdout, "")
                self.assertIn("--sem-nomes requer --resumo-percursos", invalid.stderr)
