# Relatórios e fontes para o TCC

## Fontes para a escrita

| Para conferir | Fonte |
| --- | --- |
| Perguntas, resultados e limites da avaliação cárstica de 02/12/2026 | [Síntese do experimento](escrita/revisao-experimento-final.md) · [Protocolo de reconstrução](escrita/benchmark-reconstrucao-protocolo.md) |
| Valores da avaliação final, unidades e denominadores | [Dicionário da auditoria](../auditoria/benchmark-reconstrucao/README.md) · [Por método](../auditoria/benchmark-reconstrucao/metodos.csv) · [Por recorte](../auditoria/benchmark-reconstrucao/por-recorte.csv) · [Por caverna](../auditoria/benchmark-reconstrucao/por-caverna.csv) · [Por saída](../auditoria/benchmark-reconstrucao/saidas.csv) |
| Plataforma, tempos, ajuste e escopo da contagem de código | [Ambiente](../auditoria/benchmark-reconstrucao/ambiente.json) · [Ajuste do CA](../auditoria/benchmark-reconstrucao/ajuste.json) · [Complexidade](../auditoria/benchmark-reconstrucao/complexidade.csv) · [Seis treinos históricos da T4](../auditoria/benchmark-final/treinos-t4.csv) |
| Origem das referências e entradas dos métodos | [Inventário dos 52 interiores candidatos](escrita/inventario-gan-holdout-carste.md) · [Manifesto do fold](../auditoria/gan/holdout_carste/splits.json) · [Waypoints e estados do caminhante](../auditoria/benchmark-reconstrucao/guias.json) · [Implementação do RW por recorte](../random-walk.md#recortes-reais-com-waypoints-automáticos) |
| Ensaio de preparação que compara eixos em 207 propostas de recorte por condição | [Comparação de linhas centrais de 29/11](escrita/comparacao-linha-central-holdout-carste.md) |
| Exemplos visuais de geração livre para jogos | [Catálogo procedural](../experiments/catalogo-procedural-jogos.md) |

As medidas pareadas de carste referem-se ao CA guiado por SDF com GA e ao RW por linha central. A IoU usa o **ar candidato**. As distâncias de superfície usam a **parede observada**. A EDT interna descreve o ar em relação ao sólido da própria máscara. O escore estrutural abrange os quatro métodos e registra a variação entre três checkpoints por representação das GANs. Para os exemplos livres de jogos, use as imagens e legendas do catálogo.

Os 52 interiores do manifesto são os 29 de treino, oito de validação e 15 de teste. A comparação de linhas centrais usa outro denominador, com 207 propostas por condição, 52 fechamentos com eixo de Racine e 51 com refinamento por RW. Ela documenta a preparação. A reconstrução condicionada usa 75 saídas por método, cinco sementes em cada um dos 15 recortes reservados. Os lotes neurais têm 64 saídas por checkpoint e 192 por representação.

## Documentação complementar

| Documento | Uso |
| --- | --- |
| [Piloto GAN de 27/11](complementares/gan-piloto-holdout-carste.md) e [guia do escore](complementares/guia-intuitivo-gan-piloto.md) | Exemplos de interpretação, diversidade e conectividade na rodada de treinamento 17. O piloto avaliou 259 saídas por representação. |
| [Diário do Náufrago](complementares/diario-naufrago.md) e [experimentos de 28/11](../experiments/duvidas-2026-11-28/README.md) | Desenvolvimento dos clássicos, calibração exploratória e origem dos exemplos para jogos. Cada número vale para o ensaio que o produziu. |
| [Piloto de reconstrução por seções](complementares/plano-reconstrucao-secoes.md) | Evolução do piloto em Archamps e propostas para cortes, tampas e diagnóstico de fugas. |
| [Ficha de ensaio do CA](complementares/cellular-automata.md) | Modelo de registro de parâmetros e observações. |
| [Preparação de volumes](../preparacao-volumes.md), [planejamento dos recortes](../planejamento-recortes-voxelizacao.md) e [métricas estruturais](../metricas-estruturais.md) | Guias técnicos para reproduzir as etapas e descrever as unidades. Consulte o protocolo de 02/12 para a seleção das métricas finais. |
| [Auditoria da voxelização](../auditoria/gan/README.md) e [origem das nuvens](../auditoria/README.md) | Rastreabilidade da preparação dos dados, dos ensaios anteriores e dos levantamentos. |
| [Ferramentas](../../src/cavegen/tools/README.md) e [notebooks Colab](../../notebooks/colab/README.md) | Instruções de execução e formatos de artefatos. |

## Arquivo histórico

A coleta de 30/11, os planos iniciais e os documentos de acompanhamento estão no [índice histórico](historico/README.md). Na avaliação atual, a coleta de 30/11 documenta a origem dos checkpoints, inferências e treinos da T4. Os números da CPU e os rankings de 30/11 pertencem ao desenho anterior. Para retomar a preparação ou um ensaio exploratório citado no manuscrito, use a identificação e os denominadores do próprio ensaio.
