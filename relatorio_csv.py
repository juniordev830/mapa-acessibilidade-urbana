import csv


def celula(valor):
    """Mantém texto com aparência de fórmula como texto em planilhas."""
    if not isinstance(valor, str):
        return valor
    prefixos = ("=", "+", "-", "@", "＝", "＋", "－", "＠")
    if valor.lstrip().startswith(prefixos) or valor.startswith(("\t", "\r", "\n")):
        return "'" + valor
    return valor


def linhas(relatorio, *, incluir_links=True, so_impeditivas=False):
    for percurso in relatorio["percursos"]:
        if not so_impeditivas and not percurso["barreiras"]:
            base = (percurso["nome"], "", "", "")
            yield (*base, percurso["google_maps"], "") if incluir_links else base
        for barreira in percurso["barreiras"]:
            if so_impeditivas and not barreira["impeditiva"]:
                continue
            impede = "sim" if barreira["impeditiva"] else "não"
            base = (percurso["nome"], barreira["local"], barreira["tipo"], impede)
            yield (*base, percurso["google_maps"], barreira["google_maps"]) if incluir_links else base


def escrever_csv(relatorio, destino, *, incluir_links=True, so_impeditivas=False):
    escritor = csv.writer(destino, delimiter=";", quoting=csv.QUOTE_ALL, lineterminator="\n")
    cabecalho = ('percurso', 'local', 'tipo', 'impeditiva')
    escritor.writerow((*cabecalho, 'rota', 'mapa_barreira') if incluir_links else cabecalho)
    for linha in linhas(relatorio, incluir_links=incluir_links, so_impeditivas=so_impeditivas):
        escritor.writerow([celula(valor) for valor in linha])
