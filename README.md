# Percursos com acessibilidade urbana

**Navegação** · [Rodar](#rodar) · [Uso](#uso) · [Google Maps](#google-maps) · [Código e estudo](docs/ENGENHARIA_REVERSA.md)

Priorize percursos a pé com base em rampas, travessias e condições observadas das calçadas.

## Mapa de arquitetura

<!-- mapa-arquitetura: referencia-2026-12-17 -->

A ordenação usa barreiras registradas em vistoria. O programa não certifica acessibilidade. Os links opcionais são gerados localmente; só levam dados ao Google Maps se forem abertos.

```mermaid
flowchart TD
  subgraph APP["Componentes do projeto"]
    I("Vistoria fictícia<br/>exemplo.json")
    C("Leitura limitada e CLI<br/>app.py · main")
    R("Validação e ordenação<br/>app.py · run")
    L("Links opcionais para mapas<br/>app.py · rota e busca")
    S("Resumo e totais em JSON<br/>app.py")
    E("Exportação tabular<br/>relatorio_csv.py")
    I -->|"fornece a vistoria"| C
    C -->|"valida e classifica percursos"| R
    R -->|"monta links quando permitido"| L
    R -->|"fornece totais e resumo"| S
    R -->|"fornece linhas do relatório"| E
  end
  classDef card fill:#f1f3ff,stroke:#8b80ad,color:#222440;
  class I,C,R,L,S,E card;
  style APP fill:#e4e8fb,stroke:#9b8cba,color:#232642;
  linkStyle default stroke:#51466e,stroke-width:2px;
```

Código e dados: [`exemplo.json`](exemplo.json) · [`app.py`](app.py) · [`relatorio_csv.py`](relatorio_csv.py).

## Rodar

Na raiz do projeto, use Python 3.10 ou mais recente. A ferramenta usa
apenas a biblioteca padrão, sem instalação de pacotes.

```bash
python app.py exemplo.json --validar --sem-links
python app.py exemplo.json --totais
python -m unittest discover -v
```

O primeiro comando confirma que a vistoria fictícia é válida para o
relatório sem mapas. O segundo informa **2 percursos, 1 barreira
registrada (impeditiva) e 1 percurso sem barreiras impeditivas
registradas**. Esse último número não comprova acessibilidade: pode
haver obstáculos que a vistoria ainda não anotou.

Nenhum desses dois comandos mostra endereços ou consulta serviços
externos. Para ver o relatório detalhado, rode
`python app.py exemplo.json --sem-links`. Para uma vistoria própria,
copie `exemplo.json` para outro arquivo e passe o caminho dessa cópia.

## Uso

Informe endereços e registros próprios de vistoria. A ordenação usa, primeiro, o número de barreiras impeditivas, depois o total de interrupções. Abra no Maps a referência indicada para cada barreira. A rota sugerida pelo Maps pode diferir do trecho vistoriado.

Se houver empate na primeira posição pelos dois critérios, o JSON detalhado
lista todos os nomes empatados em `percursos_empatados_na_primeira_posicao`.
O campo `menos_barreiras_registradas` mantém o primeiro nome como antes.
A lista descreve apenas as observações registradas; não atesta acessibilidade.

Antes de exportar, rode `python app.py exemplo.json --validar`. Se os dados
passarem pelas mesmas verificações do relatório, a saída contém apenas
`{"valido": true}`, sem nomes ou endereços. Nenhuma consulta externa é feita.
Acrescente `--sem-links` para validar somente os dados necessários ao relatório
sem mapas. Entradas rejeitadas retornam código 2, sem saída JSON.

## Google Maps

Os links seguem a documentação de [Maps URLs](https://developers.google.com/maps/documentation/urls/get-started) e abrem o app ou site sem chave. Confira no Maps a rota oferecida, a cobertura de transporte e as condições do momento. Todos os locais e observações no arquivo de exemplo são fictícios; não abra esses links como se fossem referências reais.

## Estado do projeto

Versão local 1.0.0 por linha de comando, sem interface web. Usa apenas a biblioteca padrão do Python. Os testes executam os exemplos e verificam as regras do projeto.

## Exportação para planilha

Use `python app.py exemplo.json --csv > relatorio.csv` para exportar as barreiras observadas em cada percurso. O CSV usa ponto e vírgula, conserva a ordem do relatório e inclui o cabeçalho mesmo quando a seleção está vazia. O JSON continua sendo a saída padrão.

Para concentrar a planilha nas barreiras que impedem a passagem, acrescente
`--impeditivas`: `python app.py exemplo.json --csv --impeditivas`.

Para exportar um tipo específico, use `--csv --tipo-barreira "Travessia"`.
Repita `--tipo-barreira` para incluir observações de qualquer tipo informado,
sem duplicá-las. O nome completo deve corresponder, sem distinguir maiúsculas nem formas
Unicode equivalentes; os rótulos originais aparecem no CSV. O filtro pode
ser combinado com `--impeditivas` e `--sem-links`. Se não houver barreiras
correspondentes, o CSV conserva só o cabeçalho.
O filtro mantém as colunas e a ordem do CSV, omite percursos sem impedimentos
registrados e gera apenas o cabeçalho se nenhuma observação corresponder.
Combine com `--sem-links` para omitir os links, mas não os nomes e locais
observados. A seleção não atesta que os percursos omitidos sejam acessíveis.

Também é possível encadear a ferramenta com outro comando usando `-` como entrada. Exemplo em um terminal Bash:

```bash
cat exemplo.json | python app.py -
```

Uma consulta admite até 30 percursos, cada um com até 200 barreiras cadastradas. Os nomes de percursos devem ser únicos sem distinção de maiúsculas/minúsculas; quando nenhum percurso é informado, o resultado não declara uma opção mais acessível.

Arquivos e entrada padrão JSON são limitados a 1 MB (1.000.000 bytes). Conteúdos maiores são rejeitados antes do processamento dos percursos e barreiras. Caminhos de entrada devem apontar para arquivos regulares; para receber fluxos, utilize explicitamente `-` (stdin). Diagnósticos de leitura e de duplicidade não exibem caminhos, chaves arbitrárias ou nomes de percursos. Argumentos desconhecidos não reproduzem valores privados. Rótulos com controles C0/C1 ou DEL são recusados antes de produzir qualquer relatório.


## Novo recurso

Use `python app.py exemplo.json --diagnostico` para consolidar tipos de barreiras e listar percursos sem impedimentos registrados, sem editar a entrada. A opção pode ser usada com `--sem-links`, mas não com `--csv` ou `--totais`. O campo `"diagnostico": true` no JSON continua habilitando o mesmo diagnóstico. Na consolidação e na verificação de nomes repetidos, o mesmo acento digitado ou colado de formas equivalentes não cria rótulos distintos. Trata-se de anotações cadastradas; não garante acessibilidade real do percurso.

Para compartilhar apenas as contagens por tipo, use `--contagem-por-tipo`.
O JSON agrupa tipos de barreira e mostra o total e quantas são impeditivas,
sem nomes de percursos, endereços ou links. Os próprios rótulos dos tipos
continuam visíveis; para não divulgá-los, use `--totais`.
Para compartilhar apenas um tipo, experimente:

```bash
python app.py exemplo.json --contagem-por-tipo --tipo-barreira "rampa interrompida"
```

A saída é `{"rampa interrompida": {"total": 1, "impeditivas": 1}}`. O filtro
compara o nome inteiro, sem distinguir maiúsculas de minúsculas. Repita
`--tipo-barreira` para compartilhar vários tipos numa única contagem. Se
nenhum corresponder, retorna `{}`.

Para contar apenas as barreiras marcadas como impeditivas, use
`python app.py exemplo.json --contagem-por-tipo --impeditivas`.
O resultado omite tipos sem impedimentos; `total` e `impeditivas` são iguais
nesse recorte. É possível combinar com `--tipo-barreira`. Um objeto vazio
indica ausência de ocorrências no recorte, não uma garantia de acessibilidade.

## Código e roteiro de estudo

Como testar o tratamento de uma observação incompleta sobre a acessibilidade de uma calçada? O [guia de engenharia reversa](docs/ENGENHARIA_REVERSA.md) reúne o mapa dos módulos e uma pergunta técnica baseada no projeto.

Mantido por [João Junior](https://github.com/juniordev830).

## Privacidade das rotas

Consulte [tratamento de localização](docs/PRIVACIDADE_LOCALIZACAO.md) antes de usar endereços reais ou publicar relatórios.


### Relatório sem links de mapas

Use `python app.py exemplo.json --sem-links` para gerar JSON sem URLs, ou acrescente `--csv` para exportar somente as quatro colunas de observações. Nesse modo, não é preciso fornecer origem, destino nem paradas. Nomes de percursos e locais observados continuam no relatório: prefira rótulos genéricos quando precisar compartilhar o resultado. Sem a opção, o formato original é mantido.

Para compartilhar somente contagens, use `--totais`. Veja o [formato da exportação](docs/EXPORTACAO-DE-TOTAIS.md).


Para comparar os percursos sem publicar a localização ou o tipo de cada
barreira, use `python app.py exemplo.json --resumo-percursos`. O resumo JSON
mostra nome e contagens por percurso, mantendo a ordenação, os empates e
os percursos sem barreiras registradas. Não exige origem, destino ou paradas.
Os nomes continuam visíveis: use rótulos genéricos ao compartilhar, ou
prefira `--totais` para não mostrar nomes. A ausência de barreiras registradas
não garante acessibilidade.


Para omitir os nomes originais, use
`python app.py exemplo.json --resumo-percursos --sem-nomes`.
O resumo usa rótulos `Percurso 1`, `Percurso 2` e assim por diante, na ordem
do relatório, inclusive para identificar o primeiro percurso e os empates.
Os totais não mudam. O resultado não inclui origem, destino, paradas,
locais das barreiras ou links de mapas. As contagens e a ordem ainda
podem permitir reconhecer um percurso: o modo não garante anonimato
nem indica que um percurso é acessível.

## Distribuição e desempenho

Use `python app.py --version` e consulte o [guia de distribuição](docs/DISTRIBUICAO.md) para construir um ZIP reproduzível com licença [MIT](LICENSE), testar a CLI extraída e reverter sem alterar as entradas. O benchmark usa somente dados fictícios; execute `python benchmark.py`.
