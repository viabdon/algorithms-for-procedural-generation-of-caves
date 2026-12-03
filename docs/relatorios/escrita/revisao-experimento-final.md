# Revisão do experimento final do TC

> **Avaliação de carste de 02/12/2026 e catálogo de jogos.** Os valores e seus denominadores estão na [auditoria](../../auditoria/benchmark-reconstrucao/README.md).

## Frente científica de reconstrução cárstica

O benchmark avalia quatro métodos com papéis explícitos. CA e Random Walk produzem uma realização para um recorte cadastrado. As duas GANs aprendem com recortes reais e geram novos volumes livres no teste. Os quatro podem ser avaliados quanto à semelhança estrutural das suas saídas. A fidelidade ao recorte correspondente é medida nos dois métodos condicionados. [Protocolo](benchmark-reconstrucao-protocolo.md)

| Método | Pergunta respondida pelo experimento |
| --- | --- |
| **CA guiado por SDF + GA** | A evolução do CA com parâmetros ajustados em outras cavernas aproveita a parede de entrada para reproduzir o interior inferido do trecho de teste? |
| **Random Walk por linha central** | Até que ponto a escavação com o RW de Oliveira e Freitas (2024), guiado por pontos derivados automaticamente do eixo medido, recupera a forma de cada trecho? |
| **GAN de ocupação** | Quanto a distribuição estrutural de uma rede treinada para gerar máscaras de ar se aproxima dos recortes de cavernas reservadas? |
| **GAN SDF** | A representação por campo de distância assinado truncado altera essa aproximação, em comparação com a ocupação treinada nas mesmas referências? |

Foram conferidos os **52 recortes do manifesto anterior**, divididos em 29 de treino, oito de validação e 15 de teste. Na recoleta, cada método condicionado gerou 75 máscaras em CPU, com cinco sementes nos 15 recortes. Os seis checkpoints de GAN contribuíram com 384 saídas arquivadas. As grades têm 64³ voxels de 0,16 m. O novo conjunto científico reúne **150 gerações em CPU e 384 registros reutilizados da T4**, além de quatro repetições de CPU registradas à parte. [Dados por saída](../../auditoria/benchmark-reconstrucao/saidas.csv)

### Reconstrução por recorte

| Método | IoU do ar ↑ | Superfície gerada → parede ↓ | Parede → superfície gerada ↓ | Ar gerado / ar candidato | Superfície lateral gerada / candidata | Parede medida como ar ↓ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| CA guiado por SDF + GA | 0,560 | 0,150 m | 0,218 m | 1,845 | 0,915 | 97,77% |
| RW por linha central | 0,084 | 0,904 m | 1,916 m | 0,121 | 0,176 | 0,48% |

Os valores são médias das medianas por caverna. Cada caverna resume as medianas de seus recortes, calculadas entre as cinco sementes. A IoU compara ar com ar na mesma grade. As distâncias comparam a fronteira gerada com a parede observada nas duas direções, excluindo a faixa junto às tampas. A razão de superfície compara a fronteira lateral gerada à fronteira lateral do **ar candidato**, extraída pela mesma regra. A parede observada e o ar candidato têm papéis distintos. [Dados por caverna](../../auditoria/benchmark-reconstrucao/por-caverna.csv) · [Dados por recorte](../../auditoria/benchmark-reconstrucao/por-recorte.csv)

O CA teve **58/75** volumes com todo o ar em um componente por faces. O RW teve **75/75**. A parcela da superfície lateral no maior componente por faces, arestas e cantos foi de 99,87% no CA e 100% no RW, na agregação da tabela. Uma fronteira conectada pode cobrir apenas uma pequena parte da parede, como ocorreu no RW. [Razões por saída](../../auditoria/benchmark-reconstrucao/saidas.csv)

- **CA guiado.** O campeão voltou a ser probabilidade inicial 0,30, sensibilidade 9 e seis iterações. As 75 máscaras coincidiram com as da coleta anterior. A fronteira gerada ficou próxima da parede medida e a IoU sugere sobreposição com parte do interior candidato. Ao mesmo tempo, o volume de ar foi cerca de 1,84 vez o candidato, e 97,77% da parede foi classificada como ar segundo a agregação por caverna. A proximidade da fronteira pode coexistir com a ocupação indevida da parede. As medidas descrevem aderência a evidências compartilhadas com a entrada. O significado de interior no SDF e o acréscimo de 1,5 no alvo de aptidão são escolhas relevantes para investigar o excesso de ar. [Ajuste e finalistas](../../auditoria/benchmark-reconstrucao/ajuste.json)
- **RW por linha central.** Os 15 recortes obtiveram waypoints. Em dois, o caminhante completou a rota na tentativa em sentido inverso. As 75 saídas tiveram um componente de ar por faces. O tubo de raio constante cobriu pouco volume nas galerias largas. O ar gerado equivaleu a cerca de 24,5% do ar candidato em Madeleine, 7,1% em Rupt du Puits e 4,8% em Vallorbe, usando a mediana de cada caverna. A distância de parede para superfície gerada expõe essa baixa cobertura, mesmo quando o gerador preserva a continuidade. A posição segue o eixo, e o raio de 0,56 m fixa a seção transversal. [Waypoints e estados do caminhante](../../auditoria/benchmark-reconstrucao/guias.json)

### Estrutura das saídas e custo computacional

| Método | Saídas | Escore distribucional ↓ | Tempo mediano da geração ou inferência | Preparação por recorte | Linhas e dependências diretas |
| --- | ---: | ---: | --- | ---: | --- |
| CA guiado por SDF + GA | 75 | 1,408 | 71,3 ms até a máscara, CPU | 47,5 ms | 98 · NumPy e SciPy |
| RW por linha central | 75 | 1,971 | 5,8 ms até a máscara, CPU | 49,4 ms | 388 · NumPy e SciPy |
| GAN de ocupação | 192 | 1,712 [1,487–1,788] | 11,4 ms até o campo no host, T4 histórica | — | 76 · NumPy e PyTorch |
| GAN SDF | 192 | 1,865 [1,610–2,010] | 11,7 ms até o campo no host, T4 histórica | — | 76 · NumPy e PyTorch |

O escore combina descritores de ar, conectividade, espessura local e padrões de vizinhança. Nas GANs, o valor central é a mediana entre três checkpoints e os colchetes mostram mínimo e máximo. A ocupação teve mediana menor, com faixas sobrepostas e inversão de ordem no treino de semente 29. As redes recebem informação real no treino e ruído no teste. Uma comparação espacial de seu resultado com um recorte exigiria uma condição de entrada que estabelecesse esse pareamento. [Resumo por método](../../auditoria/benchmark-reconstrucao/metodos.csv)

As duas recoletas ocorreram no mesmo Intel Core i5-10210U. A mediana da latência de preparação + geração foi 119,2 ms para o CA e 55,8 ms para o RW, calculada por saída. O ajuste genético teve seu tempo registrado à parte. A amostragem de CPU e RAM foi feita durante a geração, a cada 10 ms. As gerações curtas do RW tiveram uma leitura cada. Os registros históricos das GANs medem outra plataforma e terminam antes da decodificação da máscara. O pico de 231,4 MiB da T4 é de tensores alocados durante o treino. O inventário de linhas cobre a preparação geométrica e a geração a parâmetros fixos. O custo de treino ou ajuste pertence à sua própria etapa. [Ambiente](../../auditoria/benchmark-reconstrucao/ambiente.json) · [Complexidade](../../auditoria/benchmark-reconstrucao/complexidade.csv) · [Treinos T4](../../auditoria/benchmark-final/treinos-t4.csv)

Os **278 PNGs** da frente científica estão indexados em `results/figures/reconstrucao/indice.csv`. São 150 saídas da CPU e 128 saídas das GANs com treino 17. Cada imagem mostra uma vista 3D e três cortes, com o ar candidato nos cortes das saídas pareadas. Para renderizar as 256 máscaras restantes, o exportador precisa dos quatro ZIPs T4 das sementes de treino 29 e 43. Seus registros numéricos estão no Git. [Exportação e cobertura](benchmark-reconstrucao-protocolo.md#reprodução-e-imagens)

## Frente de jogos e modelagem de ambientes virtuais

O catálogo apresenta o CA sem guia para experimentar cavidades e espaços abertos, o Random Walk de pontos sorteados para construir redes de túneis, o híbrido RW → SDF → CA para texturizar essas redes e o fluxo de geodos para compor câmaras e suas ligações. O resultado é uma coleção de bases voxelizadas para blocagem, edição e exportação de malhas. Cada experimento tem um objetivo visual próprio e pode ser mostrado por semente. A utilidade para desenvolvedores é discutida a partir dos tipos de forma e das possibilidades de edição. A exportação criou 32 imagens, oito configurações nas sementes 0 a 3, em `results/figures/catalogo-procedural/`. [Catálogo, objetivos de cada variante e comandos](../../experiments/catalogo-procedural-jogos.md)

O [roteiro editorial de 02/12](../historico/roteiro-revisao-artigo-2026-12-02.md) registra como a recoleta entrou no manuscrito.
