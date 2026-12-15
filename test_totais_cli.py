import json
from pathlib import Path
import subprocess
import sys
import unittest


APP = Path(__file__).with_name("app.py")
ZERO = {
    "total_percursos": 0,
    "total_barreiras_registradas": 0,
    "total_barreiras_impeditivas_registradas": 0,
    "total_percursos_sem_impeditivas_registradas": 0,
}


def cli(data, *args):
    return subprocess.run([sys.executable, str(APP), "-", *args],
                          input=json.dumps(data), capture_output=True, text=True)


class TotaisCliTest(unittest.TestCase):
    def test_totais_sem_nomes_locais_tipos_ou_links(self):
        data = {"origem": 1, "destino": None, "diagnostico": True, "percursos": [
            {"nome": "Percurso fictício A", "barreiras": [
                {"local": "Marco inventado", "tipo": "Barreira inventada", "impeditiva": True},
                {"local": "Marco inventado", "tipo": "Barreira inventada", "impeditiva": False},
            ]},
            {"nome": "Percurso fictício B", "paradas": None, "barreiras": []},
            {"nome": "Percurso fictício C", "barreiras": [
                {"local": "Outro marco", "tipo": "Outro tipo", "impeditiva": False},
            ]},
        ]}
        result = cli(data, "--totais")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {
            "total_percursos": 3,
            "total_barreiras_registradas": 3,
            "total_barreiras_impeditivas_registradas": 1,
            "total_percursos_sem_impeditivas_registradas": 2,
        })

    def test_lista_vazia_e_abreviacao_anterior(self):
        result = cli({"percursos": []}, "--totais")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), ZERO)
        baseline = cli({"percursos": []}, "--s")
        self.assertEqual(baseline.returncode, 0, baseline.stderr)
        self.assertEqual(json.loads(baseline.stdout), {"percursos": [], "menos_barreiras_registradas": None})

    def test_csv_incompativel_e_dados_invalidos_sem_saida(self):
        result = cli({"percursos": []}, "--totais", "--csv")
        self.assertEqual(result.returncode, 2)
        self.assertIn("not allowed with argument", result.stderr)
        self.assertEqual(result.stdout, "")
        data = {"percursos": [{"nome": "Inventado", "barreiras": [
            {"local": "Marco", "tipo": "Barreira", "impeditiva": "não"},
        ]}]}
        result = cli(data, "--totais")
        self.assertEqual(result.returncode, 2)
        self.assertIn("impeditiva precisa ser verdadeiro ou falso", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_validar_verifica_rotas_sem_publicar_dados(self):
        data = {"origem": "Origem de teste", "destino": "Destino de teste", "percursos": [
            {"nome": "Percurso de teste", "paradas": ["Parada de teste"], "barreiras": []},
        ]}
        result = cli(data, "--validar")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"valido": True})

        data["percursos"][0]["paradas"] = None
        invalid = cli(data, "--validar")
        self.assertEqual(invalid.returncode, 2)
        self.assertEqual(invalid.stdout, "")
        self.assertNotIn("Traceback", invalid.stderr)
        private = cli(data, "--validar", "--sem-links")
        self.assertEqual(private.returncode, 0, private.stderr)
        self.assertEqual(json.loads(private.stdout), {"valido": True})

    def test_validar_nao_pode_ser_combinado_com_exportacao(self):
        result = cli({"percursos": []}, "--validar", "--totais")
        self.assertEqual(result.returncode, 2)
        self.assertIn("not allowed with argument", result.stderr)
        self.assertEqual(result.stdout, "")
