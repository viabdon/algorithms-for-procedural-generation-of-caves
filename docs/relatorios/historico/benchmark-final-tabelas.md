# Tabelas comparativas do benchmark final

> **Coleta histórica de 30/11/2026.** [Auditoria da avaliação de 02/12](<../../auditoria/benchmark-reconstrucao/README.md>).

Resultados históricos do fold `holdout_carste`. [Dados por saída](<../../auditoria/benchmark-final/saidas.csv>) · [Protocolo](<benchmark-final-protocolo.md>) · [Complemento dos híbridos](<benchmark-final-complemento-rw.md>)

## Referências por caverna e partição

| Caverna | Partição | n | Ar (%) | EDT máxima (m) |
| --- | --- | --- | --- | --- |
| Archamps | Treino | 12 | 3,08 [2,28–4,98] | 0,86 [0,77–1,11] |
| Cascade de Môtiers | Treino | 17 | 3,89 [1,21–6,36] | 1,16 [0,58–1,39] |
| Markov Spodmol | Validação | 8 | 5,61 [1,80–7,79] | 1,33 [0,78–1,51] |
| Madeleine | Teste | 4 | 2,60 [1,59–5,13] | 0,84 [0,54–0,96] |
| Rupt du Puits | Teste | 3 | 9,91 [9,49–10,37] | 1,58 [1,58–1,72] |
| Vallorbe | Teste | 8 | 13,84 [10,31–16,62] | 2,09 [1,50–2,37] |

Mediana [P05–P95] entre recortes. Cada referência representa ar inferido na grade de 16 cm. A distância é entre centros de voxels.

## Rendimento de moldes estruturais antes e depois da limpeza

| Método | n | Brutos úteis | Limpos úteis | Ar removido (%) | Jogos |
| --- | --- | --- | --- | --- | --- |
| CA26 histórico | 64 | 0 | 64 | 6,71 | aceitável |
| CA27 sem guia | 64 | 58 | 64 | 0,00 | bom |
| RW de cena | 64 | 64 | 64 | 0,00 | bom |
| RW de pontos (r=1,5) | 64 | 64 | 64 | 0,00 | bom |
| RW de pontos (r=3) | 64 | 64 | 64 | 0,00 | bom |
| RW + SDF + CA (r=1,5) | 64 | 0 | 64 | 76,78 | aceitável |
| RW + SDF + CA (r=3) | 64 | 44 | 64 | 0,00 | aceitável |
| Geodos, primeiro CA | 64 | 0 | 63 | 84,59 | aceitável |
| Geodos, fluxo completo | 64 | 0 | 64 | 1,44 | aceitável |
| GAN ocupação (17) | 64 | 19 | 64 | 2,41 | aceitável |
| GAN ocupação (29) | 64 | 24 | 64 | 0,92 | aceitável |
| GAN ocupação (43) | 64 | 39 | 64 | 0,00 | aceitável |
| GAN SDF (17) | 64 | 19 | 63 | 1,59 | aceitável |
| GAN SDF (29) | 64 | 35 | 64 | 0,00 | aceitável |
| GAN SDF (43) | 64 | 16 | 64 | 0,13 | aceitável |
| Cópia do treino | 64 | 64 | 64 | 0,00 | controle |
| Grade sólida | 64 | 0 | 0 | — | controle |
| Flood fill, parede | 15 | 0 | 0 | 66,67 | controle |
| Flood fill, barreira fechada | 15 | 1 | 15 | 0,02 | controle |
| Sinal do SDF | 15 | 1 | 15 | 0,02 | controle |
| CA + SDF, busca genética | 75 | 58 | 75 | 0,00 | aceitável |
| CA + SDF, busca aleatória | 75 | 66 | 75 | 0,00 | bom |

A limpeza conserva o maior componente por faces. Ar removido é a mediana entre saídas com ar. Um molde útil tem ar e sólido, um componente, pelo menos 64 voxels nesse componente e EDT máxima de dois voxels ou mais. Os números entre parênteses nas GANs indicam a semente de treino.

## Custo de geração e de limpeza por volume de 64³ voxels

| Método | Plataforma | Geração (ms) | Volumes/s | Limpeza (ms) |
| --- | --- | --- | --- | --- |
| CA26 histórico | CPU | 30,0 [29,0–32,2] | 33,0 | 2,7 |
| CA27 sem guia | CPU | 27,0 [26,0–30,4] | 35,7 | 3,2 |
| RW de cena | CPU | 168,3 [160,8–201,8] | 5,8 | 2,0 |
| RW de pontos (r=1,5) | CPU | 41,9 [33,0–55,8] | 23,0 | 2,1 |
| RW de pontos (r=3) | CPU | 47,9 [37,5–63,4] | 20,1 | 2,2 |
| RW + SDF + CA (r=1,5) | CPU | 100,6 [91,2–113,9] | 9,9 | 2,1 |
| RW + SDF + CA (r=3) | CPU | 110,7 [98,2–125,2] | 8,9 | 2,2 |
| Geodos, primeiro CA | CPU | 78,0 [75,2–86,4] | 12,6 | 2,0 |
| Geodos, fluxo completo | CPU | 240,4 [232,3–260,6] | 4,1 | 2,2 |
| GAN ocupação (17) | T4 | 11,6 [11,4–11,9] | 86,1 | 2,1 |
| GAN ocupação (29) | T4 | 11,4 [11,3–11,7] | 87,1 | 2,2 |
| GAN ocupação (43) | T4 | 11,4 [11,3–11,5] | 87,7 | 2,3 |
| GAN SDF (17) | T4 | 11,9 [11,7–12,4] | 84,0 | 2,1 |
| GAN SDF (29) | T4 | 11,7 [11,6–12,1] | 84,9 | 2,2 |
| GAN SDF (43) | T4 | 11,7 [11,6–12,2] | 84,8 | 2,1 |
| Flood fill, parede | CPU | 7,2 [7,0–7,4] | 138,6 | 2,0 |
| Flood fill, barreira fechada | CPU | 6,8 [6,5–7,4] | 145,4 | 2,3 |
| Sinal do SDF | CPU | 38,9 [36,8–44,0] | 25,3 | 2,2 |
| CA + SDF, busca genética | CPU | 78,0 [73,8–89,7] | 12,6 | 2,3 |
| CA + SDF, busca aleatória | CPU | 91,1 [85,8–101,5] | 10,9 | 2,3 |

Geração em mediana [P05–P95], com preparação do SDF quando o CA usa a parede observada. A inferência T4 inclui a transferência do campo ao host. A limpeza foi cronometrada na CPU local em todos os braços. Vazão é serial e exclui limpeza, avaliação e gravação.

## Proximidade distribucional com as cavernas reservadas

| Método | Madeleine | Rupt du Puits | Vallorbe | Média | Carste |
| --- | --- | --- | --- | --- | --- |
| CA26 histórico | 10,019 | 10,062 | 10,162 | 10,081 | insatisfatório |
| CA27 sem guia | 9,784 | 8,728 | 8,771 | 9,094 | insatisfatório |
| RW de cena | 0,821 | 2,565 | 3,485 | 2,290 | aceitável |
| RW de pontos (r=1,5) | 0,704 | 2,445 | 3,363 | 2,171 | aceitável |
| RW de pontos (r=3) | 0,419 | 1,788 | 2,703 | 1,637 | aceitável |
| RW + SDF + CA (r=1,5) | 5,953 | 7,696 | 8,615 | 7,421 | insatisfatório |
| RW + SDF + CA (r=3) | 0,526 | 1,933 | 2,848 | 1,769 | aceitável |
| Geodos, primeiro CA | 6,975 | 8,719 | 9,638 | 8,444 | insatisfatório |
| Geodos, fluxo completo | 1,320 | 2,435 | 3,348 | 2,368 | aceitável |
| GAN ocupação (17) | 0,683 | 1,884 | 2,798 | 1,788 | aceitável |
| GAN ocupação (29) | 0,796 | 1,713 | 2,626 | 1,712 | aceitável |
| GAN ocupação (43) | 0,796 | 1,378 | 2,286 | 1,487 | aceitável |
| GAN SDF (17) | 0,727 | 2,194 | 3,110 | 2,010 | aceitável |
| GAN SDF (29) | 0,605 | 1,655 | 2,569 | 1,610 | aceitável |
| GAN SDF (43) | 0,738 | 1,972 | 2,886 | 1,865 | aceitável |
| Cópia do treino | 0,277 | 1,464 | 2,378 | 1,373 | controle |
| Grade sólida | 4,536 | 6,283 | 7,203 | 6,007 | controle |
| Flood fill, parede | 1,445 | 5,108 | 5,681 | 4,078 | controle |
| Flood fill, barreira fechada | 0,852 | 0,133 | 1,251 | 0,746 | controle |
| Sinal do SDF | 8,142 | 0,749 | 2,009 | 3,633 | controle |
| CA + SDF, busca genética | 1,484 | 1,349 | 1,391 | 1,408 | aceitável |
| CA + SDF, busca aleatória | 1,203 | 1,303 | 1,339 | 1,282 | aceitável |

Escore adimensional, menor indica maior proximidade. Média simples entre as três cavernas (4, 3 e 8 recortes). A classificação usa o controle cíclico de cópia com o mesmo tamanho de lote por braço e caverna. Os dois flood fills, o sinal do SDF e os dois CAs ajustados conhecem a parede do recorte de teste. O escore avalia distribuições de forma. A fidelidade de reconstrução requer uma referência espacial independente.

## Consistência dos métodos condicionados com a parede de entrada

| Método | n | Degeneradas | Parede como ar (%) | P05–P95 (%) |
| --- | --- | --- | --- | --- |
| Flood fill, parede | 15 | 2 | 0,00 | 0,00–0,00 |
| Flood fill, barreira fechada | 15 | 0 | 0,00 | 0,00–0,00 |
| Sinal do SDF | 15 | 0 | 38,59 | 31,55–44,43 |
| CA + SDF, busca genética | 75 | 0 | 97,96 | 77,07–99,19 |
| CA + SDF, busca aleatória | 75 | 0 | 97,90 | 82,29–98,92 |

O denominador de cada saída é o número de voxels da parede medida na janela. A tabela apresenta a mediana e a faixa entre os percentis 5 e 95. Os controles determinísticos usam 15 recortes. Os dois CAs usam cinco sementes em cada um desses recortes.

## Diversidade e proximidade ao treino nos braços sem entrada do recorte

| Método | Únicas (%) | Cópias | Entre pares (%) | Treino próximo (%) |
| --- | --- | --- | --- | --- |
| CA26 histórico | 100,0 | 0 | 24,191 | 15,818 |
| CA27 sem guia | 100,0 | 0 | 19,604 | 71,869 |
| RW de cena | 100,0 | 0 | 0,017 | 1,277 |
| RW de pontos (r=1,5) | 100,0 | 0 | 2,271 | 2,070 |
| RW de pontos (r=3) | 100,0 | 0 | 7,624 | 4,891 |
| RW + SDF + CA (r=1,5) | 100,0 | 0 | 1,430 | 1,658 |
| RW + SDF + CA (r=3) | 100,0 | 0 | 7,212 | 4,640 |
| Geodos, primeiro CA | 100,0 | 0 | 0,908 | 1,399 |
| Geodos, fluxo completo | 100,0 | 0 | 9,172 | 5,494 |
| GAN ocupação (17) | 100,0 | 0 | 4,836 | 2,938 |
| GAN ocupação (29) | 100,0 | 0 | 5,912 | 3,897 |
| GAN ocupação (43) | 100,0 | 0 | 5,395 | 4,300 |
| GAN SDF (17) | 100,0 | 0 | 3,834 | 2,472 |
| GAN SDF (29) | 100,0 | 0 | 5,169 | 3,313 |
| GAN SDF (43) | 100,0 | 0 | 4,742 | 2,938 |
| Cópia do treino | 45,3 | 64 | 5,283 | 0,000 |
| Grade sólida | 1,6 | 0 | 0,000 | 0,952 |

Lote de 64 saídas. Cópias são identidades exatas de máscara. As duas distâncias medem a porcentagem da grade com valores diferentes. Entre pares é a média dos 2.016 pares e treino próximo é a mediana da menor distância aos 29 recortes de treino.

## Treinos verificados das redes na GPU T4

| Modelo (semente) | Passo escolhido | Validação | Treino (s) | Pico (MiB) |
| --- | --- | --- | --- | --- |
| GAN ocupação (17) | 4500 | 0,315 | 482,2 | 231,4 |
| GAN ocupação (29) | 2750 | 0,502 | 472,4 | 231,4 |
| GAN ocupação (43) | 4250 | 0,315 | 468,7 | 231,4 |
| GAN SDF (17) | 2250 | 0,743 | 486,1 | 231,4 |
| GAN SDF (29) | 3250 | 0,426 | 471,3 | 231,4 |
| GAN SDF (43) | 4250 | 0,752 | 476,8 | 231,4 |

6 de 6 treinos verificados. Cada treino completo tem 5.000 passos. A seleção usa Markov Spodmol. O tempo inclui validação e o pico corresponde à alocação do PyTorch registrada durante o treino.

## Variação entre os treinos das GANs

| Medida | Ocupação | SDF |
| --- | --- | --- |
| Moldes brutos úteis (%) | 37,5 [29,7–60,9] | 29,7 [25,0–54,7] |
| Moldes limpos úteis (%) | 100,0 [100,0–100,0] | 100,0 [98,4–100,0] |
| Máscaras distintas (%) | 100,0 [100,0–100,0] | 100,0 [100,0–100,0] |
| Inferência mediana (ms) | 11,4 [11,4–11,6] | 11,7 [11,7–11,9] |
| Escore médio entre cavernas | 1,712 [1,487–1,788] | 1,865 [1,610–2,010] |

Mediana [mínimo–máximo] entre os treinos verificados de cada representação. Cada checkpoint tem o mesmo peso e usa as mesmas 64 sementes de geração. A faixa descreve a variação observada. Para o escore, valores menores indicam maior proximidade.
