# Proposta: linha central percorrida por random walk

**Estado: proposta de 27/11/2026 (Felipe). A etapa 1 foi implementada
em [`centreline_walk.py`](../../../src/cavegen/datastream/centreline_walk.py)
e testada em duas junções de Cascade de Môtiers
([resultado](#resultado-do-primeiro-ensaio-27112026)). Ainda não entra
no planejador de recortes nem na busca de junções.**
Este documento registra a primeira etapa da ideia. As etapas de
correção seguintes e a organização da função ainda serão decididas.
A implementação deve ficar separada do código atual para que as duas
linhas centrais possam ser comparadas no mesmo lote de junções.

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

- **Ponto 0 e maior caminho**: qual extremidade é o ponto de partida e
  como escolher a rota principal. Uma opção é o caminho mais longo entre
  duas folhas da árvore.
- **Aleatório ou determinístico**: se o passo for sorteado, usar
  `numpy_rng(seed)` e registrar a semente, como no resto do projeto.
- **Tamanho do kernel e do passo**: um kernel pequeno pode passar por uma
  fresta achando que é galeria; um kernel grande custa mais por passo e
  pode ser grande demais nas passagens estreitas. O passo precisa ser
  comparável ao voxel de 16 cm usado nos recortes. O primeiro ensaio
  varia o kernel para medir essa troca.
- **Limiar de borda**: separar os pontos de ruído do interior da parede
  real. A densidade varia entre levantamentos (LAS de 5 cm, Indian
  Tunnel Full 1x e 10x).
- **Lacunas na nuvem**: o argumento de que a falha é menor que a seção
  vale para as lacunas comuns. Vale conferir nos casos reais as entradas
  abertas e as oclusões grandes do Indian Tunnel, onde a falha pode
  chegar perto do calibre da galeria.
- **Alcance do desvio da ramificação**: a que distância do nó o peso
  começa a agir e como medir a direção do ramo no grafo (tangente no nó
  ou média dos primeiros metros, já que o próprio grafo está deslocado
  perto da junção).
- **Rota principal versus ramo**: numa junção em Y simétrico, os dois
  ramos têm calibre parecido e a escolha da rota principal decide qual
  deles é penalizado.
- **Critério de parada**: chegar à extremidade final, ficar preso entre
  paredes ou se afastar demais do grafo.

## Primeiro ensaio: um recorte com erro

Antes do lote completo, o caminhante é testado num único recorte que
está falhando, indicado pelo Pablo. O resultado é visto na mesma prévia
Plotly que ele já usa para os recortes (`recorte.html`, gerado por
[`crop_preview.py`](../../../src/cavegen/datastream/crop_preview.py)). A
linha central do random walk entra como mais uma camada da figura, ao
lado do eixo atual, sobre os mesmos pontos. A comparação é visual: onde
cada eixo passa na junção e se algum deles atravessa a parede.

Os primeiros erros devem ser de código, não necessariamente da lógica.
Separar os dois casos antes de ajustar parâmetros. O ensaio varia:

| Parâmetro | Sinal de que está pequeno | Sinal de que está grande |
| --- | --- | --- |
| Raio do kernel | Passa por frestas como se fossem galeria | Custo alto por passo; não cabe nas passagens estreitas |
| Peso da parede | Eixo rente à parede | Zigue-zague ou desvio para a direção oposta |
| Peso da ramificação | Entra no ramo lateral | Desvia demais na junção e sai do meio da galeria principal |

O tempo de cada configuração entra no registro, medido com
`track_resources`, para que o custo do kernel maior fique documentado
com a mesma régua do resto do projeto.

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

```bash
# 1. Nuvem e grafo do HD em data/raw/CascadeDeMotiers/MainGallery/{pointclouds,centreline}/
# 2. Recortes: entrada.json com os parâmetros de las5cm_16cm_rev e caminhos relativos
uv run python -c "from pathlib import Path; from cavegen.datastream.crop_planner import propose_crops; propose_crops(Path('data/processed/experiments/linha_central_rw/cascade_las5cm_16cm_rev/entrada.json'), Path('data/processed/experiments/linha_central_rw/cascade_las5cm_16cm_rev/recortes'))"
# 3. Caixa de pontos de cada junção (juncao_NNN_pontos.npy + juncao_NNN.json com origem e nó)
# 4. Ensaio e plotagem
uv run python -m cavegen.datastream.centreline_walk_trial --juncao juncao_003 \
    --recortes data/processed/experiments/linha_central_rw/cascade_las5cm_16cm_rev/recortes \
    --rotulo base   # --param kernel_radius=1.4 para variar
```

Cada execução grava `resultado.json` e `juncao_NNN.html` em
`data/processed/experiments/linha_central_rw/juncoes/juncao_NNN/ROTULO/`.
A plotagem tem os mesmos botões da prévia dos recortes: nuvem,
recortes, tampas, linha central atual e linha central RW.

## Como avaliar

A nova função deve ter o mesmo contrato de `estimate_centreline`: nós
XYZ, arestas por índice e proveniência, com um nome de método próprio.
Assim o planejador de recortes e o `junction_fallback` aceitam as duas
linhas centrais sem mudança.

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
