import csv
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from gerar_pacote import FILES, gerar


class PacoteTest(unittest.TestCase):
    def test_pacote_reproduzivel_e_cli_extraida(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            a, b = root / "a.zip", root / "b.zip"
            self.assertEqual(gerar(a), gerar(b))
            self.assertEqual(a.read_bytes(), b.read_bytes())
            with self.assertRaises(FileExistsError):
                gerar(a)
            with ZipFile(a) as pacote:
                self.assertEqual(set(pacote.namelist()), set(FILES))
                self.assertIsNone(pacote.testzip())
                pacote.extractall(root / "cli")
            cwd = root / "cli"
            self.assertIn("MIT License", (cwd / "LICENSE").read_text())
            fixture = cwd / "exemplo.json"
            before = hashlib.sha256(fixture.read_bytes()).digest()
            def cli(*args, entrada=None):
                return subprocess.check_output([sys.executable, "app.py", *args],
                                               cwd=cwd, input=entrada, timeout=10)
            self.assertEqual(cli("--version").strip(), b"1.0.0")
            self.assertEqual(json.loads(cli("exemplo.json", "--validar", "--sem-links")), {"valido": True})
            totals = json.loads(cli("exemplo.json", "--totais"))
            self.assertEqual(totals, {
                "total_percursos": 2, "total_barreiras_registradas": 1,
                "total_barreiras_impeditivas_registradas": 1,
                "total_percursos_sem_impeditivas_registradas": 1})
            self.assertEqual(totals, json.loads(cli("-", "--totais", entrada=fixture.read_bytes())))
            resumo = json.loads(cli("exemplo.json", "--resumo-percursos", "--sem-nomes"))
            self.assertEqual(resumo["menos_barreiras_registradas"], "Percurso 1")
            linhas = list(csv.reader(io.StringIO(cli("exemplo.json", "--csv", "--sem-links",
                                                     "--impeditivas").decode()), delimiter=";"))
            self.assertEqual(len(linhas), 2)
            self.assertEqual(linhas[1][-1], "sim")
            self.assertEqual(before, hashlib.sha256(fixture.read_bytes()).digest())
