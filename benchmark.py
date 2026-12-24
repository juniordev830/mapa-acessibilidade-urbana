"""Mede a CLI local com vistorias fictícias, sem mapas ou rede."""
import json
from pathlib import Path
from statistics import median
import subprocess
import sys
from time import perf_counter

from app import MAX_JSON_BYTES

APP = Path(__file__).with_name("app.py")


def medir():
    for n, m in ((1, 10), (10, 100), (30, 200)):
        dados = {"percursos": [
            {"nome": f"Trecho {i}", "barreiras": [
                {"local": f"Local fictício {j}", "tipo": "Degrau",
                 "impeditiva": j % 2 == 0} for j in range(m)]}
            for i in range(n)]}
        raw = json.dumps(dados, ensure_ascii=False).encode()
        assert len(raw) <= MAX_JSON_BYTES
        tempos = []
        for _ in range(7):
            inicio = perf_counter()
            out = subprocess.run([sys.executable, str(APP), "-", "--totais"],
                                 input=raw, capture_output=True, check=True, timeout=10)
            tempos.append((perf_counter() - inicio) * 1000)
            result = json.loads(out.stdout)
            assert result["total_barreiras_registradas"] == n * m
            assert result["total_barreiras_impeditivas_registradas"] == n * (m // 2)
        print(f"{n} x {m} registros; {len(raw)} bytes; mediana {median(tempos):.2f} ms")


if __name__ == "__main__":
    medir()
