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
