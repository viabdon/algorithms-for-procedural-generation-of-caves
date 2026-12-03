# Racine e Random Walk no fold cárstico

> **Ensaio de preparação de 29/11/2026.** Os 207 recortes propostos por condição avaliam o fechamento a partir de dois eixos. O [benchmark de 02/12](benchmark-reconstrucao-protocolo.md) mede a reconstrução por CA e RW em 15 recortes reservados.

Em 29/11/2026, o Random Walk guiado pelo eixo de Racine fechou **51 de 207 recortes**, ante **52 de 207** com o eixo de Racine. A triagem para a GAN aceitou **42** com refinamento e **43** com o controle. Os dois métodos forneceram **22 candidatos na partição de treino**. O piloto anterior treinou cada GAN com **29 recortes**. O refinamento recuperou a junção 003 de Cascade de Môtiers e manteve a 023 fechada. [Inventário do piloto](inventario-gan-holdout-carste.md)

## Método

Usamos as seis cavernas e os sete levantamentos do manifesto `ce425f62ff3f`. Em cada levantamento, as duas condições usaram a mesma nuvem LAS de 5 cm e a mesma linha central publicada por Racine et al. O controle usou o grafo diretamente. A outra condição refinou esse grafo com o Random Walk de Felipe. Manter a mesma linha inicial isola o refinamento. Um novo cálculo por contração laplaciana acrescentaria diferenças de amostragem e de topologia ao controle. [Fonte dos grafos](https://doi.org/10.5194/essd-17-4671-2025) · [Configuração do lote](../../../configs/experiments/holdout_carste_centreline.json)

As duas condições mantiveram os mesmos ramos, a alocação de recortes e os limites nominais do grafo guia. O planejador mapeou as estações para o comprimento do eixo refinado e procurou contornos até oito voxels de distância em cada condição. Usamos voxels de 16 cm, busca de semente e tampa auxiliar de até quatro voxels de raio, reparo local com apoio na nuvem e a mesma busca de junções com recentramento por âncoras. Os cortes dos dois lotes foram definidos pelo planejador, com o mesmo orçamento de propostas por levantamento e sem os ajustes manuais do piloto.

O Random Walk usou passo de 0,16 m, acoplamento ao grafo guia e temperatura zero. A amostra de parede começa com uma célula de 8 cm e cresce quando o teto de um milhão de representantes é excedido. Nas junções, o caminhar cobre até 12 m em cada ramo. As passadas completas compartilham um ponto da rota principal e são emendadas ao eixo guia conservando a conectividade e os identificadores. Foram aceitos ajustes em **43 das 73 junções examinadas pelo caminhante**. Em PostEtroiture e Rupt du Puits, as passadas no ramo único excederam a distância permitida ao grafo e o planejador conservou o eixo guia. [Algoritmo e ensaio inicial](../../auditoria/gan/proposta-linha-central-random-walk.md)

Contamos como **fechado** o recorte com interior salvo e confirmado por flood fill independente a partir da borda. Para ficar **elegível à GAN**, o ar também precisa tocar as duas tampas, passar a triagem de estrutura e caber em `64³` com a margem exigida, por janela inteira em voxels quando necessário. O ensaio completo continua sujeito à revisão geométrica das referências.

## Recortes fechados e elegíveis

| Partição | Caverna e levantamento | Propostos por método | Fechados Racine | Fechados Random Walk | Elegíveis Racine | Elegíveis Random Walk | Usados no piloto |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Treino | Archamps / PostEtroiture | 6 | 5 | 5 | 4 | 4 | 5 |
| Treino | Archamps / PreEtroiture | 21 | 5 | 3 | 4 | 2 | 7 |
| Treino | Cascade de Môtiers / MainGallery | 63 | 14 | 16 | 14 | 16 | 17 |
| Validação | Markov Spodmol / MainGallery | 65 | 12 | 11 | 9 | 8 | 8 |
| Teste | Madeleine / Filleul | 19 | 5 | 5 | 4 | 4 | 4 |
| Teste | Rupt du Puits / Cascades | 7 | 1 | 1 | 1 | 1 | 3 |
| Teste | Vallorbe / GalerieSemiActive | 26 | 10 | 10 | 7 | 7 | 8 |
| **Total** | | **207** | **52** | **51** | **43** | **42** | **52** |

Dos 207 pares, **49 fecharam com os dois eixos, 2 só com Random Walk e 3 só com Racine**. Entre os fechados, 40 foram elegíveis com ambos e os mesmos cinco pares explicam o saldo. Em cada condição, nove interiores fechados ficaram fora da triagem porque o ar excedeu a janela ou sua margem. Os fechamentos de Racine se dividem em 6 com as tampas de extremidade e sem adições, 4 com reparo local e 42 com tampa auxiliar. Com Random Walk, foram 5, 5 e 41, respectivamente.

A elegibilidade por partição foi **22/9/12** com Racine e **22/8/12** com Random Walk, em treino, validação e teste. O piloto histórico usou **29/8/15**. A seleção histórica incluiu revisão de cortes, preparações dirigidas e versões com densidades diferentes. A diferença de sete candidatos de treino em relação ao piloto pertence aos dois lotes automáticos. Os hashes das 52 referências históricas foram conferidos após o ensaio. [Manifesto histórico e referências](../../auditoria/gan/holdout_carste/splits.json)

## Tampas e mudanças por par

| Indicador | Racine | Random Walk |
| --- | ---: | ---: |
| Posições de corte distintas com contorno, de 257 | 178 | 180 |
| Recortes com duas tampas em contato voxelizado com a parede, de 207 | 126 | 129 |
| Recortes sem contorno em pelo menos uma das pontas | 81 | 78 |
| Fugas classificadas como passagem ambígua | 56 | 60 |

Seis posições de corte ganharam contorno e quatro perderam. Contamos cada fronteira compartilhada entre recortes vizinhos uma única vez. Nos 174 cortes com contorno em ambas as condições, o deslocamento mediano e a rotação mediana foram zero. No percentil 90, foram **0,62 m** e **10,6°**, medidos entre os pontos de seção e entre as normais dos planos. Houve uma melhora pequena no suporte aos contornos e um ganho claro nos pares de Cascade abaixo. A geometria por si só ainda precisa ser inspecionada, inclusive quando a cobertura angular chega a 16 setores.

Os caminhos da tabela são relativos a `data/processed/experiments/holdout_carste_linha_central/`. Use **Ctrl+clique** no caminho no editor Markdown para acessar a pasta. Cada pasta contém o `recorte.html`.

| Mudança com Random Walk | Recorte | Observação | Pasta de Racine | Pasta de Random Walk |
| --- | --- | --- | --- | --- |
| Recuperado | Cascade `ramo_019_002` | A tampa final passou de 11 a 16 setores com um deslocamento de 1,20 m. Fechou com as duas tampas de extremidade. | [`racine/cascadedemotiers/MainGallery/recortes/ramo_019_002/`](../../../data/processed/experiments/holdout_carste_linha_central/racine/cascadedemotiers/MainGallery/recortes/ramo_019_002/) | [`random_walk/cascadedemotiers/MainGallery/recortes/ramo_019_002/`](../../../data/processed/experiments/holdout_carste_linha_central/random_walk/cascadedemotiers/MainGallery/recortes/ramo_019_002/) |
| Recuperado | Cascade `ramo_027_002` | A tampa inicial passou de 12 a 16 setores com um deslocamento de 1,17 m. Foram necessárias oito células de tampa auxiliar. | [`racine/cascadedemotiers/MainGallery/recortes/ramo_027_002/`](../../../data/processed/experiments/holdout_carste_linha_central/racine/cascadedemotiers/MainGallery/recortes/ramo_027_002/) | [`random_walk/cascadedemotiers/MainGallery/recortes/ramo_027_002/`](../../../data/processed/experiments/holdout_carste_linha_central/random_walk/cascadedemotiers/MainGallery/recortes/ramo_027_002/) |
| Perdido | Archamps PreEtroiture `ramo_002_007` | Manteve 16 setores nas duas tampas. No controle fechou com 13 células de tampa auxiliar. No refinado, o alerta de passagem próxima bloqueou a intervenção. | [`racine/archamps/PreEtroiture/recortes/ramo_002_007/`](../../../data/processed/experiments/holdout_carste_linha_central/racine/archamps/PreEtroiture/recortes/ramo_002_007/) | [`random_walk/archamps/PreEtroiture/recortes/ramo_002_007/`](../../../data/processed/experiments/holdout_carste_linha_central/random_walk/archamps/PreEtroiture/recortes/ramo_002_007/) |
| Perdido | Archamps PreEtroiture `ramo_004_001` | Manteve as duas tampas. A final mudou 1,34 m. O controle vedou e o recorte refinado vazou com alerta de passagem próxima. | [`racine/archamps/PreEtroiture/recortes/ramo_004_001/`](../../../data/processed/experiments/holdout_carste_linha_central/racine/archamps/PreEtroiture/recortes/ramo_004_001/) | [`random_walk/archamps/PreEtroiture/recortes/ramo_004_001/`](../../../data/processed/experiments/holdout_carste_linha_central/random_walk/archamps/PreEtroiture/recortes/ramo_004_001/) |
| Perdido | Markov Spodmol `ramo_011_002` | Os planos mantiveram a posição. O recorte reteve quatro pontos a menos e a origem da grade mudou 7,1 cm. A semente alternativa do refinado ficou conectada ao exterior. | [`racine/markovspodmol/MainGallery/recortes/ramo_011_002/`](../../../data/processed/experiments/holdout_carste_linha_central/racine/markovspodmol/MainGallery/recortes/ramo_011_002/) | [`random_walk/markovspodmol/MainGallery/recortes/ramo_011_002/`](../../../data/processed/experiments/holdout_carste_linha_central/random_walk/markovspodmol/MainGallery/recortes/ramo_011_002/) |

Os três recortes perdidos tinham duas tampas com 16 setores cada e foram classificados como `ambiguous_passage` após vazar. O diagnóstico só aplica correções quando há suporte para tratar a saída como falha local. Em trechos ambíguos, tanto o remendo quanto a tampa auxiliar são bloqueados para preservar possíveis continuidades reais. No caso de Markov, o alerta já existia nas duas propostas. No controle, a busca reposicionou a semente em ar isolado. A mesma busca no recorte refinado encontrou apenas uma semente provisória em ar ligado ao exterior. [Regras do reparo](../../preparacao-volumes.md#quando-o-flood-fill-encontra-o-exterior)

Abra as prévias HTML locais em duas janelas e ative **Mostrar tampas** e **Mostrar linha central**. **Mostrar candidatas** exibe as seções testadas na revisão. As dez prévias foram geradas pela opção **6**, **Um HTML por recorte**, no menu Datastream.

## Junções

A triagem dos recortes malsucedidos examinou **43 junções por condição**. Fecharam **uma com Racine e duas com Random Walk**, todas em Cascade. A junção 023, usada como controle no ensaio do Felipe, fechou nos dois métodos. A **003** passou de ramo sem tampa válida para três tampas com 16 setores cada, a 1,28 m do nó refinado. O nó se deslocou cerca de 1,48 m. O replay confirmou o interior, o contato do ar com as três tampas e o eixo dos três ramos dentro do volume. Os arquivos `volume.html` e `fatias.html` ficam nesta pasta. [`random_walk/cascadedemotiers/MainGallery/juncoes/e6a358a41402/juncao_003/`](../../../data/processed/experiments/holdout_carste_linha_central/random_walk/cascadedemotiers/MainGallery/juncoes/e6a358a41402/juncao_003/)

Somando os recortes e as junções, foram **53 volumes em cada condição**. A triagem da GAN conta somente recortes de duas tampas. O ganho da 003 mostra onde o eixo refinado foi útil mesmo com o saldo de recortes regulares ligeiramente menor no fold.

## Reproduzir o lote

Execute na raiz, com os LAS e grafos nos caminhos da configuração. Podem ser usados caminhos absolutos no JSON para apontar aos arquivos do HD.

```powershell
uv run --locked --extra centreline poe comparar-linhas --jobs 4
```

O comando salva `protocolo.json` na raiz do ensaio e registra `entrada.json`, `recortes/plan.json`, `resultado.json`, a auditoria e a triagem de junções por método e levantamento em `data/processed/experiments/holdout_carste_linha_central/`. A opção `--method` executa apenas `racine` ou `random_walk`. Para trocar a configuração, informe uma pasta `--output` nova. As prévias e os volumes deste ensaio são artefatos locais. Para recriar os HTMLs em outro checkout, informe o `cloud.ply` do recorte na opção **6 → 2**. [Resumo local com identificadores dos pares](../../../data/processed/experiments/holdout_carste_linha_central/comparacao.json)
