# Dados da coleta histórica de 30/11/2026

As medidas da avaliação de 02/12 estão na [auditoria da recoleta](../benchmark-reconstrucao/README.md). O [CSV de treinos T4](treinos-t4.csv) desta pasta documenta os seis checkpoints reaproveitados.

Os CSVs usam UTF-8, vírgula entre campos e ponto decimal. Uma célula vazia representa medida ausente ou inaplicável. Os tempos por saída estão em segundos, a memória em bytes e as distâncias ao sólido em voxels de 0,16 m. [Protocolo](../../relatorios/historico/benchmark-final-protocolo.md) · [Tabelas históricas](../../relatorios/historico/benchmark-final-tabelas.md)

| Arquivo | O que cada linha representa |
| --- | --- |
| [saidas.csv](saidas.csv) | Uma tentativa original, identificada por método, recorte e semente. Os braços livres têm recorte vazio. O sufixo de um método neural identifica a semente de treino. `hash` identifica os voxels e `mask` localiza a máscara clássica no diretório de coleta |
| [referencias.csv](referencias.csv) | Um dos 52 interiores candidatos. O caminho parte de `data/processed` e a partição vem do manifesto final |
| [metodos.csv](metodos.csv) | Um braço ou checkpoint. Os sufixos `p05`, `p50` e `p95` indicam percentis entre saídas. Em `score_macro`, cada caverna de teste tem o mesmo peso |
| [por-caverna.csv](por-caverna.csv) | Um braço frente a uma caverna. Cada lote livre é comparado a três distribuições de referência. Somar `n` nesse arquivo contaria esse lote três vezes. `copy_score` é o controle de cópia do tamanho do lote daquela comparação |
| [repeticoes.csv](repeticoes.csv) | Uma medição adicional, excluída das contagens de qualidade. `matches` confere a identidade com a execução original. O piloto da semente 17 não registrou repetições temporais da semente de inferência 0 |
| [entre-treinos.csv](entre-treinos.csv) | Uma medida por representação, com mediana, mínimo e máximo entre as três sementes de treino |
| [treinos-t4.csv](treinos-t4.csv) | Um treino completo de 5.000 passos, com plataforma, versões, hash dos pesos, passo escolhido, tempo e pico de tensores alocados |
| [treinos-t4.json](treinos-t4.json) | Seis execuções verificadas. A lista `missing` está vazia |
| [ajuste.json](ajuste.json) | Pedidos, avaliações reutilizadas e finalistas das duas buscas. Nota nula indica que o candidato caiu fora da faixa de aptidão. A escolha final exige nota finita na validação |
| [ambiente.json](ambiente.json) e [hibridos-ambiente.json](hibridos-ambiente.json) | Plataforma da coleta principal e hashes da configuração, protocolo e coletor de cada série |
| [concluido.json](concluido.json) e [hibridos-concluido.json](hibridos-concluido.json) | SHA-256 do registro bruto de cada série CPU |

Em `saidas.csv`, `gen_s` mede a geração com parâmetros fixados. Para o CA guiado pela parede, `pre_s` mede o preparo do campo, que pode ser reutilizado entre sementes do recorte. `total_s` soma as duas parcelas e `total_clean_s` acrescenta a limpeza. Para a GAN, a última soma combina a inferência na T4 e a limpeza na CPU local. O transporte entre máquinas fica fora dessa conta. `removed_air` é a fração do ar original descartada e fica vazia para uma grade totalmente sólida. `wall_as_air` usa a parede medida como denominador. `rss_end_bytes` é a memória residente do processo ao terminar a geração. `process_peak_bytes` é o máximo acumulado do processo até então.

Os artefatos clássicos ficam em `results/benchmark_final/cpu` e `results/benchmark_final/hibridos`. Cada NPZ contém o vetor `bits` de `numpy.packbits`. Use `np.unpackbits(bits).reshape(64, 64, 64).astype(bool)` para recuperar a máscara. O agregador verifica cada chave, lê as máscaras e confere a forma e o hash dos voxels. [Comandos de reprodução](../../relatorios/historico/benchmark-final.md#reprodução)

## Artefatos da T4

O registro retém 64 saídas por checkpoint. As sementes de treino 17 vêm do [piloto arquivado](../../relatorios/complementares/gan-piloto-holdout-carste.md). Os quatro ZIPs foram fornecidos em `D:/TCC/Benchmark GAN` e copiados para `results/gans/`. Os hashes abaixo identificam os arquivos de retorno. Os hashes dos checkpoints e das avaliações estão no CSV de treinos.

| Arquivo | SHA-256 |
| --- | --- |
| `tcc-occupancy-29.zip` | `13333ed6be2270f99879f000500757f870118ee22cf74a6fa379b0a1be1c22ec` |
| `tcc-occupancy-43.zip` | `d70d7217cca5fee88844505cad846d5facca0252b13f6991448e8e08a66334f5` |
| `tcc-sdf-29.zip` | `6fb937b92d4878f871f2f25ff58846987ecafcc048102a14471886c7c94291b1` |
| `tcc-sdf-43.zip` | `df12f4be646b02e89b79711925d89e613fe1e7bf8cce21e477778f3d3b8d0495` |

Cada ZIP contém as saídas em `gan_<variante>_64/holdout_carste/train_seed_<semente>/teste/`. A coluna `seed` identifica o par `seed_N.npz` e `seed_N.field.npz`. Na semente de treino 17, o mesmo par está em `test_a39d10cd6732/` na pasta arquivada do modelo. Os campos contínuos e os pesos são artefatos locais. [Resultados por saída](saidas.csv) · [Treinos T4](treinos-t4.csv)
