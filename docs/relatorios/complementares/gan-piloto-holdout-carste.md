# O que as duas GANs aprenderam sobre os recortes cársticos

> **Documento complementar.** As 259 inferências por representação pertencem ao piloto da semente de treino 17. A avaliação de 02/12 usa 64 inferências por checkpoint e três checkpoints por representação. [Fontes para a escrita](../README.md)

**Piloto de 27/11/2026 · fold `holdout_carste` · semente de treino 17**

[Guia do escore e plano de avaliação de memorização, diversidade e generalização](guia-intuitivo-gan-piloto.md)

A GAN de ocupação reproduziu bem a quantidade de ar típica dos recortes de treino. Gerou um trecho inteiro conectado em **103 de 259 saídas** e obteve o melhor resultado das duas redes em Markov Spodmol. O limite do piloto aparece com clareza nas galerias mais largas. **Até a maior saída das duas GANs contém proporcionalmente menos ar que o menor recorte de Rupt du Puits ou Vallorbe.** O controle que repete os recortes de treino ainda obteve o menor escore no teste agregado. Isso dá ao artigo uma baseline com duas dificuldades mensuradas para a próxima rodada, a cobertura de galerias largas e a continuidade dos trechos.

## Quais dados entraram na comparação

Cada modelo recebeu os mesmos 29 recortes de Archamps e Cascade de Môtiers. O checkpoint foi escolhido nos oito recortes de Markov. O teste reuniu quatro recortes de Madeleine, três de Rupt du Puits e oito de Vallorbe. Cada máscara tem 64³ voxels, com aresta de 16 cm, e representa o ar inferido por flood fill após o fechamento do recorte. Janelas maiores na voxelização original passaram pela mesma janela de ar cadastrada no manifesto. A avaliação é de trechos de galeria. A reconstrução de uma caverna inteira e a avaliação externa de Indian Tunnel continuam como experimentos distintos. [Inventário das referências](../escrita/inventario-gan-holdout-carste.md) · [Manifesto do fold](../../auditoria/gan/holdout_carste/splits.json)

As redes treinaram na Tesla T4, com lote 2, 5.000 passos e validação a cada 250 passos sobre 16 sementes latentes fixas. Ambas concluíram o orçamento, com 5.000 linhas consecutivas de perdas finitas e 20 avaliações por rede. Os testes usaram os pesos de `best.pt`, selecionados pela validação, e as mesmas 259 sementes de inferência, distintas das de validação. A ocupação gera uma intensidade por voxel e considera ar valores ≥ 0,5. A SDF gera um campo de distância assinado truncado e normalizado, com ar onde o valor é positivo. [Configurações de treino](../../../configs/gan) · [Resumo numérico e identificadores das execuções](../../auditoria/gan/holdout_carste/piloto-semente-17.json)

| Resultado | GAN de ocupação | GAN SDF |
| --- | ---: | ---: |
| Tempo de treino registrado, incluindo validação | 8 min 02 s | 8 min 06 s |
| Passo escolhido em Markov | 4.500 | 2.250 |
| Melhor escore em Markov ↓ | 0,315 | 0,743 |
| Escore em Markov no passo 5.000 ↓ | 0,539 | 1,001 |
| Escore nas três cavernas de teste ↓ | **1,776** | **2,101** |
| Escore do controle que repete o treino ↓ | 1,488 | 1,488 |
| Escore do controle inteiramente sólido ↓ | 6,307 | 6,307 |

O escore soma a média das distâncias de Wasserstein entre cinco distribuições estruturais, a divergência dos padrões locais de 2³ voxels e a fração de saídas degeneradas. As escalas dos cinco descritores vêm do treino. O escore mede proximidade sob essa regra do projeto. Por exemplo, repetir o treino preserva a conectividade das referências e alcança 1,488, embora todas as saídas desse controle sejam cópias. Na ocupação, todas as 16 máscaras de validação ainda eram sólidas nos passos 250 e 500. No passo 750, todas já continham ar e sólido. Nas duas redes, continuar até o último passo piorou o escore em relação ao melhor checkpoint. [Implementação do escore](../../../src/cavegen/training/gan_evaluation.py)

## O que os NPZs mostram

A conferência releu **1.036 NPZs**, correspondentes a 259 pares campo/máscara por rede. Em todos os pares, o campo era finito, a decodificação reproduziu cada voxel da máscara, e a semente, a escala, o passo e o hash do checkpoint coincidiam com a avaliação. Os hashes dos arquivos `best.pt` coincidiram com os gravados nos NPZs. As 52 referências locais passaram pela verificação do manifesto. Os cinco descritores estruturais recalculados em cada máscara e as distâncias de Wasserstein do teste coincidiram com as exportações do Colab. [Leitura e validação das referências](../../../src/cavegen/training/reference_data.py) · [Métricas estruturais](../../../src/cavegen/metrics/structural.py)

| Medida | Treino real (29) | Teste real (15) | Ocupação (259) | SDF (259) |
| --- | ---: | ---: | ---: | ---: |
| Fração de ar mediana | 3,10% | 10,42% | **3,24%** | **2,55%** |
| Faixa central de 90% da fração de ar (P5–P95) | 1,30–6,11% | 2,12–15,74% | 1,36–6,17% | 0,44–5,02% |
| Maior fração de ar observada | 7,27% | 17,50% | 8,57% | 6,36% |
| Volumes com todo o ar em um componente, por faces | 29/29 | 15/15 | **103/259 (39,8%)** | **83/259 (32,0%)** |
| Volumes com menos de 90% do ar no maior componente | 0 | 0 | 57 (22,0%) | 62 (23,9%) |
| Fração mediana do ar no maior componente | 100% | 100% | 99,77% | 99,75% |
| Mediana da distância média do ar ao sólido, em voxels | 1,95 | 3,08 | 2,16 | 2,00 |
| Mediana da distância máxima ao sólido, em voxels | 5,74 | 10,82 | 6,40 | 5,92 |

A conectividade explica por que olhar só a quantidade de ar pode enganar. Na ocupação, **156 saídas** têm dois ou mais componentes. Em muitas delas, quase todo o ar pertence ao mesmo trecho, mas em 57 há mais de um décimo do ar fora dele. Na SDF, 176 saídas têm dois ou mais componentes. Mesmo entre as conectadas, as sementes 21 e 214 produziram apenas **9 e 16 voxels de ar**. Elas ficam abaixo do filtro de resolução usado nas referências, que exige ao menos 64 voxels no maior componente e distância máxima ao sólido de dois voxels. Aplicando os dois critérios de resolução e exigindo conexão integral, sobram **103 saídas de ocupação e 81 de SDF**. Esses critérios descrevem a estrutura do ar e ainda deixam em aberto a existência de extremidades adequadas para montagem. Todas as saídas brutas entraram no escore, inclusive essas duas. [Critério de resolução das referências](../../../src/cavegen/training/gan_data.py)

### Onde as formas se aproximam das referências

| Caverna de teste | Recortes | Fração mediana de ar | Intervalo observado | Distância da ocupação | Distância da SDF |
| --- | ---: | ---: | ---: | ---: | ---: |
| Madeleine | 4 | 2,60% | 1,45–5,54% | 0,64 p.p. | 0,57 p.p. |
| Rupt du Puits | 3 | 9,91% | 9,44–10,42% | 6,43 p.p. | 7,28 p.p. |
| Vallorbe | 8 | 13,84% | 9,91–17,50% | 9,95 p.p. | 10,80 p.p. |

As duas últimas colunas medem a distância de Wasserstein entre as distribuições de **fração de ar**, em pontos percentuais. As mesmas 259 saídas de cada GAN foram comparadas separadamente com cada caverna. Em Madeleine, as duas redes cobrem uma faixa parecida, com pequena vantagem da SDF nesse descritor. Em Rupt e Vallorbe, todos os 11 recortes têm mais ar que qualquer saída e que qualquer recorte de treino. Isso é compatível com a diferença de escala das galerias representadas no treino. Uma única execução por arquitetura e três cavernas de teste limitam a atribuição de causa. Os oito recortes de Vallorbe também pesam mais no escore agregado do que os três de Rupt.

A fração de ar também depende do comprimento do trecho dentro do cubo. Uma segunda medida ajuda a interpretar a largura. Tomando em cada recorte a distância máxima de um voxel de ar ao sólido mais próximo, a mediana foi **0,84 m em Madeleine, 1,58 m em Rupt e 2,09 m em Vallorbe**. Nas saídas da ocupação foi **1,02 m** e nas da SDF, **0,95 m**. Essa medida identifica regiões internas mais espessas. A conversão usa 0,16 m por voxel e a convenção da métrica considera o exterior da grade sólido.

![Máscaras reais e geradas vistas de cima e de lado, em escala comum](gan-piloto-projecoes.png)

A figura usa o primeiro recorte de cada caverna de teste na ordem do manifesto e as sementes 0, 1 e 2. As redes são incondicionais. As linhas permitem comparar escala e forma, e cada modelo gera seu próprio trecho a partir da semente. Na ocupação, a semente 1 parece quase contínua vista de cima. De lado aparecem separações, e a contagem 3D confirma **três componentes**, com **67,2%** do ar no maior. A semente 2 gera um único componente. Na SDF, a semente 0 gera sete componentes e apenas **50,2%** do ar pertence ao maior. A cor soma as células de ar ao longo do raio de projeção. Duas bolsas separadas podem se sobrepor na figura.

A orientação diagonal também aparece além desses exemplos. Como diagnóstico exploratório, usei o maior componente conectado por faces das sementes ordinárias 0–255. Calculei a covariância das coordenadas X e Y dos seus voxels e mantive os casos com razão entre desvios principais ≥ 1,5, para o ângulo ter interpretação em planta. O eixo principal caiu entre 30° e 60° em **148/210** saídas alongadas de ocupação e **161/230** de SDF, ante **8/27** no treino original. O ângulo é medido a partir de +X no sistema da grade, módulo 180°. A faixa foi examinada após observar as projeções e deve ser conferida nas próximas sementes de treino. O alinhamento recorrente ajuda a explicar como volumes com hashes diferentes podem continuar visualmente parecidos.

### Diversidade e limites do campo SDF

Nenhuma das 518 máscaras era inteiramente sólida ou inteiramente aberta. Nenhuma era cópia voxel a voxel de uma referência de treino. Cada rede produziu **258 máscaras distintas para 259 sementes**. Em ambas, as sementes `4294967295` e `9223372036854775807` produziram inclusive campos contínuos idênticos byte a byte. As 256 sementes ordinárias produziram 256 máscaras distintas por modelo. A coincidência do mesmo par de sementes extremas nas duas arquiteturas sugere verificar a geração do vetor latente no ambiente original. Os latentes não acompanham os NPZs.

Entre as primeiras 64 sementes, dois volumes diferiram, em média, em 4,84% das células na ocupação e 3,83% na SDF. Essa distância é sensível à posição e as grades contêm sobretudo sólido. A divergência dos padrões de 2³ voxels frente ao teste foi 0,0113 nats na ocupação e 0,0152 na SDF, contra 0,0108 no controle de cópia. Para a SDF, a mediana do erro absoluto médio entre o campo contínuo gerado e o campo de distância recalculado a partir da própria máscara foi **0,104** na escala normalizada de −1 a 1, truncada a quatro voxels. A medida expressa consistência interna do campo. [Exportação e avaliação dos campos](../../../src/cavegen/training/evaluate_gan.py)

## Próximos passos para o artigo

1. **Preservar esta rodada como baseline.** Identificar os resultados pela semente de treino 17, pelo manifesto e pelos hashes dos checkpoints. Usar ocupação como primeira referência de desenvolvimento por seu desempenho em Markov. Manter as duas variantes e os controles na tabela do artigo. As 259 sementes por modelo medem variação da inferência e a independência geológica continua no nível da caverna.
2. **Próxima janela de Colab.** Rodar as sementes de treino **29 e 43** das duas variantes, previstas no protocolo, com os mesmos dados, orçamento, limiares e regra de escolha em Markov. São quatro treinos, cerca de 32 minutos de treino se o tempo por execução se mantiver, além de avaliação e exportação. Conferir os latentes das duas sementes extremas na versão de PyTorch usada e relatar o par separadamente. Apresentar os três resultados individuais e a faixa entre treinos.
3. **Para a versão parcial de domingo, 29/11.** Comparar também Random Walk e autômato celular com as mesmas máscaras 64³, 16 cm, seis vizinhos e métricas. Documentar a configuração utilizada e distinguir parâmetros fixados de parâmetros ajustados com treino/validação. Publicar os controles, a tabela por caverna e as projeções em escala comum. Se o tempo for curto, a rodada 17 já sustenta os achados descritivos acima.
4. **Próxima mudança de método.** Medir primeiro a cobertura de larguras nas cavernas destinadas ao treino e buscar galerias largas de fontes independentes. Repetir com ocupação e mudar apenas o conjunto de treino. Em um ensaio separado, medir o efeito de manter apenas o maior componente, incluindo quanto ar se perde por semente. Preservar a saída bruta em toda comparação. As cavernas de teste desta rodada já foram examinadas. Uma conclusão confirmatória sobre adaptações motivadas por elas requer uma nova reserva por caverna.
5. **Montagem e validação externa.** Depois de caracterizar a continuidade local, testar pares de trechos com extremidades compatíveis e registrar a taxa de união conectada e o ar preservado. Esse ensaio responde a uma pergunta adicional sobre a construção de cavernas maiores. Manter o único trecho de Indian Tunnel como estudo externo de transferência para tubo de lava.

Os arquivos completos do Colab estão organizados por variante em `results/gans/gan_runs-20261127T192453Z-1-001/gan_runs/`. Em cada `holdout_carste/train_seed_17/`, `run.json` guarda a configuração e o manifesto, `validation.jsonl` registra os passos avaliados e `test_a39d10cd6732/evaluation.json` identifica os NPZs e suas métricas. O resumo compacto guarda os hashes e os resultados mesmo em checkouts que não tenham os pesos ou os campos contínuos. [Registro numérico do piloto](../../auditoria/gan/holdout_carste/piloto-semente-17.json)
