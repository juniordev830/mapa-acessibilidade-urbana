"""Distribuição de código-fonte reproduzível sem dados privados."""
import argparse
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile, ZipInfo

from app import VERSION

ROOT = Path(__file__).resolve().parent
FILES = (
    "LICENSE", "README.md", "app.py", "relatorio_csv.py", "exemplo.json",
    "docs/ENGENHARIA_REVERSA.md", "docs/EXPORTACAO-DE-TOTAIS.md",
    "docs/PRIVACIDADE_LOCALIZACAO.md", "docs/DISTRIBUICAO.md",
    "docs/specs/empates-na-classificacao.md", "docs/specs/unicode-valido-nos-relatorios.md",
    "benchmark.py", "gerar_pacote.py",
    "test_app.py", "test_diagnostico_cli.py", "test_empates_cli.py",
    "test_nova_funcao.py", "test_privacidade_entrada.py", "test_regressoes.py",
    "test_resumo_cli.py", "test_saida_csv.py", "test_sem_links.py", "test_stdin.py",
    "test_totais_cli.py", "test_unicode_relatorio.py", "test_waypoints_safety.py",
    "test_pacote.py",
)


def gerar(destino):
    arquivos = []
    for nome in sorted(FILES):
        fonte = ROOT / nome
        if not fonte.is_file() or fonte.resolve() != fonte:
            raise ValueError("Arquivo de distribuição ausente ou não regular.")
        arquivos.append((nome, fonte.read_bytes()))
    with ZipFile(destino, "x") as pacote:
        for nome, dados in arquivos:
            info = ZipInfo(nome, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            pacote.writestr(info, dados)
    return sha256(Path(destino).read_bytes()).hexdigest()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("saida", nargs="?", default=f"mapa-acessibilidade-urbana-{VERSION}.zip")
    try:
        print(gerar(parser.parse_args().saida))
    except (ValueError, OSError):
        parser.exit(2, "Não foi possível gerar o ZIP. Use fontes limpas e um destino novo.\n")
