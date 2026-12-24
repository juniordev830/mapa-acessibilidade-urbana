import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

APP = Path(__file__).with_name("app.py")


class EntradaPrivadaTest(unittest.TestCase):
    def cli(self, path, *args, input=None):
        return subprocess.run([sys.executable, str(APP), str(path), *args],
                              input=input, capture_output=True, timeout=3)

    def test_erros_nao_expoem_nomes_caminhos_ou_chaves(self):
        marker = "DADO_FICTICIO_RESERVADO"
        duplicate = json.dumps({"percursos": [
            {"nome": marker, "barreiras": []}, {"nome": marker, "barreiras": []}
        ]}).encode()
        duplicate_key = ('{"percursos":[],"' + marker + '":1,"' + marker + '":2}').encode()
        for raw in (duplicate, duplicate_key):
            for args in (("--totais",), ("--validar", "--sem-links"), ("--resumo-percursos", "--sem-nomes")):
                with self.subTest(args=args, raw=raw):
                    out = self.cli("-", *args, input=raw)
                    self.assertEqual(out.returncode, 2)
                    self.assertFalse(out.stdout)
                    self.assertNotIn(marker.encode(), out.stderr)
        with tempfile.TemporaryDirectory() as temp:
            out = self.cli(Path(temp) / marker, "--totais")
            self.assertEqual(out.returncode, 2)
            self.assertFalse(out.stdout)
            self.assertNotIn(marker.encode(), out.stderr)

    @unittest.skipUnless(hasattr(os, "mkfifo"), "FIFO requer POSIX")
    def test_arquivo_especial_sem_produtor_nao_bloqueia(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "vistoria.fifo"
            os.mkfifo(path)
            out = self.cli(path, "--totais")
            self.assertEqual(out.returncode, 2)
            self.assertFalse(out.stdout)
            self.assertIn(b"arquivo regular", out.stderr)

    def test_arquivo_regular_limite_e_bom_preservados(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "vistoria.json"
            prefix = b'\xef\xbb\xbf{"percursos":[]}'
            for size in (999_999, 1_000_000, 1_000_001):
                with self.subTest(size=size):
                    raw = prefix + b" " * (size - len(prefix))
                    path.write_bytes(raw)
                    out = self.cli(path, "--totais")
                    self.assertEqual(out.returncode, 0 if size <= 1_000_000 else 2)
                    self.assertEqual(path.read_bytes(), raw)
                    if size <= 1_000_000:
                        self.assertEqual(json.loads(out.stdout)["total_percursos"], 0)
                    else:
                        self.assertFalse(out.stdout)
