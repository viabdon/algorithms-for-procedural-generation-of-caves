# Protocolo da frente científica de reconstrução

O experimento avalia métodos que usam dados de cavernas reais para produzir volumes de ar. A avaliação espacial usa o mesmo recorte como unidade de comparação. A avaliação distribucional descreve a aparência estrutural dos lotes, inclusive quando o método gera sem receber um recorte no teste.

| Método | Objetivo | Entrada na geração |
| --- | --- | --- |
| CA guiado por SDF com GA | Avaliar se as regras de evolução, ajustadas em treino e validação, conseguem preencher de forma plausível o trecho indicado pela parede. | SDF da barreira do próprio recorte, com tampas e reparos. A probabilidade inicial, a sensibilidade e o passo vêm do ajuste global. |
| RW guiado pela linha central | Avaliar quanta geometria da galeria pode ser recuperada escavando tubos ao longo de waypoints automáticos. | Pontos produzidos pelo caminhante de linha central a partir do ramo de Racine, das duas seções e da parede medida. A caminhada de Oliveira e Freitas (2024) usa esses pontos na escala registrada. O raio do tubo é único por recorte: a mediana, ao longo do eixo, das distâncias do eixo à parede medida em cada seção. |
| GAN de ocupação | Avaliar se a rede aprende a distribuição da ocupação de ar em recortes reais. | Ruído latente. O modelo aprendeu máscaras de ar dos recortes de treino. |
| GAN SDF | Avaliar se aprender um campo de distância assinado truncado altera a proximidade estrutural dos recortes gerados. | Ruído latente. O modelo aprendeu campos derivados dos mesmos interiores de treino. |

O benchmark usa o fold `holdout_carste` congelado na coleta de 30/11. São 29 recortes de treino de Archamps e Cascade de Môtiers, oito de validação de Markov Spodmol e 15 de teste de Madeleine, Rupt du Puits e Vallorbe. Todos têm janela de 64³ voxels em ZYX e espaçamento de 0,16 m. Nas janelas inteiras, o deslocamento de parede, ar e origem do gerador é o mesmo. O interior de referência é uma máscara candidata de ar inferida após o fechamento da parede medida. As cavernas têm pesos iguais no resumo. Recortes da mesma caverna podem se sobrepor.

## Coleta em CPU e uso da série T4

O CA é ajustado pelo protocolo anterior de 24 pedidos por busca, população 6, quatro recortes de treino e três finalistas verificados na validação. A busca aleatória é preservada no registro interno para reproduzir o ajuste. Apenas o campeão do GA gera volumes de teste. Os dois métodos condicionados usam cinco sementes, de 0 a 4, em cada recorte. Os waypoints do RW são determinísticos por entrada e as sementes afetam a caminhada entre os pontos. Os parâmetros da caminhada permanecem fixos. O raio do tubo é medido nas seções da galeria e fica fixo em todo o recorte; `--rw-raio constante` reproduz a coleta de raio fixo. A conversão de escala, a extração do eixo e a medição do raio estão no [guia do Random Walk](../../random-walk.md#recortes-reais-com-waypoints-automáticos).

As duas GANs vêm da coleta T4 verificada, com sementes de treino 17, 29 e 43 e 64 inferências por checkpoint. As redes usam as mesmas referências reservadas da série clássica, com unidades de amostragem diferentes. Cada lote neural é confrontado com a distribuição de cada caverna de teste. As redes recebem apenas a semente latente, então as métricas por pareamento e por recorte ficam em branco. A semente de inferência identifica uma realização estocástica.

## Métricas e unidades

- **Estrutura por volume.** Fração de ar na grade, componentes de ar por faces, fração do ar no maior componente e distância média e máxima do ar ao sólido da própria grade. O escore distribucional histórico usa a média das cinco distâncias de Wasserstein padronizadas pelo treino, a divergência dos padrões locais de 2³ e a fração de saídas degeneradas. Menor escore indica distribuições mais próximas sob essa seleção de descritores.
- **Fidelidade por recorte.** IoU entre as máscaras alinhadas de ar gerado e ar candidato. Também registramos ar gerado dividido pelo ar candidato e porcentagem dos voxels de parede medida marcados como ar. A IoU usa um interior inferido a partir de evidências compartilhadas com os métodos condicionados. Esse desenho mede aderência à referência preparada.
- **Distância à superfície em metros.** Extraímos os centros de voxels de ar com pelo menos uma face em contato com rocha na própria grade. Na janela lateral, eles são comparados aos centros dos voxels de parede observada mais próximos. O limite lateral retém os centros a pelo menos um voxel para dentro de ambos os planos das seções. A referência de parede contém somente voxels medidos. Calculamos as duas direções da distância para que uma saída curta ou fina ainda possa revelar baixa cobertura da parede. Se faltar uma das superfícies avaliáveis, as duas distâncias ficam ausentes. A conectividade da superfície usa 26 vizinhos. A razão de tamanhos das superfícies divide a contagem lateral gerada pela contagem lateral da fronteira do ar candidato, extraída pela mesma regra.
- **Agregação espacial.** Mediana entre sementes por recorte, mediana entre recortes por caverna e média das medianas de caverna. Os denominadores de tentativas, máscaras e superfícies avaliáveis ficam nos CSVs. As diferenças entre sementes medem variação do gerador.
- **Tempo e recursos.** Cronometragem monotônica do início da geração até a máscara booleana na CPU. As parcelas de preparação do campo e dos waypoints aparecem separadas da geração. A leitura de dados, a busca genética, a avaliação das métricas e a gravação estão fora da latência. Amostragem de CPU do processo e memória residente com intervalo de 10 ms durante a geração. Execuções curtas podem ter uma única amostra. O pico é o maior valor amostrado. A T4 registra o tempo histórico até o campo contínuo estar no host e a memória de tensores alocados durante o treino. Esses escopos e plataformas têm colunas de procedência distintas.
- **Complexidade de implementação.** Contamos as linhas de código dos símbolos declarados no [inventário executável](../../../src/cavegen/benchmark/reconstruction_complexity.py). A contagem cobre preparação geométrica e geração com parâmetros fixos, deduplica linhas dentro de um arquivo e exclui brancos, comentários de linha inteira e docstrings. As dependências são os pacotes Python externos referenciados nesse conjunto de símbolos, sem incluir infraestrutura compartilhada, treino, ajuste, E/S, avaliação ou visualização. A alocação desse escopo explica o valor igual para as redes, que compartilham código.

## Reprodução e imagens

Na raiz do repositório, com os arquivos do fold e os grafos de `holdout_carste_centreline.json` disponíveis:

```bash
uv run --locked poe benchmark-final --output results/benchmark_final/reconstrucao
uv run --locked poe imagens-resultados reconstrucao \
  --results results/benchmark_final/reconstrucao --gans results/gans \
  --output results/figures/reconstrucao
```

A coleta escreve uma máscara compacta e um hash por saída de CPU, duas repetições adicionais da semente zero para cada método no primeiro recorte, os waypoints e os CSVs. `--surveys` permite indicar outro JSON com caminhos para os mesmos grafos quando as fontes foram movidas. A exportação gera um PNG por máscara disponível e verifica seu hash. Cada PNG mostra a malha do ar e três planos ortogonais. Os métodos pareados mostram também o ar candidato nesses cortes. As imagens neurais são lidas dos resultados do piloto e dos ZIPs históricos da T4. `indice.csv` e `cobertura.json` registram cada arquivo ausente. Use um diretório de saída novo para cada coleta ou exportação.

O [benchmark de 30/11](../historico/benchmark-final.md) permanece reproduzível em seu protocolo original. O [catálogo para jogos](../../experiments/catalogo-procedural-jogos.md) documenta os experimentos de geração livre e suas próprias imagens.
