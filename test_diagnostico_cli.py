import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


APP = Path(__file__).with_name("app.py")


def cli(data, *args):
    return subprocess.run(
        [sys.executable, str(APP), "-", *args],
        input=json.dumps(data), capture_output=True, text=True, timeout=10,
    )


class DiagnosticoCliTest(unittest.TestCase):
    def test_diagnostico_sem_alterar_arquivo_e_sem_links(self):
        data = {"diagnostico": False, "percursos": [
            {"nome": "Trecho B", "barreiras": []},
            {"nome": "Trecho A", "barreiras": [
                {"local": "Ponto A", "tipo": "Obstrução", "impeditiva": True},
                {"local": "Ponto B", "tipo": "OBSTRUC\u0327A\u0303O", "impeditiva": False},
            ]},
        ]}
        with tempfile.TemporaryDirectory() as pasta:
            arquivo = Path(pasta) / "observacoes.json"
            original = json.dumps(data).encode("utf-8")
            arquivo.write_bytes(original)
            resultado = subprocess.run(
                [sys.executable, str(APP), str(arquivo), "--diagnostico", "--sem-links"],
                capture_output=True, text=True, timeout=10,
            )
            self.assertEqual(resultado.returncode, 0, resultado.stderr)
            self.assertEqual(arquivo.read_bytes(), original)
        relatorio = json.loads(resultado.stdout)
        self.assertEqual(relatorio["barreiras_por_tipo"], {
            "obstrução": {"total": 2, "impeditivas": 1},
        })
        self.assertEqual(relatorio["percursos_sem_impeditivas_registradas"], ["Trecho B"])
        self.assertNotIn("google_maps", resultado.stdout)

    def test_vazio_e_padrao_compativel(self):
        data = {"percursos": []}
        resultado = cli(data, "--sem-links", "--diagnostico")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        diagnostico = json.loads(resultado.stdout)
        self.assertEqual(diagnostico["barreiras_por_tipo"], {})
        self.assertEqual(diagnostico["percursos_sem_impeditivas_registradas"], [])
        padrao = cli(data, "--sem-links")
        self.assertEqual(padrao.returncode, 0, padrao.stderr)
        self.assertNotIn("barreiras_por_tipo", json.loads(padrao.stdout))
        vindo_do_json = cli({**data, "diagnostico": True}, "--sem-links")
        self.assertEqual(vindo_do_json.returncode, 0, vindo_do_json.stderr)
        self.assertEqual(diagnostico, json.loads(vindo_do_json.stdout))

    def test_exportacoes_incompativeis_e_diagnostico_invalido(self):
        for formato in ("--csv", "--totais"):
            with self.subTest(formato=formato):
                resultado = cli({"percursos": []}, "--diagnostico", formato)
                self.assertEqual(resultado.returncode, 2)
                self.assertIn("not allowed with argument", resultado.stderr)
                self.assertEqual(resultado.stdout, "")
        invalido = cli({"percursos": [], "diagnostico": "sim"}, "--sem-links", "--diagnostico")
        self.assertEqual(invalido.returncode, 2)
        self.assertIn("diagnostico deve ser booleano", invalido.stderr)
        self.assertEqual(invalido.stdout, "")

    def test_contagem_por_tipo_so_impeditivas(self):
        data = {"percursos": [{"nome": "Trecho fictício", "barreiras": [
            {"local": "Ponto A", "tipo": "Obstrução", "impeditiva": True},
            {"local": "Ponto B", "tipo": "OBSTRUÇÃO", "impeditiva": False},
            {"local": "Ponto C", "tipo": "Rampa", "impeditiva": False},
        ]}]}
        for options, expected in [
            ((), {"obstrução": {"total": 1, "impeditivas": 1}}),
            (("--tipo-barreira", "OBSTRUÇÃO"), {"obstrução": {"total": 1, "impeditivas": 1}}),
            (("--tipo-barreira", "Rampa"), {}),
        ]:
            with self.subTest(options=options):
                result = cli(data, "--contagem-por-tipo", "--impeditivas", *options)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(json.loads(result.stdout), expected)

    def test_csv_recorta_tipo_exato_e_combina_com_impeditivas(self):
        import csv
        import io

        data = {"percursos": [
            {"nome": "Vazio", "barreiras": []},
            {"nome": "Percurso fictício", "barreiras": [
                {"local": "Ponto A", "tipo": "Obstrução", "impeditiva": True},
                {"local": "Ponto B", "tipo": "OBSTRUÇÃO", "impeditiva": False},
                {"local": "Ponto C", "tipo": "Outra obstrução", "impeditiva": True},
            ]},
        ]}
        for options, expected in [((), ["Ponto A", "Ponto B"]), (("--impeditivas",), ["Ponto A"])]:
            output = cli(data, "--csv", "--sem-links", "--tipo-barreira", "OBSTRUC\u0327A\u0303O", *options)
            self.assertEqual(output.returncode, 0, output.stderr)
            rows = list(csv.DictReader(io.StringIO(output.stdout), delimiter=";"))
            self.assertEqual([row["local"] for row in rows], expected)
            self.assertTrue(all(row["percurso"] == "Percurso fictício" for row in rows))
            self.assertNotIn("google_maps", output.stdout)

        empty = cli(data, "--csv", "--sem-links", "--tipo-barreira", "inexistente")
        self.assertEqual(empty.returncode, 0, empty.stderr)
        self.assertEqual(empty.stdout, '"percurso";"local";"tipo";"impeditiva"\n')

        invalid = cli(data, "--sem-links", "--tipo-barreira", "Obstrução")
        self.assertEqual(invalid.returncode, 2)
        self.assertIn("--tipo-barreira requer --csv", invalid.stderr)
        self.assertEqual(invalid.stdout, "")
        invalid_type = cli(data, "--csv", "--sem-links", "--tipo-barreira", " ")
        self.assertEqual(invalid_type.returncode, 2)
        self.assertEqual(invalid_type.stdout, "")

    def test_contagem_por_tipo_filtra_sem_revelar_percursos_ou_locais(self):
        data = {"percursos": [{"nome": "Percurso fictício", "barreiras": [
            {"local": "Ponto A", "tipo": "Obstrução", "impeditiva": True},
            {"local": "Ponto B", "tipo": "OBSTRUÇÃO", "impeditiva": False},
            {"local": "Ponto C", "tipo": "Outra obstrução", "impeditiva": True},
        ]}]}
        for tipo, expected in [
            (" OBSTRUC\u0327A\u0303O ", {"obstrução": {"total": 2, "impeditivas": 1}}),
            ("inexistente", {}),
        ]:
            with self.subTest(tipo=tipo):
                result = cli(data, "--contagem-por-tipo", "--tipo-barreira", tipo)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(json.loads(result.stdout), expected)
        invalid = cli(data, "--contagem-por-tipo", "--tipo-barreira", " ")
        self.assertEqual(invalid.returncode, 2)
        self.assertEqual(invalid.stdout, "")

    def test_filtra_varios_tipos_sem_duplicar_e_preserva_ordem(self):
        import csv
        data = {"percursos": [{"nome": "Trecho fictício", "barreiras": [
            {"local": "Ponto A", "tipo": "Obstrução", "impeditiva": True},
            {"local": "Ponto B", "tipo": "Rampa", "impeditiva": True},
            {"local": "Ponto C", "tipo": "Rampa", "impeditiva": False},
            {"local": "Ponto D", "tipo": "Degrau", "impeditiva": True},
        ]}]}
        filtros = ("--tipo-barreira", " RAMPA ", "--tipo-barreira", "OBSTRUC\u0327A\u0303O",
                   "--tipo-barreira", "rampa", "--impeditivas")
        contagem = cli(data, "--contagem-por-tipo", *filtros)
        self.assertEqual(contagem.returncode, 0, contagem.stderr)
        self.assertEqual(json.loads(contagem.stdout), {
            "obstrução": {"total": 1, "impeditivas": 1},
            "rampa": {"total": 1, "impeditivas": 1},
        })
        relatorio = cli(data, "--csv", "--sem-links", *filtros)
        self.assertEqual(relatorio.returncode, 0, relatorio.stderr)
        linhas = csv.DictReader(relatorio.stdout.splitlines(), delimiter=";")
        self.assertEqual([linha["local"] for linha in linhas], ["Ponto A", "Ponto B"])
        erro = cli(data, "--contagem-por-tipo", "--tipo-barreira", " ", "--tipo-barreira", "rampa")
        self.assertEqual((erro.returncode, erro.stdout), (2, ""))
