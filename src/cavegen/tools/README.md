# cavegen/tools — ferramentas auxiliares

Códigos que servem de apoio a outros códigos do projeto, sem ser um dos
algoritmos comparados no TCC. Hoje preparam entradas para o Cellular Automata
(o peso guiado por SDF), mas podem ser usados por qualquer outro gerador ou
experimento.

Até 22/11/2026 elas ficavam em `tools/`, na raiz, fora do pacote, e o pacote
não podia importá-las: o `pyproject.toml` só empacota `src/`, então `tools/`
só era importável rodando da raiz. Agora moram em `src/cavegen/tools/`, e o CA
e o GA podem usar o SDF daqui de qualquer pasta (a etapa 2 do GA chama
`cavegen.tools.sdf.sdf.gravar_campo`). Continuam não sendo algoritmos
comparados.

| pasta | o que faz | quem usa |
|---|---|---|
| [`flood_fill/`](flood_fill/README.md) | inundação: separa borda, interno e buracos fechados de uma grade, com plot | `sdf/`, `indian_tunnel_temp/` |
| [`sdf/`](sdf/README.md) | SDF de uma grade de superfície ou do volume de um resultado (`matrix`), com o sinal vindo do `flood_fill/`, manipulável (limiar e log) e com plot | `ca_geodes/`, `indian_tunnel_temp/`, o peso padrão do CA, os resultados da `random_walk_points/` |
| [`random_walk_points/`](random_walk_points/README.md) | Random Walk com pontos sorteados; grava só o volume, que vira peso do CA passando pelo `sdf/` | o CA, pelos pesos; `ca_geodes/`, pelas regras da rede |
| [`ca_geodes/`](ca_geodes/README.md) | caverna a partir dos geodos do CA, ligados por túneis retos e aglomerados por um segundo CA guiado pelo SDF | experimento, ninguém depende dela |

## Reutilização no projeto

Antes de implementar uma operação, procure sua implementação em `cavegen.tools`.
Os geradores, a datastream e os experimentos importam dali o cálculo compartilhado.
Quando outro fluxo precisar de uma operação existente, extraia a parte comum para
`tools` e preserve as convenções e interfaces específicas de cada consumidor.

`plot_volumes.py` fornece as funções Plotly compartilhadas e gera HTML a partir de volumes do
benchmark com `python -m cavegen.tools.plot_volumes caminho/do/volume.npz`.

`cavegen.tools.centreline.estimate_centreline` estima um grafo por contração
laplaciana e árvore geradora mínima. A função recebe lotes XYZ e retorna os nós,
as arestas por índice e os metadados em memória. Para usá-la, instale o extra
com `uv sync --locked --extra centreline` e importe a função e seus parâmetros:

```python
from cavegen.tools.centreline import ExtractionSettings, estimate_centreline

nodes, edges, metadata = estimate_centreline(batches_xyz, ExtractionSettings())
```

Se os lotes foram deslocados para uma origem local, informe essa origem em
`source_offset` para receber os nós nas coordenadas originais.

## Como rodar

Como módulo do pacote (`-m`):

```bash
uv run python -m cavegen.tools.flood_fill.inundacao
uv run python -m cavegen.tools.sdf.sdf
uv run python -m cavegen.tools.random_walk_points.menu
uv run python -m cavegen.tools.ca_geodes.menu
```

Os testes ficam em `tests/` (por exemplo `tests/test_random_walk_points.py`) e
rodam com a suíte completa.

## Montagem de galerias

`assemble_galleries` é uma etapa opcional depois da geração. Ela coloca
máscaras de ar numa grade comum nas posições indicadas pelo plano. Use
os arquivos booleanos `seed_N.npz` e mantenha os trechos na mesma
orientação e escala. Informe a escala em metros em `voxel_size` e as
posições inteiras em voxels em `offset_zyx`, na ordem Z, Y, X. Se um
arquivo declarar outra escala, a ferramenta rejeita o plano.

Inspecione as extremidades no Plotly para escolher posições onde os
voxels de ar se sobreponham ou se toquem por uma face. A ferramenta
preserva a união exata do ar nas posições indicadas. Se essa união
tiver mais de um componente por faces, informa a contagem e encerra
sem exportar. A topologia da união depende do plano fornecido.

O exemplo abaixo desloca o segundo trecho 60 voxels em X. Para trechos
de 64³, suas grades se sobrepõem em quatro planos. A união depende da
posição do ar nesses planos. Os caminhos relativos partem da pasta
do JSON.

```json
{
  "voxel_size": 0.16,
  "parts": [
    {"volume": "seed_17.npz", "offset_zyx": [0, 0, 0]},
    {"volume": "seed_29.npz", "offset_zyx": [0, 0, 60]}
  ]
}
```

Na próxima máquina, coloque o plano e o resultado em uma pasta de
execução, como `results/gans/montagem/`. Escolha um arquivo de saída
novo. O visualizador grava um HTML ao lado do NPZ.

```bash
uv run python -m cavegen.tools.assemble_galleries results/gans/montagem/plano.json --output results/gans/montagem/caverna.npz
uv run python -m cavegen.tools.plot_volumes results/gans/montagem/caverna.npz
```

O NPZ guarda a origem ZYX, a escala e a posição de cada trecho, junto da
semente e da identificação do checkpoint quando disponíveis. No primeiro
ensaio com saídas das GANs, registre os trechos, o plano, a conectividade
da união e a quantidade de ar. O piloto da semente 17 avaliou os trechos
individualmente. [Relatório do piloto](../../../docs/relatorios/gan-piloto-holdout-carste.md)

## Dados

Cada ferramenta grava suas saídas dentro da própria pasta (`npz/`, `plots/`,
`results/`...), como o CA faz com as dele. Entrada que mais de uma ferramenta usa, como a grade de
superfície do Elaphes, fica em `data/processed/references/`. Nada disso vai
para o Git: ver o `.gitignore`.
