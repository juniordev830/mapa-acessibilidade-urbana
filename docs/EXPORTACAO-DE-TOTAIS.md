# Exportação de contagens de vistoria

A opção `--totais` produz um único objeto JSON com quatro contagens: percursos, barreiras registradas, barreiras impeditivas registradas e percursos sem barreiras impeditivas registradas. A saída não inclui nomes de percursos, locais, tipos de barreira, links, ranking nem extensão do diagnóstico.

A opção usa a mesma validação de percursos e barreiras. Como não gera links, ignora dados de origem, destino e paradas. Uma seleção vazia produz quatro zeros. A opção é incompatível com `--csv`; as saídas existentes não mudam.

Exemplo com dados inventados: `printf '%s' '{"percursos":[]}' | python app.py - --totais`. As contagens descrevem apenas registros cadastrados, não certificam acessibilidade nem demonstram anonimato.
