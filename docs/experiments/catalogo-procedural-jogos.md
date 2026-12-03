# Catálogo procedural para jogos e ambientes virtuais

Esta frente explora maneiras de gerar uma base voxelizada para o trabalho de modelagem 3D. Um desenvolvedor pode variar o traçado dos túneis, sua espessura e a distribuição das câmaras antes de inspecionar, editar e exportar a malha. As entradas são procedimentos sintéticos e sementes. A utilidade para edição e desenho de níveis é apresentada por exemplos visuais e depende dos requisitos do jogo.

| Experimento | O que o procedimento oferece | O que observar nas imagens |
| --- | --- | --- |
| **CA26** | Parte de uma matriz sorteada e a transforma com a regra histórica de 26 vizinhos. Serve de ponto de partida para experimentar texturas e bolsões de ar. | Onde a regra preserva cavidades isoladas e onde cria espaços contínuos. |
| **CA27 sem guia** | Inclui a célula central na regra usada pelos híbridos. O ruído inicial pode produzir regiões vazias amplas, úteis quando o desenho pede um espaço mais aberto. | Como a mesma regra do híbrido se comporta antes de receber uma forma espacial. |
| **RW de pontos sorteados** | Sorteia 24 pontos, organiza as ligações em veios e escava uma rede. O raio de 1,5 voxel preserva segmentos mais estreitos, e o de 3 voxels abre mais espaço ao longo do mesmo traçado. | O desenho dos veios e o efeito do raio na área de passagem e no espaço entre túneis. |
| **RW + SDF + CA** | Converte a rede sorteada em um campo de distância que guia o CA. A combinação mantém a intenção geral do traçado e acrescenta irregularidade às paredes. | Para a mesma semente, compare a rede escavada com a versão que passou pelo CA. É possível obter um contorno mais irregular, estreitar ligações ou isolar partes do molde. |
| **Geodos, primeiro CA** | Produz cavidades a partir de ruído. O SDF localiza o centro de cada bolsão para servir como ponto da rede. | A distribuição das câmaras antes das ligações. |
| **Geodos, fluxo completo** | Liga centros com túneis e usa o SDF como peso de um segundo CA. Oferece uma forma de produzir uma rede de salas conectadas por passagens. | Como os corredores se encaixam nas câmaras e quais bolsões permanecem separados. |

O gerador devolve uma máscara de ar. A malha extraída dela é uma base editável para visualização, blocagem de um nível ou elaboração de um ambiente virtual. Em um projeto de jogo, a largura necessária, a escala do personagem e a navegação definem quais saídas podem ser usadas diretamente e quais requerem edição. O catálogo ilustra a variedade das formas. O estudo de tempo de edição humana exigiria observar desenvolvedores usando os moldes em tarefas concretas.

## Imagens por experimento e semente

O comando abaixo gera um PNG de cada realização das oito configurações da tabela, com vista 3D e três cortes. O índice permite localizar manualmente uma realização para ilustrar o artigo. O intervalo é inclusivo. Por padrão, usa somente a semente zero.

```bash
uv run --locked poe imagens-resultados procedurais --first-seed 0 --last-seed 3 \
  --output results/figures/catalogo-procedural
```

Para visualizar um volume NPZ existente, use `imagens-resultados volume --input volume.npz --output volume.png`. Os menus de [RW de pontos](../../src/cavegen/tools/random_walk_points/README.md) e [geodos](../../src/cavegen/tools/ca_geodes/README.md) permitem inspecionar a construção intermediária. As [ferramentas do CA](../relatorios/complementares/cellular-automata.md) detalham a variação de sementes, iterações e regras.
