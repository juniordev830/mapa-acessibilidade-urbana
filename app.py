'Priorize percursos a pé com base em rampas, travessias e condições observadas das calçadas.'


from re import search


def texto(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Use texto não vazio.")
    if search(r"[\ud800-\udfff]", value):
        raise ValueError("O texto contém um caractere Unicode incompleto.")
    if search(r"[\x00-\x1f\x7f-\x9f]", value):
        raise ValueError("O texto contém caractere de controle inválido.")
    return value.strip()


def textos(items):
    if not isinstance(items, list):
        raise ValueError("Use uma lista de textos.")
    return [texto(item) for item in items]


from unicodedata import normalize
from urllib.parse import urlencode


MODOS = {"carro": "driving", "a-pe": "walking", "bicicleta": "bicycling", "onibus": "transit"}


def _url(acao, parametros):
    url = "https://www.google.com/maps/" + acao + "?" + urlencode({"api": 1, **parametros})
    if len(url) > 2048:
        raise ValueError("O endereço gerado ultrapassa o limite do Google Maps.")
    return url


def rota(origem, destino, modo="carro", paradas=(), evitar_pedagios=False):
    if isinstance(paradas, (str, bytes)) or paradas is None:
        raise ValueError("As paradas devem ser uma sequência de endereços.")
    try:
        from itertools import islice
        pontos = [texto(parada) for parada in islice(paradas, 4)]
    except TypeError as exc:
        raise ValueError("As paradas devem ser uma sequência de endereços.") from exc
    if len(pontos) > 3 or any("|" in parada for parada in pontos):
        raise ValueError("Use até 3 paradas por link e evite o caractere |.")
    if modo not in MODOS:
        raise ValueError(f"Modo desconhecido: {modo}")
    params = {"origin": texto(origem), "destination": texto(destino), "travelmode": MODOS[modo]}
    if pontos:
        params["waypoints"] = "|".join(pontos)
    if evitar_pedagios:
        params["avoid"] = "tolls"
    return _url("dir/", params)


def busca(local):
    return _url("search/", {"query": texto(local)})


def _chave_texto(valor):
    return normalize("NFC", normalize("NFC", valor).casefold())


def _prioridade_percurso(item):
    return item["impeditivas"], len(item["barreiras"])


def run(data, *, incluir_links=True, incluir_diagnostico=False):
    if not isinstance(data, dict):
        raise ValueError("A entrada deve ser um objeto JSON.")
    registros = data.get("percursos")
    if not isinstance(registros, list) or len(registros) > 30 or any(
        not isinstance(item, dict) for item in registros
    ):
        raise ValueError("Informe até 30 percursos como objetos.")
    if incluir_links:
        origem, destino = texto(data["origem"]), texto(data["destino"])
    percursos = []
    nomes = set()
    for posicao, item in enumerate(registros, 1):
        nome = texto(item["nome"])
        chave = _chave_texto(nome)
        if chave in nomes:
            raise ValueError(f"Percurso repetido na posição {posicao}.")
        nomes.add(chave)
        barreiras_registradas = item.get("barreiras")
        if not isinstance(barreiras_registradas, list) or len(barreiras_registradas) > 200 or any(
            not isinstance(bar, dict) for bar in barreiras_registradas
        ):
            raise ValueError("Informe até 200 barreiras como objetos por percurso.")
        barreiras = []
        for bar in barreiras_registradas:
            if type(bar["impeditiva"]) is not bool:
                raise ValueError("impeditiva precisa ser verdadeiro ou falso.")
            registro = {"local": texto(bar["local"]), "tipo": texto(bar["tipo"]),
                        "impeditiva": bar["impeditiva"]}
            if incluir_links:
                registro["google_maps"] = busca(registro["local"])
            barreiras.append(registro)
        percurso = {"nome": nome, "barreiras": barreiras,
                    "impeditivas": sum(b["impeditiva"] for b in barreiras)}
        if incluir_links:
            percurso["google_maps"] = rota(origem, destino, "a-pe", textos(item["paradas"]))
        percursos.append(percurso)
    percursos.sort(key=lambda item: (*_prioridade_percurso(item), item["nome"]))
    resultado = {"percursos": percursos,
                 "menos_barreiras_registradas": percursos[0]["nome"] if percursos else None}
    if percursos:
        primeira_posicao = _prioridade_percurso(percursos[0])
        empatados = [item["nome"] for item in percursos
                     if _prioridade_percurso(item) == primeira_posicao]
        if len(empatados) > 1:
            resultado["percursos_empatados_na_primeira_posicao"] = empatados
    diagnostico = data.get("diagnostico", False)
    if type(diagnostico) is not bool:
        raise ValueError("diagnostico deve ser booleano.")
    if diagnostico or incluir_diagnostico:
        por_tipo = {}
        for percurso in percursos:
            for barreira in percurso["barreiras"]:
                tipo = _chave_texto(barreira["tipo"])
                item = por_tipo.setdefault(tipo, {"total": 0, "impeditivas": 0})
                item["total"] += 1
                item["impeditivas"] += int(barreira["impeditiva"])
        resultado["barreiras_por_tipo"] = por_tipo
        resultado["percursos_sem_impeditivas_registradas"] = [
            p["nome"] for p in percursos if p["impeditivas"] == 0]
    return resultado


import argparse
from contextlib import nullcontext
import os
import stat
import sys
from relatorio_csv import escrever_csv
import json

MAX_JSON_BYTES = 1_000_000
VERSION = "1.0.0"


class ParserPrivado(argparse.ArgumentParser):
    def error(self, message):
        # argparse inclui argumentos livres em alguns diagnósticos.
        if message.startswith(("unrecognized arguments:", "ambiguous option:")):
            message = "Argumentos inválidos. Consulte --help."
        super().error(message)


def abrir_arquivo_regular(caminho):
    # O_NONBLOCK evita esperar por um produtor quando o caminho aponta para FIFO.
    fd = os.open(caminho, os.O_RDONLY | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0))
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError("Informe um arquivo regular ou use - para a entrada padrão.")
        return os.fdopen(fd, "rb")
    except BaseException:
        os.close(fd)
        raise


def objeto_sem_campos_repetidos(pares):
    objeto = {}
    for chave, valor in pares:
        if chave in objeto:
            raise ValueError("Campo JSON repetido.")
        objeto[chave] = valor
    return objeto


def rejeitar_constante_json(constante):
    raise ValueError(f"Constante numérica inválida em JSON: {constante}.")


def resumir_totais(relatorio):
    percursos = relatorio["percursos"]
    return {
        "total_percursos": len(percursos),
        "total_barreiras_registradas": sum(len(item["barreiras"]) for item in percursos),
        "total_barreiras_impeditivas_registradas": sum(item["impeditivas"] for item in percursos),
        "total_percursos_sem_impeditivas_registradas": sum(item["impeditivas"] == 0 for item in percursos),
    }


def resumir_percursos(relatorio, *, sem_nomes=False):
    nomes = {
        item["nome"]: f"Percurso {posicao}" if sem_nomes else item["nome"]
        for posicao, item in enumerate(relatorio["percursos"], start=1)
    }
    resumo = {
        "percursos": [
            {"nome": nomes[item["nome"]], "total_barreiras_registradas": len(item["barreiras"]),
             "impeditivas": item["impeditivas"]}
            for item in relatorio["percursos"]
        ],
        "menos_barreiras_registradas": nomes.get(relatorio["menos_barreiras_registradas"]),
    }
    chave_empates = "percursos_empatados_na_primeira_posicao"
    if chave_empates in relatorio:
        resumo[chave_empates] = [nomes[nome] for nome in relatorio[chave_empates]]
    return resumo


def main():
    parser = ParserPrivado(description=__doc__)
    parser.add_argument("--version", action="version", version=VERSION)
    parser.add_argument("entrada", help="Arquivo JSON com os dados ou - para a entrada padrão")
    formatos = parser.add_mutually_exclusive_group()
    formatos.add_argument("--validar", action="store_true",
                          help="Validar a entrada sem publicar rotas ou detalhes")
    formatos.add_argument("--csv", action="store_true", help="Exportar as barreiras observadas em cada percurso em CSV")
    formatos.add_argument("--totais", action="store_true", help="Exportar só contagens em JSON, sem nomes ou links")
    formatos.add_argument("--contagem-por-tipo", action="store_true",
                          help="Exportar contagens por tipo de barreira, sem percursos ou links")
    formatos.add_argument("--resumo-percursos", action="store_true",
                          help="Exportar nomes dos percursos e contagens de barreiras, sem detalhes")
    formatos.add_argument("--diagnostico", action="store_true",
                          help="Incluir contagem por tipo e percursos sem impedimentos no JSON")
    parser.add_argument("--sem-links", action="store_true",
                        help="Omitir links de mapas sem exigir origem, destino ou paradas")
    parser.add_argument("--impeditivas", action="store_true",
                        help="No CSV ou na contagem por tipo, incluir apenas observações impeditivas")
    parser.add_argument("--tipo-barreira", action="append", metavar="TIPO",
                        help="No CSV ou na contagem por tipo, incluir os tipos informados (repetível)")
    # These prefixes already selected --sem-links before --sem-nomes existed.
    parser.add_argument("--s", "--se", "--sem", "--sem-", dest="sem_links",
                        action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--sem-nomes", action="store_true",
                        help="No resumo por percurso, trocar nomes por rótulos numerados")
    args = parser.parse_args()
    if args.sem_nomes and not args.resumo_percursos:
        parser.error("--sem-nomes requer --resumo-percursos.")
    if args.impeditivas and not (args.csv or args.contagem_por_tipo):
        parser.error("--impeditivas requer --csv ou --contagem-por-tipo.")

    if args.tipo_barreira is not None and not (args.csv or args.contagem_por_tipo):
        parser.error("--tipo-barreira requer --csv ou --contagem-por-tipo.")

    try:
        tipos_barreira = {_chave_texto(texto(tipo)) for tipo in (args.tipo_barreira or ())}
        entrada = nullcontext(sys.stdin.buffer) if args.entrada == "-" else abrir_arquivo_regular(args.entrada)
        with entrada as source:
            raw = source.read(MAX_JSON_BYTES + 1)
        if len(raw) > MAX_JSON_BYTES:
            raise ValueError("JSON excede o limite de 1 MB.")
        data = json.loads(
            raw,
            object_pairs_hook=objeto_sem_campos_repetidos,
            parse_constant=rejeitar_constante_json,
        )
        if not isinstance(data, dict):
            raise ValueError("A entrada deve ser um objeto JSON.")
        result = run(
            data, incluir_links=not (args.sem_links or args.totais or args.contagem_por_tipo or args.resumo_percursos),
            incluir_diagnostico=args.diagnostico or args.contagem_por_tipo,
        )
    except RecursionError:
        parser.exit(2, "O JSON tem níveis de aninhamento demais.\n")
    except OSError:
        parser.exit(2, "Não foi possível ler o arquivo JSON.\n")
    except UnicodeError:
        parser.exit(2, "Codificação JSON inválida.\n")
    except (KeyError, TypeError, ValueError) as exc:
        parser.exit(2, f"Erro nos dados ou na execução: {exc}\n")

    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    if args.csv:
        if tipos_barreira:
            percursos = []
            for percurso in result["percursos"]:
                barreiras = [barreira for barreira in percurso["barreiras"]
                             if _chave_texto(barreira["tipo"]) in tipos_barreira]
                if barreiras:
                    percursos.append({**percurso, "barreiras": barreiras})
            result = {**result, "percursos": percursos}
        escrever_csv(result, sys.stdout, incluir_links=not args.sem_links,
                     so_impeditivas=args.impeditivas)
    else:
        if args.validar:
            saida = {"valido": True}
        elif args.resumo_percursos:
            saida = resumir_percursos(result, sem_nomes=args.sem_nomes)
        elif args.contagem_por_tipo:
            saida = result["barreiras_por_tipo"]
            if args.impeditivas:
                saida = {tipo: {"total": item["impeditivas"], "impeditivas": item["impeditivas"]}
                         for tipo, item in saida.items() if item["impeditivas"]}
            if tipos_barreira:
                saida = {tipo: item for tipo, item in saida.items() if tipo in tipos_barreira}
        elif args.totais:
            saida = resumir_totais(result)
        else:
            saida = result
        print(json.dumps(saida, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
