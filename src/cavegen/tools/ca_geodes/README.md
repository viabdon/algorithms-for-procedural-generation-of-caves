# CA com geodos (experimento)

Experimento que monta a caverna a partir dos geodos que o Cellular Automata 3D
gera, no lugar dos pontos que a [`random_walk_points`](../random_walk_points/README.md)
sorteia. É uma ferramenta auxiliar, como a `random_walk_points`, e não entra na
comparação do TCC: sem `track_resources`, saídas fora do Git. Implementada em
28/11/2026. Nome da pasta provisório.

## Motivação

Com certas combinações de sensibilidade e iterações, o CA gera **geodos**:
regiões de vazio desconectadas entre si. Com poucas iterações isso não
acontece. A ideia é usar cada geodo como um nó da rede de veios, no lugar dos
pontos sorteados.

Um geodo não é um ponto, e sim um aglomerado de voxels. Se a regra fosse
"ligar ao ponto mais próximo", um voxel acabaria se ligando a outro do mesmo
geodo. Por isso cada geodo vira **um nó só**, no centro dele.

## Princípio: a tool gera volume

A tool gera o volume da caverna e não grava SDF como produto. As etapas que
precisam de SDF chamam as funções de [`cavegen/tools/sdf`](../sdf/README.md) em
memória. Quem quiser o SDF do resultado passa o NPZ para a tool `sdf/`, como
na `random_walk_points` desde o desacoplamento de 28/11/2026.

## A ideia

### Geodos

1. Roda o CA com uma configuração que gera geodos **com qualquer seed**. A
   regra do CA não muda: a tool chama as funções do pacote do CA. A
   configuração padrão vem do resultado 17 do CA, achado pelo Felipe:

   | parâmetro | padrão |
   |---|---|
   | proporção inicial de 1 (`one_probability`) | 0,22 (a `seed_002` do CA usa 0,25) |
   | sensibilidade | 10 |
   | iterações | 12 |
   | borda | zeros |

   A seed não precisa ser a 002. O que importa é a proporção inicial: com
   menos 1 na matriz inicial, saem menos geodos (ver
   [Geodos por proporção inicial](#geodos-por-proporção-inicial)). O padrão
   começou em 0,25 e passou a 0,22 em 28/11/2026, por decisão do Felipe: o
   resultado 004, o único que o satisfez, era o de menos geodos, e com 0,25
   (uns 110 geodos) os túneis ficam tão perto que a caverna vira um bloco.

   A matriz inicial é sorteada em memória por `numpy_rng(seed)`, com a
   proporção escolhida, e gravada como `seeds/seed_000.npz` na pasta da tool,
   fora do Git. Uma seed já gravada com a mesma proporção e o mesmo lado é
   reaproveitada. A borda fica zeros neste CA, e não `nearest`: com `nearest`,
   os geodos que encostam na parede da grade passam de 0 a 5 para 58 a 105 por
   grade (medição na mesma seção).
2. Calcula o SDF **uma vez, na grade inteira**, a partir do vazio do CA. O
   interno é positivo e é o vazio do geodo. O campo é guardado inteiro, junto
   da grade de rótulos que diz de qual geodo é cada voxel.
3. Cada geodo é um componente do vazio, com os buracos fechados que o flood
   fill encontrar. O nó do geodo é o voxel de **maior SDF** dele, que é o seu
   centro. Os outros voxels do mesmo geodo não são nós: as distâncias são
   sempre medidas entre centros, e o próprio geodo nunca é candidato.
   - Geodo é componente com **conectividade 6** (faces), a mesma do flood fill
     e da métrica de componentes do projeto.
   - **Desempate do centro:** entre voxels com o mesmo SDF máximo, vence o
     mais perto do centroide do geodo e, se ainda empatar, o de menor índice.
   - **Menos de 2 geodos é erro**, como na `random_walk_points`: não há o que
     ligar.

### Rede de veios (regras da `random_walk_points`)

As etapas da `random_walk_points` valem aqui, com os centros dos geodos no
lugar dos pontos sorteados:

4. Divide os geodos em 50% sources e 50% targets, por sorteio.
5. Cada source vai até o target de centro mais próximo. Duas ou mais sources
   podem chegar ao mesmo target.
6. Quem se conectou vira nó. **Diferença em relação à `random_walk_points`:**
   o target que nenhuma source alcançou não é apagado. Ele continua no volume
   como um vazio isolado e só fica fora da rede (decisão provisória, ver
   [Ocorrências a decidir](#ocorrências-a-decidir)).
7. Veio central (etapas 6 a 10 da `random_walk_points`): do centro mais alto
   até o mais baixo, escolhendo o próximo nó pela nota de ângulo e distância.
8. Ligação dos fragmentos (etapa 11 da `random_walk_points`): cada veio solto
   liga o nó dele mais próximo do veio central ao nó do veio central mais
   próximo.

### Túneis

9. Toda ligação das etapas 5, 7 e 8 é um **segmento reto** entre os dois
   centros, e não uma caminhada do Random Walk.
10. O raio em cada ponta vem do SDF máximo do geodo daquela ponta (o raio da
    maior esfera que cabe nele), ajustado por uma conta simples:

    `raio = escala · SDF_max + acréscimo`

    O padrão é `escala = 1` e `acréscimo = 1,5`. Com o SDF típico de 1, o
    raio fica 2,5, e um geodo sem interno (`SDF_max = 0`) dá raio 1,5. O
    Felipe pediu que o túnel não ficasse mais grosso que os geodos, que têm uns
    3 voxels de largura. Mas o túnel da largura do geodo (`max(SDF + 0,5; 1,5)`,
    raio típico 1,5) ficou fino demais: pontas grossas ligadas por linhas
    finas. O 2,5 fica no meio. Até 28/11/2026 o padrão era `2 · SDF + 2` (raio
    4), e os túneis engoliam os geodos (ver a
    [Calibração](#calibração-do-raio-e-do-segundo-ca)).
11. O túnel é um só e **afina de forma gradual** do geodo maior para o menor.
    O raio é interpolado em linha reta ao longo do segmento, e um voxel é
    escavado quando a distância dele até o segmento é no máximo o raio no
    ponto do segmento mais próximo dele. As pontas saem arredondadas.

### Segundo CA

12. Calcula o SDF do volume com os geodos e os túneis. É o **SDF cru**, sem
    log e sem limiar.
13. Roda o CA de novo. A matriz inicial são **os geodos com os túneis já
    escavados**, e o peso é o SDF da etapa 12. O peso positivo mantém geodos e
    túneis, e o CA aglomera em volta deles. Não precisa criar nada do zero.
    - Borda `nearest` e peso no modo `completo`.
    - **A mesma sensibilidade e as mesmas iterações do primeiro CA** (10 e
      12), para não ter duas sensibilidades diferentes. Uma sensibilidade
      maior (11) limpa mais o lixo, mas solta parte da rede.
    - **Mudança de 28/11/2026.** Até ali os túneis entravam só pelo peso, e a
      matriz inicial tinha só os geodos. Desse jeito, um túnel mais fino que
      raio 4 não chega a abrir: com raio 2,5, só de 3 a 14% dos nós da rede se
      ligam, em qualquer sensibilidade de 9 a 12. Escavado, ele abre com
      qualquer raio a partir de 2,5. O teste
      `test_tunel_fino_so_abre_se_entrar_escavado` mostra a diferença. O
      resultado grava o que entrou no segundo CA em `inicial_segundo`; os
      resultados 001 a 005 são do jeito antigo (`geodos`).

## Como rodar

No menu, escolha **1** para gerar uma caverna com geodos e **2** para selecionar
e plotar um resultado gravado. Use **0** para sair.

```bash
uv run --locked poe menu-ca-geodos                 # gerar e plotar
uv run --locked poe plot-ca-geodos 1 progressao    # plotar direto um resultado
uv run --locked poe plot-ca-geodos 1 final         # só a caverna final
uv run --locked poe sdf src/cavegen/tools/ca_geodes/results/result_001.npz   # SDF do resultado
uv run --locked --extra test poe test-um tests/test_ca_geodes.py          # conferir as regras
```

Uma caverna `64³` sai em pouco mais de 1 s. As seeds vão para `seeds/`, os resultados
para `results/` e as figuras para `plots/`, todos fora do Git.

| Arquivo | O que faz |
|---|---|
| `generator.py` | As 13 etapas (`gerar_caverna`) |
| `results.py` | Grava e lê `seed_000.npz` e `result_000.npz` |
| `plot.py` | A figura da progressão, com controle deslizante, e a caverna final |
| `menu.py` | Menu de terminal, como o do CA |
| `tests/test_ca_geodes.py` | Testes das regras, na suíte do projeto |

O `result_000.npz` guarda o volume final em `matrix`, a saída do primeiro CA
(`primeiro`), os túneis (`tuneis`), os rótulos e centros dos geodos, a rede e
os parâmetros. O SDF não é gravado: a leitura recalcula da saída do primeiro CA.

### Progressão no plot

O controle deslizante passa por seis etapas. A câmera fica onde você deixou.

1. Os geodos (só a casca) e o centro de cada um. O hover mostra o SDF máximo,
   o raio do túnel e o tamanho.
2. Sources, targets e as ligações iniciais. Os targets isolados aparecem
   marcados com x.
3. O veio central numerado de cima para baixo, com o resto apagado.
4. Tudo conectado, com as ligações dos soltos tracejadas.
5. Os túneis escavados junto com os geodos: o volume que vira o peso.
6. A caverna final, saída do segundo CA.

## Decisões de implementação

Pontos em que a ideia deixava margem, resolvidos no código. Todos podem ser
trocados em `generator.py`.

- **As funções da `random_walk_points` entram sem mudança.** `construir_veio_central`
  e `ligar_soltos` recebem uma função `caminhar_entre`; aqui ela devolve só as
  duas pontas do segmento.
- **Uma seed só para tudo.** O mesmo `numpy_rng(seed)` sorteia a matriz inicial
  e depois a divisão em source e target. A matriz sai igual à que o
  `generate_seed_matrix` do CA daria com a mesma seed.
- **O geodo é `borda | interno` do flood fill**, rotulado com conectividade 6.
  Assim um buraco fechado dentro de um geodo entra nele.
- **Túnel cruzando outro geodo só é contado.** Para cada túnel ficam gravados
  os geodos que ele atravessa além dos dois que liga.
- **O desempate do centro é exato.** A distância ao centroide é comparada ao
  quadrado, em inteiros, para um empate exato não virar diferença de
  arredondamento.
- **O peso da etapa 12 usa o flood fill**, como as etapas 2 e 3. Por isso a
  rocha cercada de vazio conta como interno e fica positiva: são de 11 a 22
  voxels por caverna com proporção 0,25. Passar o resultado pelo `sdf.py` dá
  um campo um pouco diferente, porque lá o volume de um gerador é classificado
  por erosão, e a rocha cercada fica negativa (ver o README do `sdf/`).
- **A escavação é na própria grade.** O `voxelizar` do RW reescala a caverna e
  desalinharia os túneis dos geodos.
- **O túnel não sai da grade.** Ele é recortado na parede.

## Calibração do raio e do segundo CA

"Nós juntos" é a fração dos nós da rede que terminam no mesmo pedaço da
caverna final. "Túnel aberto" é a fração dos voxels de túnel que o segundo CA
deixou vazios. "Fora" é a fração do vazio final que fica fora de geodos e
túneis, ou seja, o quanto o segundo CA aglomera em volta deles.

### Regra atual: túneis escavados na matriz inicial

Medida em 28/11/2026, grade `64³`, proporção 0,22, primeiro CA no padrão,
segundo CA com sensibilidade 10, seeds 0 a 7:

| raio (mediano) | iterações do segundo CA | nós juntos (mín) | pedaços | geodos + túneis | caverna final | fora |
|---|---|---|---|---|---|---|
| SDF + 1 (2,0) | 12 | 0,96 (0,86) | 6 | 1,9% | 2,8% | 0,33 |
| **SDF + 1,5 (2,5)** | **12** | **1,00 (1,00)** | **6** | **2,8%** | **4,6%** | **0,39** |
| SDF + 1,5 (2,5) | 40 | 1,00 (1,00) | 6 | 2,8% | 5,2% | 0,47 |
| SDF + 2 (3,0) | 12 | 1,00 (1,00) | 6 | 3,8% | 6,3% | 0,39 |
| SDF + 2,5 (3,5) | 12 | 1,00 (1,00) | 6 | 5,1% | 8,1% | 0,37 |
| 2 · SDF + 2 (4,0) | 12 | 1,00 (1,00) | 6 | 6,8% | 10,4% | 0,35 |

Com os túneis escavados, a rede se liga inteira a partir do raio 2,5, e 12
iterações bastam. O padrão é o menor raio que liga tudo. Os pedaços que
sobram são os targets isolados. No túnel da largura do geodo, testado nas
prévias com `max(SDF + 0,5; 1,5)`, sensibilidade 10 também liga tudo, mas o
Felipe achou o túnel fino demais. Com sensibilidade 11 o segundo CA limpa
mais (fora de 0,09 a 0,12), mas liga só de 65% a 79% dos nós.

### Histórico: túneis só pelo peso (até 28/11/2026)

Medida em 28/11/2026, grade `64³`, seeds 0 a 4 (0 a 3 na última tabela),
quando o segundo CA partia só dos geodos e os túneis entravam só pelo peso.

Com o raio do primeiro padrão (escala 1, acréscimo 1), proporção 0,25:

| sensibilidade | iterações | nós juntos | túnel aberto | vazio fora de geodos e túneis |
|---|---|---|---|---|
| 8 | 45 | — | 100% | 78% do vazio final |
| 10 | 12 | — | 34% | 19% |
| 10 | 40 | 0,38 | 63% | 41% |
| 12 | 45 | — | 3% | 1% |

O traço é combinação em que a fração de nós juntos não foi medida.

Com sensibilidade 8 o túnel abre, mas o CA espalha vazio por toda parte. Com
12 ou mais ele fecha até os geodos. O ajuste ficou no raio:

| raio | sensibilidade | iterações | nós juntos (proporção 0,25) | nós juntos (0,22) |
|---|---|---|---|---|
| 1 · SDF + 1 | 10 | 40 | 0,38 | 0,08 |
| 1 · SDF + 2 | 10 | 40 | 0,91 | 0,14 |
| 2 · SDF + 2 | 10 | 20 | 0,93 | 0,18 |
| **2 · SDF + 2** | **10** | **40** | **0,99** | **0,53** |
| 2 · SDF + 2 | 9 | 40 | 1,00 | 0,92 |

**O dilema que ficou: ligar bem a rede deixa a caverna grande.** Com
proporção 0,25 há uns 90 túneis num cubo de 64, e só geodos e túneis já ocupam
39% da grade. O segundo CA aglomera em volta e a caverna final passa de 55%:

| proporção | raio | sensibilidade, iterações | nós juntos | geodos + túneis | caverna final |
|---|---|---|---|---|---|
| 0,25 | 2 · SDF + 2 | 10, 40 | 0,99 | 39% da grade | 60% |
| 0,25 | 2 · SDF + 2 | 11, 40 | 0,92 | 39% | 44% |
| 0,25 | 1,5 · SDF + 1,5 | 10, 40 | 0,93 | 25% | 41% |
| 0,25 | 1 · SDF + 2 | 10, 40 | 0,92 | 22% | 37% |
| 0,23 | 2 · SDF + 2 | 10, 40 | 0,84 | 15% | 20% |
| 0,23 | 1,5 · SDF + 1,5 | 10, 40 | 0,22 | 9% | 9% |

Com menos geodos (0,23) a caverna ficava com uns 20% de vazio, mas parte da
rede não se ligava. Esse dilema acabou quando os túneis passaram a entrar
escavados: com 0,22 e raio 2,5 a rede se liga inteira e a caverna fica com
uns 5% de vazio.

Também foi testado, só pelo peso, o túnel da largura do geodo: com raio
`max(SDF + 0,5; 1,5)` ou `max(SDF; 1)`, só de 3 a 11% dos nós se ligavam com
proporção 0,22 ou 0,23, em qualquer sensibilidade de 9 a 12.

## Rodadas de resultados

Os resultados foram gerados em quatro rodadas, de 28 a 29/11/2026. Cada
rodada mudou alguma coisa em relação à anterior, e o Felipe avaliou as
figuras de cada uma. As figuras ficam em `plots/result_00N_progressao.html` e
`plots/result_00N_final.html`. O que entrou na matriz inicial do segundo CA
fica gravado no resultado, em `inicial_segundo`: `geodos` (túneis só no peso)
ou `geodos+tuneis` (túneis escavados).

Resumo das quatro rodadas:

| rodada | resultados | proporção | raio do túnel | segundo CA | túneis no segundo CA | avaliação do Felipe |
|---|---|---|---|---|---|---|
| 1 | 001 a 005 | 0,25 (001 a 003), 0,22 (004), 0,23 (005) | `2 · SDF + 2` (4) | s=10, 40 iterações | só no peso | 001 a 003 viraram um bloco; 004 muito bom; 005 bacana, mas inesperado |
| 2 | prévias, fora da pasta | 0,22 e 0,23 | `max(SDF + 0,5; 1,5)` (1,5) | s=10 ou 11, 40 iterações | escavados | bons caminhos, mas túneis finos demais |
| 3 | 006 a 011 | 0,22 | `SDF + 1,5` (2,5) | s=10, 12 iterações | escavados | relativamente bons, alguns caminhos bons e alguns formatos estranhos |
| 4 | 012 a 019 | 0,22 | `2 · SDF + 2` (4) | s=10, 40 iterações | só no peso | ótimos, parecidos com as cavernas pequenas usadas no projeto; 016 a 018 saíram em duas cavernas separadas |

Em todas as rodadas, o primeiro CA usou sensibilidade 10, 12 iterações e
borda zeros. O raio entre parênteses é o típico, com o SDF máximo de 1 da
maioria dos geodos.

### Rodada 1: a primeira implementação (001 a 005)

**O que foi feito.** As 13 etapas com os padrões calibrados na hora: raio
`2 · SDF + 2` e segundo CA com sensibilidade 10 e 40 iterações, partindo só dos
geodos, com os túneis no peso. A proporção variou para ver o efeito da
quantidade de geodos.

| resultado | seed | proporção | geodos | nós na rede | targets isolados | túneis | cruzam outro geodo | caverna final | pedaços | nós da rede juntos |
|---|---|---|---|---|---|---|---|---|---|---|
| 001 | 1 | 0,25 | 110 | 92 | 18 | 92 | 46 | 59,4% | 6 | 90 de 92 |
| 002 | 2 | 0,25 | 104 | 84 | 20 | 83 | 45 | 58,6% | 6 | 84 de 84 |
| 003 | 3 | 0,25 | 121 | 96 | 25 | 95 | 40 | 61,9% | 5 | 96 de 96 |
| 004 | 1 | 0,22 | 22 | 16 | 6 | 15 | 2 | 6,8% | 9 | 12 de 16 |
| 005 | 2 | 0,23 | 46 | 38 | 8 | 37 | 5 | 24,1% | 7 | 36 de 38 |

**Avaliação.** De 001 a 003 juntou uma grande quantidade de voxels num bloco:
não formou corredores. O 004 ficou muito bom, com alguns fragmentos soltos de
fora. O 005 deu um resultado bacana, mas não o esperado, talvez único; não dá
para saber se foi sorte.

**Por que o bloco.** Com 0,25 há uns 110 geodos, com os centros ligados a uns
12 voxels um do outro, e túneis de raio 4. Os túneis se sobrepõem, e só
geodos e túneis já ocupam uns 40% da grade. O SDF fica positivo numa região
contínua, e o segundo CA aglomera tudo. No 004, com 22 geodos, os centros
ligados ficam a uns 16 voxels e os túneis não se encostam. Ainda assim, os
túneis somam 14 vezes o volume dos geodos, porque o geodo típico tem só uns 3
voxels de largura.

### Rodada 2: túneis da largura do geodo (prévias)

**O que foi mudado.** O Felipe pediu túneis que não fossem mais grossos que os
geodos e um segundo CA mais sensível para limpar o lixo. Só pelo peso, um
túnel tão fino não abre (de 3 a 10% dos nós ligados), então as prévias
escavaram os túneis na matriz inicial do segundo CA. Raio `max(SDF + 0,5;
1,5)`, sensibilidade 10 ou 11.

As quatro prévias ficaram no scratchpad da sessão, fora da pasta da tool:

| prévia | seed, proporção | segundo CA | caverna final | pedaços | nós da rede juntos |
|---|---|---|---|---|---|
| a | 1, 0,22 | s=10 | 2,2% | 7 | 16 de 16 |
| b | 1, 0,22 | s=11 | 1,2% | 3 | 11 de 16 |
| c | 2, 0,23 | s=10 | 6,2% | 8 | 38 de 38 |
| d | 2, 0,23 | s=11 | 4,0% | 6 | 34 de 38 |

**Avaliação.** Formaram caminhos bons de verdade. Mas os túneis ficaram finos
demais: os geodos viraram pontas grossas ligadas por linhas finas. E usar no
segundo CA uma sensibilidade diferente da do primeiro talvez não seja bom.

### Rodada 3: túneis um pouco mais grossos, mesmos parâmetros nos dois CAs (006 a 011)

**O que foi mudado.** A regra atual: proporção 0,22 (como o 004), raio `SDF +
1,5` (2,5, entre o 1,5 das prévias e o 4 da rodada 1), túneis escavados na
matriz inicial, e os dois CAs com sensibilidade 10 e 12 iterações. Com os
túneis escavados, 12 iterações bastam.

| resultado | seed | geodos | nós na rede | targets isolados | túneis | cruzam outro geodo | caverna final | pedaços | nós da rede juntos |
|---|---|---|---|---|---|---|---|---|---|
| 006 | 1 | 22 | 16 | 6 | 15 | 1 | 3,8% | 7 | 16 de 16 |
| 007 | 2 | 26 | 22 | 4 | 21 | 1 | 6,1% | 5 | 22 de 22 |
| 008 | 3 | 23 | 20 | 3 | 19 | 0 | 5,5% | 3 | 20 de 20 |
| 009 | 4 | 23 | 17 | 6 | 17 | 1 | 4,6% | 6 | 17 de 17 |
| 010 | 5 | 25 | 20 | 5 | 19 | 1 | 4,7% | 5 | 20 de 20 |
| 011 | 6 | 23 | 16 | 7 | 15 | 0 | 4,7% | 8 | 16 de 16 |

O 006 é a mesma seed e a mesma proporção do 004 (usa a mesma `seed_004`). Os
pedaços além do principal são exatamente os targets isolados.

**Avaliação.** Relativamente bons: alguns caminhos bons, e outros com formatos
meio estranhos.

### Rodada 4: o 004 em outras seeds (012 a 019)

**O que foi mudado.** O Felipe quis resultados mais parecidos com o 004 e
pediu para repetir os parâmetros dele em outras seeds, inclusive a grossura
dos túneis, para ver se o 004 foi sorte. Para isso, a regra antiga voltou como
opção: `tuneis na inicial = 0` no menu, `tuneis_na_inicial=False` no código.
Com seed 1, ela reproduz o 004 idêntico. O padrão continua a regra da rodada 3.

| resultado | seed | geodos | targets isolados | túneis | cruzam outro geodo | caverna final | pedaços | dois maiores pedaços (voxels) | nós da rede juntos |
|---|---|---|---|---|---|---|---|---|---|
| 004 | 1 | 22 | 6 | 15 | 2 | 6,8% | 9 | — | 12 de 16 |
| 012 | 2 | 26 | 4 | 21 | 1 | 10,0% | 10 | 23.116 e 1.466 | 13 de 22 |
| 013 | 3 | 23 | 3 | 19 | 0 | 8,9% | 9 | 16.173 e 4.193 | 9 de 20 |
| 014 | 4 | 23 | 6 | 17 | 1 | 6,6% | 10 | 13.530 e 3.408 | 11 de 17 |
| 015 | 5 | 25 | 5 | 19 | 1 | 9,8% | 5 | 25.485 e 108 | 19 de 20 |
| 016 | 6 | 23 | 7 | 15 | 0 | 5,9% | 15 | 7.797 e 7.234 | 6 de 16 |
| 017 | 7 | 18 | 4 | 13 | 1 | 6,0% | 10 | 9.745 e 4.636 | 5 de 14 |
| 018 | 8 | 21 | 5 | 15 | 2 | 6,1% | 12 | 7.554 e 7.146 | 5 de 16 |
| 019 | 9 | 23 | 6 | 16 | 3 | 7,3% | 8 | 9.582 e 9.103 | 8 de 17 |

**Avaliação.** Resultados ótimos, muito parecidos com as cavernas pequenas que
o projeto tem usado. A exceção são 016 a 018, que saíram como duas cavernas
separadas, sem conexão entre elas.

**Por que 016 a 018 se partiram.** Não foi uma mudança de parâmetro: os oito
resultados da rodada usam exatamente os mesmos. Foi o número de iterações do
segundo CA. Com os túneis só no peso, o túnel começa como rocha, e o vazio
entra nele pelas duas pontas, avançando a cada iteração. Com 40 iterações o
segundo CA ainda não tinha terminado: nas 10 últimas, ele ainda mudava de 3 a
4 mil células. A maioria dos túneis que não ligam está aberta só de 34% a 64%:
as duas pontas cresceram, mas não se encontraram no meio. No 018, dois deles
nem começaram a abrir (1%). São em geral os túneis mais longos: no 016, os que
não ligam têm de 17 a 34 voxels, e os que ligam, uns 13. Quando um deles é o
único caminho entre duas partes da rede, a caverna sai em duas metades.

Rodando de novo as mesmas seeds com mais iterações no segundo CA:

| seed | iterações | nós da rede juntos | pedaços | caverna final | células que mudaram nas 10 últimas iterações |
|---|---|---|---|---|---|
| 6 (016) | 40 | 6 de 16 | 15 | 5,9% | 4.211 |
| 6 | 80 | 15 de 16 | 9 | 11,1% | 3.008 |
| 6 | 160 | 16 de 16 | 8 | 12,0% | 0 |
| 7 (017) | 40 | 5 de 14 | 10 | 6,0% | 3.243 |
| 7 | 80 | 13 de 14 | 5 | 9,4% | 661 |
| 7 | 160 | 13 de 14 | 5 | 9,5% | 0 |
| 8 (018) | 40 | 5 de 16 | 12 | 6,1% | 3.657 |
| 8 | 80 | 13 de 16 | 8 | 8,9% | 1.129 |
| 8 | 160 | 13 de 16 | 7 | 9,2% | 0 |

Com 160 iterações o CA estabiliza, e as duas metades se ligam. O preço é a
caverna crescer: de 6% para 9% a 12% de vazio. Então o 004 foi em parte
sorte: os túneis dele eram curtos o bastante para abrir em 40 iterações.

## Ocorrências a decidir

Situações que a regra atual cobre de forma provisória e que precisam de uma
decisão futura:

- **Target isolado.** Um geodo target que nenhuma source alcançou fica como
  vazio isolado, sem túnel. Com o padrão (0,22) são de 3 a 7 por caverna, e
  com a regra atual eles são exatamente os pedaços soltos da caverna final.
  Com 0,25 eram de 18 a 25.
- **Túnel que atravessa um terceiro geodo.** Por enquanto nada muda: o geodo
  atravessado não passa a contar como ligado na rede. Com o padrão (0,22) é
  raro, de 0 a 1 túnel por caverna. Com proporção 0,25, **quase metade dos
  túneis** (40 a 46 de 83 a 95) cruzava outro geodo, e com 0,23, de 2 a 5. A contagem usa o túnel inteiro, com as pontas
  arredondadas: nos resultados 001 a 003, de 10 a 13 desses túneis só
  "cruzam" porque a meia esfera da ponta encosta num geodo vizinho. Se a
  decisão for contar só o trecho entre os dois centros, ficam 33 de 92, 35 de
  83 e 29 de 95 (de 31% a 42%).

## Geodos por proporção inicial

Medido em 28/11/2026 com sensibilidade 10, 12 iterações, borda zeros e grade
`64³`. A matriz inicial foi sorteada por `numpy_rng(seed)`, seeds 0 a 9 (0 a 4
nas colunas de SDF e tamanho). Geodo é componente do vazio com conectividade 6.

| proporção inicial | geodos (mín / mediana / máx) | vazio (mediana) | SDF máximo de um geodo | tamanho mediano |
|---|---|---|---|---|
| 0,18 | 0 | 0 | — | — |
| 0,20 | 2 / 3 / 4 | ~100 | 1 a 2 | 19 a 43 voxels |
| 0,22 | 18 / 23 / 26 | ~1.000 | 1 a 2 | 28 a 37 voxels |
| 0,23 | 38 / 49 / 56 | 3.167 | — | — |
| 0,24 | 68 / 83 / 93 | 8.004 | — | — |
| 0,25 | 91 / 109 / 121 | 19.593 | 1 a 4,6 | 60 a 78 voxels |
| `seed_002` (resultado 17) | 94 | 19.498 | 1 a 4,6 | 88 voxels |

Com a mesma configuração e borda `nearest` (seeds 0 a 9), saem mais geodos, e
boa parte deles encosta na parede da grade:

| proporção inicial | geodos, zeros (mediana) | encostam na parede, zeros | geodos, `nearest` (mediana) | encostam na parede, `nearest` |
|---|---|---|---|---|
| 0,22 | 23 | 0 | 76 | 58 |
| 0,24 | 83 | 2 | 159 | 99 |
| 0,25 | 109 | 5 | 168 | 105 |

Com `nearest`, o vazio que chega na beirada continua do lado de fora, então
esses geodos são pedaços cortados pela caixa, com o centro puxado para a
parede. Por isso o primeiro CA fica com zeros.

O que a medição mostra:

- **A proporção é o botão principal.** De 0,20 a 0,25 o número de geodos vai
  de ~3 para ~109, e com 0,18 o CA apaga tudo. Seeds diferentes com a mesma
  proporção dão contagens próximas.
- **Os geodos são blocos maciços de vazio.** O flood fill não achou rocha
  fechada em nenhum caso, então cada geodo é exatamente um componente do vazio,
  e a etapa 3 não junta pedaços.
- **Quase todo geodo tem interno.** Só de 0 a 3 por grade têm `SDF_max = 0`.
  O SDF máximo típico é 1, então, com o raio padrão, a maioria dos túneis sai
  com raio 2,5. Nenhuma configuração do primeiro CA testada deu geodos maiores:
  as que abrem mais vazio (sensibilidade 9, ou proporção 0,28 com 20
  iterações) deixam de gerar geodos e formam um componente gigante.
- **O CA ainda muda na iteração 12.** Ele não estabilizou, então mudar o
  número de iterações também muda os geodos.
- **A `seed_002` do CA não pode ser recriada por número.** Ela foi gravada
  pelo menu do CA sem seed fixa. A tool sorteia uma matriz nova com a mesma
  proporção.

## Em aberto

- **Nome da tool:** provisório.
- **Qual regra fica como padrão.** Hoje o padrão é a da rodada 3 (túneis
  escavados, raio 2,5, 12 iterações), que liga a rede inteira em todas as
  seeds. O Felipe gostou mais da rodada 4 (túneis só no peso, raio 4), que se
  parte quando os túneis são longos. Com 160 iterações no segundo CA, a
  rodada 4 se liga, mas a caverna cresce para 9% a 12% de vazio.
- **O que fazer com os targets isolados** e com os túneis que cruzam outro
  geodo (ver [Ocorrências a decidir](#ocorrências-a-decidir)).

## Possibilidade futura (não é regra)

Achar a configuração do CA que gera geodos com um algoritmo genético, no lugar
de escolher os parâmetros à mão. Fica anotado por dar mais trabalho e não ser
obrigatório.
