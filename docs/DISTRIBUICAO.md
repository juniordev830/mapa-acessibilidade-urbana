# Distribuição local 1.0.0

Para comparar vistorias próprias de percursos a pé e exportar observações.
Não mede acessibilidade real, nem certifica trajetos ou substitui inspeção.
A amostra usa praças e avenida fictícias, sem coordenadas, dados reais ou
direitos de terceiros. A licença MIT existente cobre o código e documentação
autoral; o arquivo de licença integral acompanha o ZIP. A biblioteca padrão
do Python é instalada separadamente (não redistribuída); links opcionais
do Maps são gerados localmente, sem imagens, mapas, consultas ou API.
Não abra links de demonstração como se representassem percursos reais.

## Instalação, testes e recuperação

Python 3.10+; distribuição de fontes verificada em Linux (CI 3.10/3.12/3.13).

Em uma cópia limpa do projeto, execute:

```bash
python -m unittest discover -v
python gerar_pacote.py mapa-acessibilidade-urbana-1.0.0.zip
python benchmark.py
```

O ZIP usa lista explícita, ordem e metadados fixos, sem compressão; imprime
SHA-256 e não sobrescreve destino existente. Extraia em diretório separado,
rode `python app.py --version`, `python app.py exemplo.json --totais` e
`python -m unittest discover -v` dentro dele. Não é necessário clonar o GitHub.
Para voltar a uma versão anterior, extraia o ZIP anterior em outra pasta.
A CLI é somente leitura, não usa banco e não precisa de migração ou backup
interno. Conserve cópias de suas vistorias, use caminhos de saída distintos
(dado que o redirecionamento do shell pode truncar arquivos) e proteja os
arquivos locais.

## Segurança, limites e desempenho

Processamento local; entrada até 1.000.000 bytes, 30 percursos por vistoria,
200 barreiras por percurso. Campos utilizados rejeitam controles ASCII
C0, DEL e C1, e caracteres Unicode incompletos. Use rótulos de uma linha.
Erros de argumentos desconhecidos não reproduzem os valores; veja
`--help`. O shell e relatórios ainda podem expor dados.
Para compartilhar apenas totais, use `--totais`; `--sem-links` sozinho não
omite rótulos nem locais. Não há garantia de anonimato.
O benchmark mede a CLI completa em sete execuções por volume, com até
6.000 observações fictícias e sem rede. O resultado depende do equipamento.
