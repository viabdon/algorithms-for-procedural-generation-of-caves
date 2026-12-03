# Guia intuitivo do piloto das GANs de cavernas

> **Documento complementar.** Os exemplos numéricos e as propostas abaixo acompanham o piloto da semente de treino 17. [Fontes para a escrita](../README.md)

No fold `holdout_carste`, o controle que repete os recortes de treino obteve
**1,488**, seguido pela GAN de ocupação (**1,776**) e pela GAN SDF (**2,101**).
Menor é melhor. A maior vantagem do controle veio da conectividade, uma
propriedade compartilhada pelos recortes de treino e de teste. As GANs
produziram máscaras inéditas em relação ao treino na grade avaliada. A
igualdade voxel a voxel é um diagnóstico separado do escore. [Relatório do
piloto](gan-piloto-holdout-carste.md) · [Registro
numérico](../../auditoria/gan/holdout_carste/piloto-semente-17.json)

## Quais volumes entraram na comparação

Todas as máscaras têm `64³` voxels com 16 cm de aresta. Elas representam o
ar inferido após o fechamento dos recortes. Quando a voxelização original
excedia a grade, foi usada a janela de ar registrada no manifesto.

| Partição | Recortes | Uso |
| --- | ---: | --- |
| Treino | 12 de Archamps e 17 de Cascade de Môtiers | Treinar as GANs, fornecer as máscaras do controle e calcular as escalas dos descritores |
| Validação | 8 de Markov Spodmol | Escolher o checkpoint de cada variante |
| Teste | 4 de Madeleine, 3 de Rupt du Puits e 8 de Vallorbe | Comparar as 259 saídas de cada GAN e as 259 do controle |

O controle percorreu as 29 máscaras de treino na ordem do manifesto. Foram oito
voltas completas e mais uma ocorrência dos primeiros 27 recortes. Assim, cada
entrada aparece oito ou nove vezes. A avaliação compara cada conjunto de saídas
com o mesmo conjunto de 15 recortes de teste. No agregado, cada recorte de
teste tem o mesmo peso, de modo que Vallorbe responde por oito das 15
observações. Em Markov Spodmol, a validação selecionou os passos 4.500 para
ocupação e 2.250 para SDF. [Manifesto do
fold](../../auditoria/gan/holdout_carste/splits.json) · [Construção do
controle](../../../src/cavegen/training/evaluate_gan.py)

## Como o escore é calculado

Cada volume fornece cinco valores. Os três primeiros são a fração de voxels
de ar, o número de componentes de ar por adjacência de faces e a fração do
ar no maior componente. Os outros dois são a média e o máximo da distância
euclidiana de cada voxel de ar ao sólido mais próximo. Essas distâncias
são medidas em voxels, com o exterior da grade tratado como sólido. Elas
caracterizam a espessura interna dos recortes.

Para cada descritor, a distância de Wasserstein de ordem 1 mede o deslocamento
necessário para ajustar a distribuição das saídas à do teste. Com duas listas
de mesmo tamanho, ela é a média das diferenças absolutas entre os valores
ordenados. O código admite tamanhos diferentes, como 259 saídas e 15
referências. Cada distância é dividida pelo maior valor entre o desvio-padrão
populacional do descritor no treino e o piso correspondente. Os pisos, na
ordem acima, são `0,01`, `1`, `0,1`, `1` e `1`. No piloto, as escalas
efetivas foram aproximadamente `0,017089`, `1`, `0,1`, `1` e `1,602289`.

O escore soma a média das cinco distâncias normalizadas, a divergência de
Jensen–Shannon em nats e a fração de máscaras degeneradas. A divergência
compara as frequências dos 256 padrões binários possíveis de `2³` voxels,
contando todas as janelas válidas de cada conjunto. O histograma de cada lado
é normalizado, recebe uma suavização de `1e-6` por padrão e é renormalizado.
A degeneração inclui máscaras inteiramente sólidas ou abertas. Se uma
distância ao sólido estiver indefinida, seu valor entra como zero no cálculo
de Wasserstein, e a máscara entra na fração degenerada. O escore resume
distribuições marginais e padrões locais. Cópias, quase cópias e duplicatas
são investigadas com outras medidas. [Implementação do
escore](../../../src/cavegen/training/gan_evaluation.py) · [Transformada de
distância](../../../src/cavegen/metrics/morphology.py)

### Exemplo com dois recortes por conjunto

| Descritor | Teste | Controle de cópia | GAN | Escala |
| --- | --- | --- | --- | ---: |
| Fração de ar | 4%, 6% | 2%, 4% | 4%, 6% | 1 ponto percentual |
| Número de componentes | 1, 1 | 1, 1 | 2, 3 | 1 |
| Fração do ar no maior componente | 100%, 100% | 100%, 100% | 90%, 80% | 0,10 |

O controle tem distâncias normalizadas `2`, `0` e `0`. As máscaras
inéditas da GAN têm distâncias `0`, `1,5` e `1,5`. Mantendo iguais os
outros termos, esses três descritores acrescentam **0,40** ao escore do
controle e **0,60** ao da GAN, pois a soma é dividida pelos cinco descritores
do escore. Nesse exemplo, a GAN acerta a quantidade de ar e fica atrás no
agregado por fragmentá-lo.

## Quanto cada termo contribuiu no piloto

| Termo no teste agregado | Controle | Ocupação | SDF |
| --- | ---: | ---: | ---: |
| Fração de ar, Wasserstein normalizada | **3,728944** | 3,787646 | 4,284903 |
| Número de componentes, Wasserstein normalizada | **0** | 1,069498 | 1,490347 |
| Fração do ar no maior componente, Wasserstein normalizada | **0** | 0,711873 | 0,825818 |
| Distância média do ar ao sólido, Wasserstein normalizada | 1,084196 | **0,985045** | 1,155507 |
| Distância máxima do ar ao sólido, Wasserstein normalizada | 2,573391 | **2,270114** | 2,671649 |
| Divergência dos padrões locais, em nats | **0,010769** | 0,011316 | 0,015152 |
| Fração degenerada | 0 | 0 | 0 |
| **Escore final** | **1,488075** | **1,776151** | **2,100797** |

Os termos das GANs constam do registro compacto. Os do controle foram
transcritos das duas exportações completas `evaluation.json`, que registram
o mesmo controle. Seus caminhos de execução e hashes SHA-256 estão na
[auditoria da semente 17](../../auditoria/gan/holdout_carste/piloto-semente-17.json).

Cada linha de Wasserstein é dividida por cinco antes de entrar no escore.
A tabela abaixo usa os valores completos antes do arredondamento. Sinal
positivo indica que o termo elevou o escore da GAN em relação ao controle.

| Contribuição à diferença | Ocupação − controle | SDF − controle |
| --- | ---: | ---: |
| Fração de ar | +0,0117 | +0,1112 |
| Número de componentes | +0,2139 | +0,2981 |
| Fração do ar no maior componente | +0,1424 | +0,1652 |
| Distância média ao sólido | −0,0198 | +0,0143 |
| Distância máxima ao sólido | −0,0607 | +0,0197 |
| Padrões locais | +0,0005 | +0,0044 |
| Degeneração | 0 | 0 |
| **Diferença total** | **+0,2881** | **+0,6127** |

**Conectividade.** Todos os 29 recortes de treino e os 15 de teste tinham
todo o ar em um componente, assim como as 259 cópias do controle. Isso
ocorreu em 103/259 saídas de ocupação (39,8%) e em 83/259 de SDF (32,0%).
A contagem de componentes detecta até bolsas pequenas. A fração no maior
componente indica quanto ar está no trecho principal. A mediana dessa
fração ficou em 99,77% para ocupação e 99,75% para SDF. Ainda assim, 57
saídas de ocupação e 62 de SDF tinham mais de 10% do ar fora do maior
componente. Juntas, as duas métricas acrescentaram **0,3563** ponto à
diferença da ocupação e **0,4632** à da SDF. As duas medidas de espessura
compensaram **0,0805** ponto da diferença da ocupação.

**Quantidade de ar.** A fração mediana foi 3,10% no treino e no controle,
10,42% no teste, 3,24% na ocupação e 2,55% na SDF. Por volume, as medianas
da distância média e da distância máxima ao sólido foram 1,95 e 5,74
voxels no treino, 3,08 e 10,82 no teste, 2,16 e 6,40 na ocupação e 2,00 e
5,92 na SDF. O controle teve vantagem na distribuição agregada de fração de
ar, apesar de a mediana da ocupação estar ligeiramente mais perto da mediana
do teste. A Wasserstein usa toda a distribuição. Os 11 recortes de Rupt du
Puits e Vallorbe tinham mais ar que qualquer saída das GANs ou recorte de treino.

A tabela por caverna usa Wasserstein de fração de ar em **pontos percentuais**,
sem normalização. Os valores do controle foram recalculados com os 259
descritores da exportação e as máscaras de teste do manifesto. A SDF teve
vantagem em Madeleine nesse descritor. [Relatório por
caverna](gan-piloto-holdout-carste.md#onde-as-formas-se-aproximam-das-referências)

| Caverna | Mediana de ar no teste | Controle | Ocupação | SDF |
| --- | ---: | ---: | ---: | ---: |
| Madeleine | 2,60% | 0,62 | 0,64 | **0,57** |
| Rupt du Puits | 9,91% | **6,33** | 6,43 | 7,28 |
| Vallorbe | 13,84% | **9,85** | 9,95 | 10,80 |

## O que sabemos sobre novidade

Nenhuma das 518 máscaras das GANs coincidiu voxel a voxel com as 29
referências de treino na grade avaliada. Cada variante teve 258 máscaras
distintas em 259 saídas. As duas sementes extremas `4294967295` e
`9223372036854775807` formaram o mesmo par repetido dentro de cada variante,
inclusive no campo contínuo. A causa ainda precisa ser verificada no
gerador de latentes do ambiente original.

A distância de Hamming média entre pares das primeiras 64 saídas foi
4,84% para ocupação e 3,83% para SDF. Ela depende da posição dos recortes
e da predominância de sólido. Hashes diferentes também podem corresponder
a formas parecidas. Por exemplo, entre as saídas alongadas das sementes
ordinárias, a orientação principal em planta caiu entre 30° e 60° em
148/210 volumes de ocupação e 161/230 de SDF, ante 8/27 no treino. A faixa
foi escolhida depois da inspeção visual e é um resultado exploratório.
[Relatório de diversidade e orientação](gan-piloto-holdout-carste.md#diversidade-e-limites-do-campo-sdf)

## Plano de avaliação

O primeiro passo usa os pesos e as saídas já exportadas. Os recortes de
Madeleine, Rupt du Puits e Vallorbe já foram examinados. Diagnósticos
desenvolvidos com eles são exploratórios. Uma avaliação confirmatória
reserva outras cavernas antes de alterar dados, modelos, limiares ou métricas.

### 1. Procurar quase cópias do treino

1. **Medir a distância ao vizinho mais próximo.** Calcular `1 − IoU` dos
   voxels de ar de cada saída a cada máscara de treino e guardar a menor
   distância com o identificador do vizinho. Usar primeiro a grade original.
   Em análise de sensibilidade, usar um conjunto fixado de rotações da grade
   e deslocamentos inteiros pequenos, com preenchimento sólido e sem aceitar
   transformações que descartem ar. Aplicar a mesma busca a todos os grupos.
2. **Calibrar a interpretação.** Fazer a mesma consulta de recortes reais
   reservados ao mesmo banco de treino. Comparar curvas acumuladas, mediana
   e cauda de menores distâncias entre GAN → treino e real reservado → treino.
   Apresentar a comparação por caverna e em faixas comparáveis de fração de
   ar e espessura, definidas com treino e validação. Informar o tamanho de
   cada faixa e a falta de suporte comum onde ocorrer. Usar cópias exatas e
   cópias com perturbações pequenas como controles positivos.
3. **Inspecionar os casos suspeitos.** Mostrar pares mais próximos e suas
   diferenças em 3D. Procurar reaproveitamento de trechos com janelas ao
   redor dos eixos do ar e resumir as ocorrências por volume. Uma
   concentração persistente de distâncias baixas a poucos exemplares, além
   do observado entre recortes reais comparáveis, seria evidência de cópia
   aproximada sob a métrica adotada. Um teste formal inspirado em estatísticas
   de três amostras dependeria de referências independentes e comparáveis em
   quantidade suficiente. [Meehan, Chaudhuri e Dasgupta
   (2020)](https://proceedings.mlr.press/v108/meehan20a.html) · [Bhattacharjee
   et al. (2023)](https://proceedings.mlr.press/v202/bhattacharjee23a.html)

### 2. Medir diversidade e cobertura das gerações

1. **Conferir os latentes e as duplicatas.** Reproduzir o par de sementes
   extremas com as versões registradas de PyTorch e do ambiente. Comparar
   hashes do latente, do campo e da máscara. Preservar o resultado histórico
   com 259 saídas e repetir as métricas de diversidade com as 256 sementes
   ordinárias. Recalcular o controle com o mesmo número de saídas quando
   houver comparação.
2. **Medir variação entre saídas e cobertura das referências.** Registrar
   a distribuição das distâncias entre pares de máscaras e entre vizinhos
   próximos. Comparar com o controle e com pares reais, indicando quando
   vêm da mesma caverna. Examinar distribuições e gráficos conjuntos de
   fração de ar, maior componente, espessura, orientação e medidas de
   ramificação do esqueleto após definir a regra de poda. Usar distância
   do vizinho mais próximo nos dois sentidos, com descritores escalados
   pelo treino e tamanhos de amostra igualados na comparação entre métodos.
   Referência → geração mostra quais formas reais ficam longe das saídas.
   Geração → referência mostra quais formas geradas ficam longe dos
   recortes disponíveis.
3. **Relatar diversidade junto da validade.** Apresentar as medidas nas
   máscaras brutas e, como diagnóstico complementar, nas saídas com
   resolução e conexão integral suficientes. Informar a fração que passa
   o filtro por execução. Distâncias grandes também podem vir de
   fragmentação, e pares com uma mesma máscara compartilham observações.

### 3. Estimar desempenho em cavernas reservadas

1. **Repetir o piloto com sementes de treino 29 e 43.** Manter manifesto,
   orçamento, configuração, limiares e seleção em Markov. Reportar os
   três resultados individuais por variante e a faixa entre execuções.
   Isso mede sensibilidade à inicialização e ao treino no fold atual.
2. **Congelar um teste com cavernas novas.** Agrupar por caverna antes de
   extrair recortes e manter a seleção de checkpoint separada do teste.
   Registrar de antemão população-alvo, partições, critérios de inclusão,
   desfechos e margem de efeito de interesse. Incluir cavernas com galerias
   largas e verificar a qualidade das máscaras de referência. Se houver
   dados para vários folds, registrar as cavernas reutilizadas. Manter
   Indian Tunnel como avaliação separada de transferência para tubo de lava.
3. **Comparar efeitos pareados por caverna.** Usar como desfecho principal
   a diferença GAN − controle no escore de cada caverna, com ambos os
   métodos avaliados sobre os mesmos recortes. Reportar a diferença por
   caverna e semente e a média que dá o mesmo peso a cada caverna. Preservar
   o agregado por recorte para comparação histórica. Acompanhar a
   Wasserstein de fração de ar em pontos percentuais, as distâncias ao
   sólido em unidades físicas e as diferenças na taxa de conexão integral.
4. **Quantificar a incerteza na unidade correta.** No fold atual, mostrar
   pontos por caverna, sensibilidade a retirar cada caverna do agregado e
   amplitudes entre treinos. Com mais cavernas independentes, dimensionar
   a coleta pela precisão desejada para o contraste pareado e calcular
   intervalos de confiança por reamostragem de cavernas inteiras, preservando
   os recortes, o pareamento e as repetições associadas a cada caverna.
   Para um intervalo que também abranja novas execuções, é preciso estimar
   a variação entre treinos com mais repetições e respeitar o cruzamento
   entre cavernas e execuções. A reamostragem das sementes latentes, quando
   usada, estima apenas a incerteza de Monte Carlo condicionada ao checkpoint.
   Com três cavernas de teste e uma execução por variante, o piloto é
   descritivo. [Field e Welsh (2007)](https://doi.org/10.1111/j.1467-9868.2007.00593.x)

Os próximos registros devem trazer uma tabela por fold, caverna, variante e
semente de treino, com tamanhos de amostra, métricas e diferenças pareadas.
Guardar no Git o manifesto, a configuração, os hashes, os resumos compactos
e as figuras citadas. Preservar checkpoints, NPZs e logs completos fora do
Git, registrando a localização do pacote e seus hashes no resumo do
experimento. [Protocolo de treino](../historico/plano-redes-neurais.md)

## Parágrafo sugerido para o artigo

> No piloto `holdout_carste`, com uma execução de treino por variante
> (semente 17), o controle que repetiu ciclicamente os recortes de treino
> obteve o menor escore nos 15 recortes reservados de teste (1,488), seguido
> pela GAN de ocupação (1,776) e pela GAN SDF (2,101). A vantagem do controle
> decorreu principalmente da conectividade por faces, presente em todos os
> recortes de treino e teste e em 103/259 e 83/259 saídas das respectivas GANs.
> A GAN de ocupação apresentou as menores distâncias nas duas métricas de
> espessura local, derivadas da distância do ar ao sólido. Nenhuma máscara
> gerada coincidiu voxel a voxel com um recorte de treino. Esses resultados
> descrevem o fold e a semente avaliados.
