# Mapa de evidências para o artigo

> **Registro histórico.** Mapa de evidências de 28/11, anterior aos resultados de reconstrução condicionada. [Fontes para a escrita](../README.md)

**Levantado em 28/11/2026.** Documento interno de apoio à escrita: o que cada
parte do artigo já pode afirmar, de onde vem, e o que falta. Não é texto da
monografia. Os números citados continuam valendo só nas condições das fontes.

Situação de cada item: **pronto** (implementado, com teste ou registro),
**exploratório** (medido, falta revisão ou protocolo), **falta**.

## Antes de escrever: duas decisões que mudam o texto

1. **O que o trabalho compara.** O título é "Uma Comparação Holística" e a
   descrição do projeto fala em custo, complexidade de implementação e
   similaridade volumétrica com cavernas reais. Desde 18/10/2026 a IoU contra o
   scan saiu do escopo, e a avaliação atual é custo, estrutura, controle e
   diversidade ([ajustes metodológicos](methodology-adjustments.md)). A frente
   neural mede proximidade por distribuições estruturais contra recortes reais
   de galerias (`docs/relatorios/complementares/gan-piloto-holdout-carste.md`, na branch
   `feat/neural-models`). Falta decidir se essa régua vale também para RW e CA,
   o que devolveria ao artigo uma comparação com dados reais.
2. **Qual Random Walk e qual CA entram na comparação.** RW por waypoints do
   projeto base (a forma vem de pontos marcados sobre cavernas reais) ou RW
   procedural (ferramenta auxiliar, não validada). CA básico, CA guiado por
   SDF, ou os dois, declarando que o guiado recebe a forma de entrada.

## Seções

### Problema e proposta

| O que dá para afirmar | Situação | Fonte |
|---|---|---|
| O trabalho parte do TCC 3D-Cave-Generation e compara o RW dele com algoritmos ainda não implementados lá | pronto | [Random Walk](../../random-walk.md), diário, Dia 9 |
| Pipeline offline em Python, volume booleano ZYX, mesma régua de recursos para todos | pronto no contrato; falta rodar ponta a ponta | [arquitetura](architecture.md) |
| Trabalhos relacionados | **falta** | levantamento bibliográfico; `docs/auditoria/gan/papers.json` (branch neural) |

### Metodologia

| Tema | Situação | Fonte |
|---|---|---|
| Por que a referência real não serve para IoU volumétrica (scan observa parede) | pronto | [ajustes, seção 1](methodology-adjustments.md#1-limites-da-referência-real) |
| Métricas estruturais `structural-v1`, casos degenerados | pronto | [métricas](../../metricas-estruturais.md) |
| Vetorização do CA como condição de comparação justa (400–580x, equivalência bit a bit) | pronto | [ajustes, seção 5](methodology-adjustments.md#5-vetorização-da-contagem-de-vizinhos-no-autômato-celular) |
| Protocolo: seeds, repetições, hardware, esquema do CSV | **falta** | [tarefas](tarefas-felipe-sdf-ca.md) |
| Complexidade de implementação | **falta**: só existe a contagem de linhas lógicas (`metrics/implementation_complexity.py`), sem critério de quais arquivos contam e sem resultado registrado | |

### Algoritmos

| Algoritmo | Situação | Fonte |
|---|---|---|
| RW ponderado por waypoints | pronto, fiel ao C# com oráculo de teste | [Random Walk](../../random-walk.md) |
| CA 3D (27 células, 4 bordas, peso opcional) | pronto | `generators/cellular_automata/`, diário, Dias 1–5 |
| SDF por inundação e EDT exata, usado como peso | pronto como campo experimental | diário, Dias 6–8; [`tools/sdf`](../../../src/cavegen/tools/sdf/README.md) |
| RW procedural como guia do CA | exploratório | [`tools/random_walk_points`](../../../src/cavegen/tools/random_walk_points/README.md), Dia 9 |
| CA com geodos, 100% procedural, sem caverna externa. Túneis retos para medir o potencial do CA sem outro gerador; as regras que escolhem as ligações vêm do RW procedural | exploratório, fora da comparação; avaliação visual; regra padrão em aberto | [`tools/ca_geodes`](../../../src/cavegen/tools/ca_geodes/README.md), diário, Dia 13 |
| GA do CA guiado | pronto; alvo com acréscimo em aberto | [README do GA](../../../src/cavegen/generators/cellular_automata/genetico/README.md) |
| GAN (ocupação e SDF) | piloto de uma semente de treino | branch `feat/neural-models` (Pablo) |
| PCGRL, PCGARL | **falta** | [roadmap](roadmap.md) |
| Linha central por RW guiado pelo grafo, solução do Felipe para os recortes | exploratório, 2 junções; a necessidade e o uso serão documentados pelo Pablo | branch `r-walk-center-line` |

### Resultados que já contam uma história

| Achado | Número | Situação |
|---|---|---|
| CA vetorizado | 2,67 s → 0,0064 s por passo em 64³ | pronto |
| O CA sem guia tende a extremos: vazio único ou bolsões isolados | 83% das 588 combinações terminam cheias ou vazias | exploratório ([ensaios, 2](../../experiments/duvidas-2026-11-28/README.md#2-comportamento-das-células-vivas)) |
| SDF como peso confina o CA à forma guia | IoU máximo 0,49 (Elaphes), 0,41 (Knotlow), diagnóstico | exploratório |
| Decalque: dar a escala do peso ao GA transforma o CA num limiar sobre o SDF. A escala como gene foi erro de comunicação, não uma variante planejada | IoU entre seeds 0,92–0,96 | pronto como registro (`ga_001`, `ga_002`) |
| Com peso fixo, há CA guiado conectado, que cobre a forma e varia com a seed | (0,46; 11): 1 componente, cobre 91–94%, IoU 0,63–0,70, estável até o passo 40 | exploratório ([ensaios, 4](../../experiments/duvidas-2026-11-28/README.md#4-os-campeões-formam-caverna)) |
| Com dois genes, o GA não supera o sorteio com o mesmo número de pedidos; a grade completa tem 620 pontos | 400 pedidos: ótimo achado em 23% (GA) e 45% (sorteio) | exploratório ([ensaios, 3](../../experiments/duvidas-2026-11-28/README.md#3-busca-exaustiva-ga-e-busca-aleatória)) |
| Túnel mais grosso no RW conecta o CA guiado | 6,4 → 1,3 componentes (raio 1,5/s 12 → raio 3/s 13) | exploratório ([ensaios, 1](../../experiments/duvidas-2026-11-28/README.md#1-túnel-mais-grosso-no-random-walk-procedural)) |
| GAN de ocupação e SDF em recortes cársticos | escore 1,776 e 2,101; repetir o treino dá 1,488 | piloto (Pablo) |
| **Comparação entre RW, CA e IA: tempo, memória, estrutura, diversidade** | | **falta: é o resultado central** |

### Limitações a declarar

- A forma do RW por waypoints vem de cavernas reais marcadas à mão.
- No CA guiado, peso e alvo vêm da mesma caverna; a nota mede aderência.
- A escala 2 do logaritmo foi confirmada visualmente. Contra o SDF cru, as medidas
  não mostram vantagem clara ([ensaios, 6](../../experiments/duvidas-2026-11-28/README.md#6-sdf-cru-log--1-e-log--2-como-peso)).
- O acréscimo de 1,5 no alvo foi escolhido por inspeção visual das cavernas, sem
  justificativa matemática ([diário, Dia 12](../complementares/diario-naufrago.md#dia-12--consertando-a-nota-o-alvo-uma-segunda-caverna-e-a-escala-2)).
- Os campos do Elaphes e do Indian Tunnel vêm da parede, não do ar.
- Voxels sem unidade física nos geradores clássicos; a GAN usa 16 cm.
- Tempos de máquinas diferentes (CPU local, GPU do Colab) não se comparam
  diretamente.

## Caminho crítico

1. **Integrar o CA ao benchmark.** `run_generation_benchmark.py` ainda importa
   `generate_cellular_automata`, que não existe, e o menu geral e as
   configurações usam os parâmetros do CA antigo. Em 28/11 a suíte rodou 453
   testes: 4 falhas, 4 erros e 2 ignorados. Dois erros são essa integração. Os outros: `test_f32`
   (`PermissionError` do Windows), `test_plot_volumes` (leitura em `cp1252`) e
   as 4 falhas de `test_run_reference_voxelization` (caminho temporário curto
   `FELIPE~1` comparado com o longo).
2. Fixar a configuração final de RW e CA em `64³` (parâmetros, seeds,
   repetições, hardware).
3. Rodar a comparação nas métricas comuns. O relatório do piloto da GAN pede RW
   e CA com as mesmas máscaras `64³`, 16 cm, seis vizinhos e métricas, para a
   versão parcial de 29/11.
4. Definir e medir a complexidade de implementação.

## Registro pendente no diário

O diário vai até o Dia 13 (log no peso, GA do CA, revisão da nota e geodos,
registrados em 28 e 29/11). Temas sem entrada, para o Felipe narrar se quiser:
o veio central pesando a distância (12/11), o teste do peso só negativo (13/11)
e os ajustes da bancada e dos plots (13–26/11). A linha central por random walk
fica com a documentação do Pablo (decisão do Felipe, 28/11).
