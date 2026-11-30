# Experimentos de 28/11/2026 sobre as dúvidas abertas do diário

Ensaios **exploratórios**, rodados no commit `1fe2c39` (branch `CA`), em `64³`
ZYX. Não alteram o código do pacote, não passaram pelo `revisor`, não mediram
recursos e não são a coleta do benchmark. Antes de um número daqui entrar no
artigo como resultado, vale revisar o script correspondente.

| Script | Pergunta | Dúvida do diário |
|---|---|---|
| [`tubo_rw.py`](tubo_rw.py) | Um túnel mais grosso no RW procedural conecta o CA guiado? | Dia 9 |
| [`comportamento_ca.py`](comportamento_ca.py) | Quais parâmetros definem a curva de células vivas? | Dia 5 (descartada em 29/11) e, em parte, Dia 2 |
| [`grade_ga.py`](grade_ga.py), [`custo_ga.py`](custo_ga.py) | O GA acha melhor que o sorteio? Qual é o melhor ponto do espaço? | Dia 2 e pendências do GA |
| [`campeoes_ga.py`](campeoes_ga.py) | Os campeões são decalque? Formam uma caverna conectada? | Dia 8 e pendências do GA |

Execute os atalhos na raiz do repositório:

```bash
uv run --locked poe ensaio-tubo-rw
uv run --locked poe ensaio-comportamento-ca
uv run --locked poe ensaio-grade-ga 10
uv run --locked poe ensaio-custo-ga
uv run --locked poe ensaio-campeoes-ga
uv run --locked poe ensaio-escala-log
```

`ensaio-grade-ga` recebe o número de processos e grava `grade_ga.json` ao
lado dos scripts, fora do Git. `ensaio-custo-ga` lê esse arquivo.
`ensaio-grade-ga` e `ensaio-campeoes-ga` precisam das grades de
`genetico/1_entrada/` e dos campos de `genetico/2_campos/`, também fora do Git.

## 1. Túnel mais grosso no Random Walk procedural

**Método.** 10 redes (seeds 1 a 10, parâmetros padrão, 24 pontos,
`peso_angulo` 0,5) × 10 seeds do CA (1 a 10), `p = 0,5`, borda `zeros`, 4
iterações, peso = SDF da própria rede com `2 · ln(1 + |d|)`. Cada linha é a
média de 100 execuções. Componentes por faces (conectividade 6). "Cobre" e IoU
são medidos contra o tubo que gerou o peso.

| Raio (voxels) | Voxels do guia | s | Vazios | Componentes | Fração no maior | Cobre o guia | IoU com o guia | Execuções em 1 pedaço |
|---|---|---|---|---|---|---|---|---|
| 1,5 | 2.942 | 12 | 6.777 | 6,4 | 0,73 | 0,88 | 0,37 | 1% |
| 1,5 | | 13 | 1.919 | 18,0 | 0,28 | 0,47 | 0,39 | 0% |
| 2,0 | 5.004 | 12 | 9.984 | 3,3 | 0,97 | 0,95 | 0,46 | 13% |
| 2,0 | | 13 | 4.105 | 7,8 | 0,50 | 0,66 | 0,57 | 0% |
| 2,5 | 7.516 | 12 | 13.499 | 3,0 | 1,00 | 0,97 | 0,53 | 14% |
| 2,5 | | 13 | 6.811 | 2,6 | 0,85 | 0,77 | 0,68 | 22% |
| 3,0 | 10.437 | 12 | 17.352 | 3,0 | 1,00 | 0,98 | 0,58 | 11% |
| 3,0 | | **13** | 9.939 | **1,3** | 0,98 | 0,83 | 0,74 | **72%** |

Com s = 11, todos os raios dão de 12 a 13 componentes (quase todos pequenos: a
fração no maior passa de 0,99). O guia é conectado (1 componente) em todos os
raios. Referência com o Elaphes (`peso_004`, mesmas seeds do CA): 3,5
componentes em s = 11, 1,9 em s = 12 e 2,8 em s = 13.

**Leitura.** Engrossar o túnel conecta o CA guiado: de 6,4 para cerca de 3
componentes em s = 12, e de 18 para 1,3 em s = 13. Não garante uma peça só (72%
no melhor caso). O raio 3 com s = 13 também é o que mais se parece com o guia
(IoU 0,74), e o guia dele tem 3,5 vezes os voxels do guia de raio 1,5: o ganho
de conexão vem junto com um guia mais gordo e um CA mais preso a ele.

**Limites.** O Dia 9 relatou 4,6 pedaços com uma rede só e a regra antiga
(`peso_angulo` 1); os 6,4 daqui são de outra amostra e não são comparáveis
número a número. Raios acima de 3 e outras sensibilidades não foram testados.

## 2. Comportamento das células vivas

**Método.** CA básico (sem peso), sensibilidade 0 a 27, chance inicial 0,2 a
0,8 (de 0,1 em 0,1), bordas `zeros`, `ones` e `nearest`, seeds 1 a 3, 20
iterações: 588 combinações de parâmetros. Cada curva foi classificada por
regras com tolerância de 1% da grade, definidas no script (não são as do Dia 2,
que foram observadas a olho): enche, morre, cresce, cai e sobe, sobe e cai,
decai forte (perde mais da metade), decai suave, estável.

| Resultado | Valor |
|---|---|
| Combinações com a mesma classe nas 3 seeds | 580 de 588 (98,6%) |
| Pares (chance, s) com a mesma classe nas 3 bordas | 125 de 196 (64%) |
| Terminam cheias ou vazias (seed 1) | 487 de 588 (83%) |
| Enche / morre | 265 / 222 |
| Decai forte / cresce / sobe e cai / cai e sobe / decai suave | 41 / 24 / 19 / 16 / 1 |

Mapa com borda `zeros`, seed 1 (E enche, M morre, U cai e sobe, N sobe e cai,
C cresce, D decai forte, d decai suave). As sensibilidades 0 a 8 enchem e 20 a
27 morrem em todas as chances.

| chance \ s | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0,2 | U | D | M | M | M | M | M | M | M | M | M |
| 0,3 | E | U | U | D | M | M | M | M | M | M | M |
| 0,4 | E | C | C | U | D | M | M | M | M | M | M |
| 0,5 | E | C | C | C | C | d | M | M | M | M | M |
| 0,6 | E | E | C | C | C | C | N | D | M | M | M |
| 0,7 | E | E | C | C | C | N | N | N | N | M | M |
| 0,8 | E | E | C | C | C | C | N | N | N | N | N |

**Leitura.** A classe é definida por borda, chance inicial e sensibilidade; a
seed quase nunca muda. As curvas não triviais ficam numa faixa diagonal: quanto
maior a chance, maior a sensibilidade em que elas aparecem. A borda `ones`
desloca a faixa para sensibilidades mais altas.

**Limites.** A classe depende da tolerância e do número de iterações: "cresce"
em 20 passos pode terminar cheio depois. A seed igual na classe não quer dizer
caverna igual, e a qualidade visual dos grupos (Dia 2) não foi medida.

## 3. Busca exaustiva, GA e busca aleatória

**Método.** O cromossomo tem dois genes, 31 chances × 20 sensibilidades = **620
pontos**. Todos foram avaliados com o `AvaliadorCA` do pacote (log × 2,
acréscimo 1,5, Elaphes e Indian Tunnel, seeds 1 a 5, 40 iterações, borda
`nearest`). Como a nota é determinística, o GA e a busca aleatória foram depois
repetidos com 500 seeds de busca consultando essa tabela. Conferência: o
campeão do `ga_016` aparece na tabela com a mesma nota (+0,847).

450 pontos têm nota e 98 são positivos. O melhor ponto é
**`chance_inicial` 0,46, `sensibilidade` 11** (+0,848, iteração 26). O campeão
do `ga_016` (0,60 e 13, iteração 12) é o segundo, 0,0015 abaixo. Os dez
primeiros vão de +0,815 a +0,848.

| Orçamento (pedidos) | Método | Candidatos únicos | Melhor nota (média) | Percentil 10 | Achou o ótimo | Chegou ao top 10 |
|---|---|---|---|---|---|---|
| 40 | GA | 31 | 0,797 | 0,757 | 6% | 45% |
| 40 | aleatória | 39 | 0,806 | 0,758 | 6% | 47% |
| 100 | GA | 53 | 0,830 | 0,811 | 12% | 82% |
| 100 | aleatória | 92 | 0,830 | 0,809 | 15% | 81% |
| 200 | GA | 70 | 0,835 | 0,812 | 19% | 88% |
| 200 | aleatória | 171 | 0,840 | 0,819 | 28% | 96% |
| 400 | GA | 84 | 0,837 | 0,819 | 23% | 92% |
| 400 | aleatória | 295 | 0,845 | 0,837 | 45% | 100% |
| 800 | GA | 101 | 0,838 | 0,819 | 29% | 95% |
| 800 | aleatória | 450 | 0,847 | 0,847 | 69% | 100% |

**Leitura.**

- Com o **mesmo orçamento em pedidos** (a regra do protocolo atual), o sorteio
  empata ou ganha do GA.
- O GA repete muito: em 400 pedidos roda o CA para só 84 combinações. Com
  **custo parecido em execuções do CA**, GA com 400 pedidos (84 únicos) contra
  sorteio com 100 (92 únicos), o GA leva vantagem pequena: média 0,837 contra
  0,830, ótimo em 23% contra 15%, top 10 em 92% contra 81%.
- Com 620 pontos, **a busca exaustiva é viável** (pelos 6,1 s por candidato do
  README do GA, cerca de 1 h em série) e dá a resposta exata. Para dois genes,
  o GA não é necessário.

**Limites.** Vale para este alvo, estas cavernas e estas seeds. O acréscimo do
alvo continua em aberto, e mudar o acréscimo muda a tabela. As diferenças entre
os primeiros colocados são da ordem da variação entre seeds. Os parâmetros do
próprio GA não foram ajustados. Um espaço com mais genes pode inverter a
conclusão.

## 4. Os campeões formam caverna?

**Método.** Cada configuração rodou nas 10 seeds reservadas (101 a 110). IoU
médio dos 45 pares de seeds; componentes por faces; "cobre" é a fração dos
voxels com peso ≥ 0 (borda e interno) que ficaram vazios.

| Configuração (chance, s) | Caverna | Iteração | Nota (pior seed) | Vazios | Componentes | Cobre | IoU entre seeds |
|---|---|---|---|---|---|---|---|
| ótimo da grade (0,46; 11) | Elaphes | 26 | 0,835 (0,777) | 1.963 | 1,0 | 0,94 | 0,63 |
| | Elaphes | 40 | 0,831 (0,775) | 1.949 | 1,0 | 0,94 | 0,63 |
| | Indian Tunnel | 26 | 0,853 (0,795) | 2.372 | 1,0 | 0,92 | 0,70 |
| | Indian Tunnel | 40 | 0,845 (0,749) | 2.340 | 1,0 | 0,91 | 0,69 |
| campeão `ga_016` (0,60; 13) | Elaphes | 12 | 0,858 (0,785) | 1.781 | 1,0 | 0,93 | 0,64 |
| | Elaphes | 40 | cortado | 162 | 1,0 | 0,15 | 0,84 |
| | Indian Tunnel | 12 | 0,886 (0,869) | 2.209 | 1,0 | 0,94 | 0,75 |
| | Indian Tunnel | 40 | cortado | 304 | 1,0 | 0,23 | 0,94 |
| 9º do `ga_016` (0,56; 12) | Elaphes | 40 | | 1.818 | 1,2 | 0,88 | 0,67 |
| | Indian Tunnel | 40 | | 1.787 | 1,0 | 0,85 | 0,89 |

**Leitura.**

- Nas iterações escolhidas, as cavernas são **uma peça só**, cobrem de 92% a 94%
  da forma e variam com a seed (IoU 0,63 a 0,75, contra 0,92 a 0,96 no decalque
  de `ga_001` e `ga_002`, medido com outro alvo).
- **(0,46; 11) é estável**: na iteração 40 continua com nota, vazio e cobertura
  quase iguais aos da iteração 26. Os campeões de `ga_015` e `ga_016` eram
  passos de transição, e nenhuma das duas chegou a avaliar (0,46; 11).
- Nas seeds reservadas, (0,60; 13) tem nota maior que o ótimo da grade na sua
  iteração, mas morre se o CA continuar. A escolha entre os dois é entre nota
  num passo e regra que se estabiliza.

**Limites.** A forma-alvo vem da grade de **parede** das cavernas reais, e o
peso e o alvo são o mesmo campo. A nota e a cobertura medem aderência a ele,
não semelhança com o vazio de uma caverna real, nem generalização para uma
caverna fora da busca.

## 5. O algoritmo do cálculo das distâncias

Não é um experimento, é leitura de código. O `distance_transform_edt` do SciPy
1.18.0 chama `euclidean_feature_transform`, e a fonte em C
([`ni_morphology.c`](https://github.com/scipy/scipy/blob/v1.18.0/scipy/ndimage/src/ni_morphology.c))
cita o algoritmo de C. R. Maurer Jr., R. Qi e V. Raghavan, *A linear time
algorithm for computing exact euclidean distance transforms of binary images in
arbitrary dimensions*, IEEE TPAMI 25, 265–270, 2003. O algoritmo monta um
diagrama de Voronoi parcial, uma dimensão por vez, e descarta os pontos
candidatos que não podem ser o mais próximo de nenhuma célula da linha. O
artigo original ainda precisa ser lido antes de ser citado.

## 6. SDF cru, log × 1 e log × 2 como peso

**Método.** [`escala_log.py`](escala_log.py): Elaphes (`peso_001`, o SDF cru,
fora do Git), seeds 1 a 10, `p = 0,5`, borda `zeros`, 3 iterações. IoU e
cobertura contra os voxels com SDF ≥ 0 da grade de parede. "Alcance" é a maior
distância à borda da parede em que sobrou um voxel vazio.

| s | Peso | Vazios | Componentes | Cobre | IoU | Alcance |
|---|---|---|---|---|---|---|
| 11 | cru | 4.454 | 1,2 | 0,99 | 0,24 | 5,0 |
| 11 | log × 1 | 57.785 | 123,2 | 0,99 | 0,02 | 57,5 |
| 11 | log × 2 | 5.472 | 16,8 | 0,99 | 0,19 | 15,9 |
| 12 | cru | 2.689 | 1,3 | 0,94 | 0,37 | 4,1 |
| 12 | log × 1 | 16.515 | 183,0 | 0,93 | 0,06 | 53,9 |
| 12 | log × 2 | 2.375 | 6,4 | 0,89 | 0,39 | 8,9 |
| 13 | cru | 1.356 | 2,6 | 0,72 | 0,47 | 3,1 |
| 13 | log × 1 | 3.618 | 62,6 | 0,69 | 0,19 | 48,1 |
| 13 | log × 2 | 980 | 4,7 | 0,63 | 0,49 | 4,3 |

**Leitura.** A escala 2 é claramente melhor que a 1. Contra o SDF cru, estas
medidas não mostram vantagem clara: a IoU é parecida em s = 12 e 13 e o log × 2
se parte em mais componentes. Se o ganho do log × 2 sobre o cru for de detalhe
ou textura, falta uma medida ou uma comparação visual que o mostre.

**Limites.** Uma caverna, uma chance inicial e três sensibilidades; a IoU é
diagnóstica, contra a grade de parede.
