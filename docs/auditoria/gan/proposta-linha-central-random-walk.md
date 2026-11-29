# Linha central percorrida por random walk

**Integração de 29/11/2026.** A Datastream oferece o Random Walk na opção
de planejamento dos recortes. O módulo de refinamento aplica o caminhante
ao grafo guia antes de propor as tampas e entrega a linha resultante à
voxelização e à triagem de junções. No lote pareado, a junção 003 fechou com
o eixo refinado e a 023 fechou em ambas as condições.
[Integração no menu](../../preparacao-volumes.md#propor-e-extrair-recortes-pela-linha-central) ·
[Comparação no fold cárstico](../../relatorios/comparacao-linha-central-holdout-carste.md)

**Ensaio inicial em 27/11/2026 (Felipe).** A etapa 1 foi implementada em
[`centreline_walk.py`](../../../src/cavegen/datastream/centreline_walk.py)
e foi testada em duas junções de Cascade de Môtiers
([resultado](#resultado-do-primeiro-ensaio-27112026)). O ensaio inicial
usou o caminhante isolado para medir as trajetórias de duas junções.

Depois do resumo, [Para integrar](#para-integrar) reúne o que é preciso
para encaixar o código no fluxo de recortes. Em seguida vêm a proposta
como foi pensada, o ensaio e as regras que mudaram ao implementar. As
etapas de correção seguintes e a organização final da função ainda serão
decididas.

## Resumo

As linhas centrais dos recortes vêm de contração laplaciana. Nas
bifurcações, essa contração corta a quina e deixa o eixo colado à parede
ou atravessando a rocha, o que impede as tampas da junção. A proposta usa
o grafo existente só como mapa. O eixo é refeito por um caminhante que
anda dentro da nuvem de pontos: ele conta os pontos da parede em volta
para ficar longe das bordas, segue a direção do grafo, evita a boca das
ramificações e as percorre depois, numa segunda passada.

![Junção 003 de Cascade de Môtiers: eixo atual e linha central do random walk](linha-central-rw-juncao-003.png)

*Junção 003 de Cascade de Môtiers na prévia Plotly do ensaio. Em preto,
o eixo atual (contração laplaciana do catálogo) com o nó da junção
(losango). Em vermelho, a rota principal do random walk; em laranja, o
ramo lateral 48, percorrido a partir do checkpoint. Os pontos coloridos
são os recortes do plano `las5cm_16cm_rev`; em cinza, a nuvem em volta
da junção. O eixo atual faz uma quina no nó e corre junto à parede; o
random walk atravessa a junção pelo meio da galeria.*

Na junção 003, a rota principal passou de 62 para 1 voxel de parede
cruzado e a folga mediana até a nuvem, de 0,14–0,22 m para 0,46 m. Na
junção 023, que serve de controle, foi de 16 para 0 voxels e de
0,63–0,73 m para 1,01 m.

## Para integrar

Esta seção é para quem vai encaixar o caminhante no fluxo de recortes.
O resto do documento explica o porquê de cada regra.

### Arquivos

| Arquivo | Conteúdo |
| --- | --- |
| [`centreline_walk.py`](../../../src/cavegen/datastream/centreline_walk.py) | O caminhante: `WalkSettings`, `walk_route` (uma passada), `walk_junction` (junção inteira) e utilitários de `Passage` (`clip`, `reverse`, `join`, `longest_outward`, `main_pair`). |
| [`centreline_walk_trial.py`](../../../src/cavegen/datastream/centreline_walk_trial.py) | Só para o ensaio: recorte da caixa da junção, métricas dos dois eixos e prévia Plotly. Não é necessário para integrar. |
| [`test_centreline_walk.py`](../../../tests/test_centreline_walk.py) | Y sintético com o nó deslocado, kernel adaptativo, parada `longe_do_grafo`, reprodutibilidade e recorte da caixa. Usa `unittest`. |

### Entrada e saída de `walk_junction`

```python
result = walk_junction(points, passages, joint, WalkSettings(), reach=12.0, size=0.16)
```

- `points`: pontos da nuvem em volta da junção (N × 3), no mesmo
  referencial local das `passages`.
- `passages`: a lista de `passages_from_graph` do grafo inteiro. Os
  índices são os mesmos ramos do `junction_fallback`.
- `joint`: o nó da junção, igual às pontas das passagens que o tocam.
- Devolve um dicionário com:
  - `principal`: um `Walk` com `xyz` (polilinha), `status`,
    `checkpoints` e `kernel_radii`;
  - `ramos`: `{índice do ramo: Walk}` para cada ramo lateral;
  - `rota_principal`: os dois índices de ramo da rota principal, na
    ordem em que ela é percorrida;
  - `ramos_locais`: as passagens orientadas para fora do nó e cortadas
    em `reach`;
  - `parametros`, `inicio` e `maior_caminho_por_ramo_m`, para registro.

Só use as polilinhas quando todos os `status` forem `fim_da_rota`. Os
outros valores (`longe_do_grafo`, `fora_da_nuvem`, `limite_de_passos`)
indicam que o caminhante falhou naquela junção.

### Encaixe originalmente proposto na busca de junções

O lugar natural é o
[`solve_junction`](../../../src/cavegen/datastream/gallery_junctions.py),
no mesmo ponto em que o `recenter_passage` troca hoje o eixo de um ramo
antes de repetir `_solve_measured`. A diferença é que o caminhante
devolve a junção inteira, e não um ramo por vez.

1. Rodar `walk_junction` com os mesmos `points` e `lines` do
   `solve_junction`.
2. Usar como ponto da junção `J` o checkpoint do ramo lateral, onde o
   caminhante passou mais perto do nó. Numa junção com mais de três
   ramos, há um checkpoint por ramo lateral, e a regra para escolher `J`
   ainda precisa ser definida.
3. Cortar a polilinha principal no ponto mais próximo de `J`. A primeira
   metade, invertida, é o novo eixo do primeiro ramo de `rota_principal`.
   A segunda metade é o novo eixo do segundo ramo. Cada ramo lateral usa a
   polilinha da sua passada, que já começa no checkpoint.
4. Para cada ramo, emendar depois de `reach` o resto da passagem original,
   como o `recenter_passage` faz fora do intervalo entre as âncoras.
   Voltar à orientação original: se a junção está no fim da passagem
   (`tip == 1`), inverter. Manter `junctions` da passagem original.
5. Montar o `CentrelineIndex` com as passagens corrigidas, medir os pontos
   de novo e chamar `_solve_measured` passando `J` como `joint`.

O passo 5 importa por um motivo além do eixo: em `_trial`, o `joint` é a
semente do flood fill. Na junção 003, o nó do grafo fica colado à parede,
e `J` fica no meio da galeria.

### Dependências internas de código existente

O caminhante e o ensaio importam funções privadas de módulos da
Datastream. Se elas mudarem de nome ou de assinatura, os testes de
`test_centreline_walk.py` quebram.

| Função | Módulo | Usada em | Para quê |
| --- | --- | --- | --- |
| `_section_centres` | `centreline_recentering.py` | caminhante | Centro medido da primeira seção (largada). |
| `_crossings` | `centreline_recentering.py` | ensaio | Voxels de parede cruzados por um eixo. |
| `_indices`, `CONTEXT`, `MAX_STATION`, `PADDING` | `gallery_junctions.py` | ensaio | Voxels ocupados e alcance da caixa da junção. |
| `_outline`, `_sample_ply` | `crop_preview.py` | ensaio | Contorno das tampas e amostra dos PLYs na prévia. |

## O problema nas bifurcações

As linhas centrais usadas nos recortes vêm de contração laplaciana:
os grafos fornecidos pelo catálogo (arquivos `*_from_LBC`) e o grafo
estimado por [`tools/centreline.py`](../../../src/cavegen/tools/centreline.py).
A contração encolhe a nuvem de pontos e o que sobra vira o eixo. O
termo laplaciano puxa cada ponto para a média dos vizinhos e se comporta
como um encurtamento da curva: ele não procura o meio da galeria.

Num tubo simples, o resultado cai perto do eixo. Numa bifurcação, o
caminho mais curto que liga os três ramos corta a quina. Num Y
invertido, as duas pernas são puxadas uma para a outra e o nó de
junção sobe ou escorrega para o lado da ramificação. O trecho perto do
nó atravessa a rocha. A região da junção também tem mais pontos, e o
lado com mais massa puxa mais a média. Depois da contração, a árvore
geradora mínima liga os nós só por distância, sem verificar se a
aresta cruza a parede.

```text
   esperado            contração

      |                    |
      |                    |
      +                    |
     / \                   +      <- nó deslocado
    /   \                 /|\
   /     \               / | \    <- eixo cruza a rocha entre as pernas
```

Isso já apareceu nos ensaios do
[histórico](historico-voxelizacao.md#eixos-desviados-e-ramos-curtos):
na junção 003 de Cascade de Môtiers, os dois cortes candidatos do ramo 19
tiveram 23 voxels de parede observada no percurso do eixo. O
[recentramento por âncoras](../../planejamento-recortes-voxelizacao.md#recentramento-local-por-âncoras)
só ajusta o trecho de um ramo entre dois pontos fixos e não move o nó
de junção. Na reexecução de 27/11/2026, nenhum dos 183 ramos incidentes
teve o eixo ajustado; em 56 faltaram duas âncoras válidas.

## A ideia

Usar o grafo atual como mapa e não como eixo final. Dele se aproveitam
a topologia, as extremidades e os nós de ramificação. O eixo é refeito
por um caminhante que anda dentro da nuvem de pontos, como no Random
Walk ponderado já usado no projeto ([random-walk.md](../../random-walk.md)).

O caminhante tenta sempre percorrer o maior caminho possível da caverna,
de uma ponta à outra, sem entrar nas ramificações. As ramificações
recebem um tratamento separado depois.

## Etapa 1: o caminhante

O caminhante começa no ponto 0, numa extremidade do grafo, e avança em
passos curtos. A cada passo ele avalia as direções possíveis com cinco
pesos:

| Peso | Função |
| --- | --- |
| Guia da linha central | Favorece a direção que segue o grafo atual, para o caminhante não se perder na nuvem. |
| Inércia | Mantém uma angulação próxima da direção anterior, para ele seguir a galeria sem zigue-zague. |
| Penalidade de ré | Dá um peso alto para voltar no sentido oposto, para ele não refazer o caminho. |
| Medo das bordas | Afasta o caminhante das direções em que a parede está perto. |
| Desvio da ramificação | Perto de um nó de ramificação, afasta o caminhante da direção da saída lateral. É menor que o medo das bordas. |

### Como o caminhante enxerga as bordas

Em volta da posição atual há um kernel, uma vizinhança fixa dividida em
setores (cima, baixo, esquerda, direita, frente). Em cada passo o
caminhante conta quantos pontos da nuvem caem em cada setor. O que conta
é a quantidade de pontos, não a distância até eles.

A nuvem é um levantamento da superfície. O interior da galeria tem
poucos pontos, que vêm de erros de medição, e a parede tem muitos. Se o
caminhante está quase batendo na parede direita, o setor da direita fica
cheio. Se ele está encostando no teto, o setor de cima fica cheio.

Na implementação, cada ponto passou a contar com um peso que cresce
quanto mais perto ele está do caminhante. A contagem pura não bastou para
centralizar o eixo; ver
[o que mudou nas regras](#o-que-mudou-nas-regras-durante-o-ensaio).

### Pesos que mudam com a proximidade da borda

Os pesos não são fixos: eles mudam à medida que o caminhante se aproxima
de uma borda.

- **No centro**, com o kernel equilibrado, o peso positivo da direção
  atual domina. O caminhante mantém o rumo que já tinha e segue a guia.
- **Ao se aproximar de uma borda**, a contagem do setor daquele lado
  cresce. O peso da parede cresce junto, aos poucos, e empurra o
  caminhante de volta para o centro.
- **De volta ao centro**, o peso da parede cai e a inércia volta a mandar.

A transição gradual evita dois extremos. Um peso de parede forte demais
joga o caminhante para a direção oposta e o faz atravessar a galeria em
zigue-zague. Um peso fraco demais deixa o caminhante andar rente à
parede, e um eixo colado na borda não serve para os cortes. A correção
também é limitada pela inércia, para que o desvio nunca vire meia-volta.

O mesmo mecanismo protege contra lacunas da nuvem. Uma falha no
levantamento é sempre menor que a seção interna da galeria, então mesmo
perto dela o kernel encontra os pontos da parede em volta. O setor da
falha continua com mais pontos que o lado interno, e o caminhante tende
a voltar para o meio da caverna.

O resultado da etapa é a sequência de posições do caminhante, que vira
o novo eixo da rota principal.

### Ramificações na primeira passada

Ao chegar numa ramificação, o caminhante encontra um espaço muito aberto
e o kernel fica com pouca informação. Numa saída lateral pequena de uma
galeria maior, o espaço extra fica do lado da ramificação. É por isso que
a contração puxa o eixo para lá, e o caminhante seria puxado da mesma
forma.

O grafo atual já indica onde estão os nós de ramificação e para que lado
sai cada ramo. Perto de um desses nós, a direção da saída lateral recebe
o peso de desvio da ramificação. O caminhante não precisa ir para o lado
oposto; ele só evita a direção do ramo e continua a linha principal. Esse
peso é menor que o medo das bordas, para que uma parede próxima continue
mandando no passo.

```text
          |  rota principal
          |
          +-----  ramificação: direção penalizada
          |
          |  o caminhante continua por aqui
```

### Checkpoints e segunda passada

Cada nó de ramificação que o caminhante atravessa vira um checkpoint.
O checkpoint guarda a posição em que ele passou pela junção e as direções
dos ramos que ficaram para trás, tiradas do grafo atual.

A primeira passada percorre toda a rota principal, de uma ponta à outra.
Depois o caminhante volta a cada checkpoint e percorre os ramos que ainda
não foram visitados. Nessa segunda passada, os pesos se invertem:

- a direção do ramo, como o grafo atual o encontrou, passa a ser a guia;
- os trechos já percorridos são penalizados, para que ele não refaça a
  rota principal nem outro ramo.

Um ramo que tenha suas próprias ramificações gera novos checkpoints, e o
processo se repete até não sobrar ramo do grafo sem percurso. O ponto do
checkpoint na rota principal é o candidato natural para o novo nó de
junção.

## Etapas 2 e 3

As próximas etapas corrigem os erros que o caminhante deixar. Ainda
serão definidas, depois de ver a etapa 1 em casos reais.

## Pontos em aberto

O primeiro ensaio resolveu parte da lista original:

| Ponto | Como ficou |
| --- | --- |
| Ponto de partida e rota principal | A rota principal junta os dois ramos com o maior caminho no grafo a partir do nó. Empates de até 5% vão para o par mais colinear, o que também cobre o Y simétrico. |
| Aleatório ou determinístico | Determinístico por padrão (`temperature` 0). Com temperatura positiva, o sorteio usa `numpy_rng(seed)`. |
| Tamanho do kernel e do passo | Passo de 0,16 m. Kernel de 1,0 m que cresce até 3,0 m em galerias largas. Um kernel fixo de 1,4 m piorou a junção 003. |
| Alcance do desvio da ramificação | Até 2,5 m do nó. A direção do ramo é a média dos primeiros 2 m. |
| Critério de parada | `fim_da_rota`, `longe_do_grafo` (mais de 2 m do eixo atual), `fora_da_nuvem` ou `limite_de_passos`. |

Continuam em aberto:

- **Ruído e densidade**: a contagem empurra o caminhante para o lado com
  menos pontos. Na junção 023, ele ficou um pouco abaixo do centro, e a
  densidade varia entre levantamentos (LAS de 5 cm, Indian Tunnel Full
  1x e 10x).
- **Lacunas grandes**: o argumento de que a falha é menor que a seção
  vale para as lacunas comuns. Falta conferir as entradas abertas e as
  oclusões grandes do Indian Tunnel.
- **Junções com mais de três ramos** e o ponto da junção quando há mais
  de um checkpoint.
- **Integração e efeito no volume**: ainda não se sabe se o novo eixo
  fecha a junção 003 (ver [Para integrar](#para-integrar)).

## Primeiro ensaio: uma junção com erro

Antes do lote completo, o caminhante é testado em poucas junções que
estão falhando. O plano era usar um recorte indicado pelo Pablo e a
prévia Plotly que ele já usa (`recorte.html`, gerado por
[`crop_preview.py`](../../../src/cavegen/datastream/crop_preview.py)),
com o random walk como mais uma camada. Na execução, o Pablo indicou a
caverna (Cascade de Môtiers), e a junção 003 foi escolhida por ser o
caso documentado de eixo cruzando a parede. A comparação é visual (onde
cada eixo passa na junção) e por métricas (se algum deles atravessa a
parede).

Os primeiros erros devem ser de código, não necessariamente da lógica.
Separar os dois casos antes de ajustar parâmetros. O ensaio varia:

| Parâmetro | Sinal de que está pequeno | Sinal de que está grande |
| --- | --- | --- |
| Raio do kernel | Passa por frestas como se fossem galeria | Custo alto por passo; não cabe nas passagens estreitas |
| Peso da parede | Eixo rente à parede | Zigue-zague ou desvio para a direção oposta |
| Peso da ramificação | Entra no ramo lateral | Desvia demais na junção e sai do meio da galeria principal |

O tempo de cada configuração entra no registro, medido com
`track_resources`, para que o custo do kernel maior fique documentado
com a mesma régua do resto do projeto. No ensaio, o tempo foi medido com
o `ResourceSampler` da mesma régua e guardado no `resultado.json` de cada
execução, sem ir para a planilha geral de benchmarks.

Na execução, a plotagem do Pablo não foi alterada. O ensaio gera uma
prévia própria em volta da junção, reaproveitando as funções de
`crop_preview.py`, com os mesmos botões e a camada do random walk.

## Resultado do primeiro ensaio (27/11/2026)

O ensaio usou a junção 003 de Cascade de Môtiers, que liga os ramos 19,
27 e 48. É o caso da auditoria do eixo: o recentramento não encontrou
âncoras e o eixo cruzava parede nos três ramos. A junção 023 (ramos 14,
15 e 16), a única que fecha volume, serviu de controle. A nuvem é o LAS
de 5 cm, e o grafo é o fornecido pelo catálogo (`*_from_LBC`). Os pontos
são os de uma caixa de ±14,4 m em volta do nó, o mesmo alcance do
`junction_fallback`. Os eixos foram comparados até 12 m do nó.

O planejamento do plano `las5cm_16cm_rev`, refeito com caminhos locais,
reproduziu os 63 recortes do Pablo com a mesma origem, as mesmas
estações e os mesmos alertas. A plotagem usa esses recortes.

### Algoritmo implementado

A função `walk_junction` recebe os pontos da nuvem, o grafo atual e o nó
de uma junção. Tudo fica no referencial local do grafo, com origem no
primeiro nó, o mesmo do planejador de recortes.

1. **Ramos locais.** Cada ramo que toca o nó é orientado para fora dele
   e cortado a 12 m do nó.
2. **Rota principal.** Para cada ramo, mede-se o caminho mais longo no
   grafo que sai do nó por ele. A rota principal junta os dois ramos de
   maior caminho. Se dois pares ficam a até 5% um do outro, vence o par
   mais colinear. Os outros ramos ficam pendentes.
3. **Direção de cada ramo.** É a média dos primeiros 2 m do ramo, porque
   o grafo está deslocado justamente perto do nó.
4. **Largada.** O caminhante parte do centro medido da primeira seção
   transversal quando ela fecha (mesma rotina do recentramento por
   âncoras). Caso contrário, parte do eixo atual.
5. **Passo.** A cada passo de 0,16 m, o caminhante avalia 96 direções
   num cone de 30° em volta da direção atual. Cada direção recebe uma
   nota:

   ```text
   nota(d) = guia·(d·t) + inércia·(d·h) − ré·max(0, −d·t)
             − parede·P(d) − ramificação·R(d) − visitado·V(d)
   ```

   - `t` é a tangente do grafo no ponto projetado (só a direção, sem
     atrair o caminhante para a posição do grafo) e `h` é a direção
     atual.
   - `P(d)` é a fração de pontos da nuvem no setor de 60° em volta de
     `d`, dentro do kernel. Cada ponto pesa `1 − distância/raio`, então a
     parede próxima pesa mais que a distante. O setor mais cheio vale 1.
   - `R(d)` só age a até 2,5 m do nó: é a componente de `d` na direção
     do ramo lateral, reduzida com a distância ao nó.
   - `V(d)` só age na segunda passada: é a fração de trechos já
     percorridos no setor de `d`.
6. **Kernel adaptativo.** O kernel começa com 1,0 m de raio. Se enxerga
   menos de 30 pontos, cresce ×1,5 até 3,0 m. Se nem assim enxerga a
   parede por cinco passos, o caminhante para com `fora_da_nuvem`.
7. **Folga mínima.** Uma direção cujo passo termina a menos de 0,10 m de
   algum ponto é descartada. Se todas forem descartadas, por causa de
   pontos de ruído soltos, vale a de maior folga.
8. **Escolha.** Com `temperature` 0, vence a maior nota. Com temperatura
   positiva, a direção é sorteada com pesos `exp(nota/temperatura)` por
   `numpy_rng(seed)`.
9. **Checkpoints.** Durante a rota principal, guarda-se o ponto em que o
   caminhante passou mais perto de cada nó com ramo pendente.
10. **Parada.** O caminhante para em `fim_da_rota` quando a projeção no
    grafo chega ao fim do trecho, ou em `longe_do_grafo` quando se afasta
    mais de 2 m do eixo atual (ele saiu da caverna).
11. **Segunda passada.** De cada checkpoint, um novo caminhante percorre
    o ramo pendente, com a direção do ramo como guia e penalidade nos
    trechos já percorridos.

O resultado é uma polilinha para a rota principal e uma para cada ramo,
além do status de cada passada e dos checkpoints.

### O que mudou nas regras durante o ensaio

| Regra | Por que mudou |
| --- | --- |
| Contagem por setor ponderada pela proximidade, com setores de 60° | Com contagem pura em setores de 30°, o caminhante só evitava a parede e ficava parado a ~0,5 m do eixo. A ponderação faz a parede próxima pesar mais, como na regra dos pesos graduais, e centraliza o caminhante. |
| Passo proibido a menos de 10 cm da nuvem | No Y sintético, o caminhante do ramo lateral atravessou a parede numa emenda da superfície e seguiu por fora. |
| Kernel adaptativo, de 1,0 m até 3,0 m | Na junção 023 a galeria tem raio de ~1,1 m. Com o kernel centrado, ele não via parede e parava achando que tinha saído da nuvem. |
| Rota principal pelo maior caminho no grafo | A regra do par mais colinear escolheu, na 023, um ramo que termina em 5,5 m. O maior caminho a partir do nó escolhe as duas galerias que continuam. Empates de até 5% vão para o par mais colinear. |
| Parada `longe_do_grafo` a mais de 2 m do eixo atual | Com peso de parede 4, o caminhante saiu da caverna e andou por fora sem nenhum alerta. A folga até a nuvem também é alta do lado de fora, então ela sozinha não mostra o problema. |

### Parâmetros usados

| Parâmetro | Valor | Significado |
| --- | ---: | --- |
| `step` | 0,16 m | Um voxel por passo. |
| `kernel_radius` / `kernel_max_radius` / `kernel_growth` | 1,0 / 3,0 m / ×1,5 | Kernel inicial, teto e crescimento quando há menos de `wall_min_points` pontos. |
| `wall_min_points` | 30 | Mínimo de pontos para o kernel contar como parede. |
| `sector_angle` | 60° | Meia-abertura do setor de cada direção candidata. |
| `proximity_falloff` | 1 | Peso de cada ponto: `(1 − d/raio)^1`. Zero volta à contagem pura. |
| `candidates` / `max_turn` | 96 / 30° | Direções candidatas num cone de 30° em volta da direção atual. |
| `min_clearance` | 0,10 m | Folga mínima no fim de cada passo. |
| `guide_weight` / `guide_lookahead` | 1,0 / 1,0 m | Guia pela tangente do grafo, sem atrair para a posição dele. |
| `inertia_weight` | 1,0 | Mantém a direção anterior. |
| `reverse_weight` | 4,0 | Penaliza andar contra o sentido do grafo. |
| `wall_weight` | 2,0 | Medo das bordas. |
| `branch_weight` / `branch_radius` / `branch_probe` | 1,0 / 2,5 m / 2,0 m | Desvio da ramificação até 2,5 m do nó. A direção do ramo é a média dos primeiros 2 m. |
| `visited_weight` | 2,0 | Penaliza trechos já percorridos na segunda passada. |
| `max_graph_distance` | 2,0 m | Parada `longe_do_grafo`. |
| `temperature` / `seed` | 0 / 0 | Escolha determinística. Com temperatura maior que zero, o sorteio usa `numpy_rng(seed)`. |

### Eixo atual contra o caminhante

| Junção | Trecho | Parede cruzada (voxels) | Folga mediana | Folga p10 |
| --- | --- | ---: | ---: | ---: |
| 003 | Rota principal, ramos 19 + 27 (eixo atual) | 62 | 0,14–0,22 m | 0,04–0,05 m |
| 003 | Rota principal (RW) | 1 | 0,46 m | 0,26 m |
| 003 | Ramo 48 (eixo atual / RW) | 4 / 0 | 0,13 / 0,41 m | |
| 023 | Rota principal, ramos 15 + 16 (eixo atual) | 16 | 0,63–0,73 m | 0,07–0,21 m |
| 023 | Rota principal (RW) | 0 | 1,01 m | 0,74 m |
| 023 | Ramo 14 (eixo atual / RW) | 0 / 0 | 1,10 / 1,15 m | |

Nas seções transversais da 003, o eixo atual corre colado ao piso e o
caminhante fica no meio da galeria. O voxel restante e os cruzamentos da
primeira versão eram pontos soltos de ruído dentro da galeria, não
parede. O caminhante passou pela junção a 1,45 m do nó do grafo na 003
e a 0,34 m na 023. Cada junção levou de 0,9 a 1,9 s.

### Variação de parâmetros

| Variante | Junção 003 | Junção 023 |
| --- | --- | --- |
| Kernel 0,6 m | 0 voxels, folga 0,49 m | 0 voxels, folga 1,00 m |
| Kernel 1,4 m | 37 voxels, folga 0,25 m: pior | 0 voxels, folga 1,06 m |
| Peso da parede 1 | igual à base | folga 0,84 m |
| Peso da parede 4 | saiu da caverna (`longe_do_grafo`) | igual à base |
| Peso da ramificação 0 ou 2 | igual à base | muda só onde passa pela boca do ramo (0,45 m e 0,60 m do nó) |

O kernel maior não foi melhor: na 003 ele piorou. O peso da parede alto
fez o caminhante sair da caverna, como previsto. Nas duas junções, o
caminhante não entrou no ramo lateral nem com o peso de ramificação
desligado. No Y sintético dos testes, esse peso foi necessário para a
rota principal não subir em direção ao ramo.

### Limites do ensaio

- Foram só duas junções, e o novo eixo ainda não foi usado para refazer
  as tampas nem o volume. Não se sabe ainda se ele fecha a 003.
- A contagem de voxels de parede inclui pontos de ruído dentro da
  galeria.
- Na 023, o caminhante ficou um pouco abaixo do centro em algumas seções.
  A contagem empurra para o lado com menos pontos, e o teto parece mais
  denso que o piso.
- A largada usa o centro medido da primeira seção quando ela fecha. Nas
  duas junções a seção não fechou, e o caminhante partiu do eixo atual.

### Como refazer

O código está em
[`centreline_walk.py`](../../../src/cavegen/datastream/centreline_walk.py)
(o caminhante) e
[`centreline_walk_trial.py`](../../../src/cavegen/datastream/centreline_walk_trial.py)
(recorte da caixa, métricas e plotagem). Os testes estão em
[`tests/test_centreline_walk.py`](../../../tests/test_centreline_walk.py).
Eles usam um Y sintético com o nó do grafo deslocado em direção ao ramo,
e os testes da rota principal falham com a contagem pura em setores de
30°.

1. Copiar do HD para `data/raw/`, com a mesma estrutura de pastas:
   `CascadeDeMotiers/MainGallery/pointclouds/CascadeDeMotiers_MainGallery_sampled_5cm_PCV_normals_classified_georef.las`
   e, em `CascadeDeMotiers/MainGallery/centreline/`, os arquivos
   `CascadeDeMotiers_MainGallery_nodes_from_LBC.txt` e
   `CascadeDeMotiers_MainGallery_links_from_LBC.txt`. A nuvem de 2 mm
   (~55 GB) não é usada.
2. Refazer os recortes: criar
   `data/processed/experiments/linha_central_rw/cascade_las5cm_16cm_rev/entrada.json`
   com o objeto `parameters` do
   [`plan.json` do Pablo](../../../data/processed/crop_plans/cascadedemotiers/MainGallery/holdout_indian_tunnel/las5cm_16cm_rev/plan.json),
   trocando `source` e `centreline` por
   `../../../../raw/CascadeDeMotiers/MainGallery/...`. Depois:

   ```bash
   uv run python -c "from pathlib import Path; from cavegen.datastream.crop_planner import propose_crops; d = Path('data/processed/experiments/linha_central_rw/cascade_las5cm_16cm_rev'); propose_crops(d / 'entrada.json', d / 'recortes')"
   ```

3. Rodar o ensaio. Na primeira vez, `--nuvem` e `--no` recortam a caixa
   de pontos da junção. O nó está nas coordenadas da nuvem, tirado de
   `no_xyz` no
   `data/processed/experiments/juncoes_auto/recentramento_ancoras_003_023_16cm/resultados.json`.

   ```bash
   uv run python -m cavegen.datastream.centreline_walk_trial --juncao juncao_003        --nuvem data/raw/CascadeDeMotiers/MainGallery/pointclouds/CascadeDeMotiers_MainGallery_sampled_5cm_PCV_normals_classified_georef.las        --no 2537657.327 1195235.534 775.26        --recortes data/processed/experiments/linha_central_rw/cascade_las5cm_16cm_rev/recortes
   # Controle: --juncao juncao_023 --no 2537858.786 1195201.517 769.226
   ```

4. Variar parâmetros: com a caixa já recortada, basta repetir sem
   `--nuvem`/`--no` e com um rótulo novo, por exemplo
   `--rotulo kernel_radius_1_4 --param kernel_radius=1.4`.

Cada execução grava `resultado.json` e `juncao_NNN.html` em
`data/processed/experiments/linha_central_rw/juncoes/juncao_NNN/ROTULO/`.
O JSON tem os parâmetros, a rota escolhida, os checkpoints, as métricas
dos dois eixos, o tempo e as coordenadas do random walk. A plotagem tem
os mesmos botões da prévia dos recortes: nuvem, recortes, tampas, linha
central atual e linha central RW. Esses arquivos são regeneráveis e
ficam fora do Git.

## Como avaliar

A ideia inicial era dar à nova função o mesmo contrato de
`estimate_centreline` (nós XYZ, arestas por índice e proveniência), para
o planejador e o `junction_fallback` aceitarem as duas linhas centrais
sem mudança. A implementação trabalha uma junção por vez e devolve
polilinhas. Por isso, a comparação no lote passa pelo encaixe no
`solve_junction` descrito em [Para integrar](#para-integrar). Gerar um
grafo inteiro novo, junção por junção, fica como alternativa se o Pablo
preferir manter o planejador sem mudança.

1. **Caso sintético** em `tests/`: um Y invertido voxelizado em que a
   linha central atual cruza a parede. O novo eixo não pode cruzar.
2. **Lote real**: o inventário
   `data/processed/experiments/juncoes_auto/inventario_16cm.json`,
   rodado pelo `junction_fallback` com o eixo atual e com o novo.

A linha de base é a reexecução de 27/11/2026:

| Indicador | Eixo atual com recentramento |
| --- | ---: |
| Avaliações de junção | 62 |
| Ramo sem tampa válida | 52 |
| Combinações sem fechamento | 9 |
| Volumes reproduzidos | 1 (junção 023) |
| Ramos incidentes examinados | 183 |
| Ramos sem cruzamento de parede na janela | 123 |
| Ramos sem duas âncoras válidas | 56 |

Além dessas contagens, medir os voxels de parede cruzados pelo eixo, a
menor folga até a parede ao longo do eixo e o deslocamento dos nós de
junção. A junção 023 é o controle e precisa continuar fechando.
