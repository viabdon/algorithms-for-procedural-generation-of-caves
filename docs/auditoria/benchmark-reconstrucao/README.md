# Dados da avaliação científica de carste

Coleta de 02/12/2026, fold `holdout_carste`. O campo `source` identifica a recoleta em CPU (`cpu_recoleta`) e os registros neurais preservados da T4 (`t4_historico`). Os identificadores dos arquivos de origem estão em [`ambiente.json`](ambiente.json).

| Arquivo | Unidade de análise |
| --- | --- |
| [`saidas.csv`](saidas.csv) | Uma máscara por semente e recorte para CA e RW, ou por semente de inferência e checkpoint para as GANs. |
| [`por-recorte.csv`](por-recorte.csv) | Um método condicionado e um recorte. As medidas são medianas entre as sementes. `n_surface` conta as saídas em que as duas superfícies puderam ser medidas. |
| [`por-caverna.csv`](por-caverna.csv) | Um método condicionado ou checkpoint por caverna. As medidas espacialmente pareadas são medianas dos recortes dessa caverna. Cada lote neural foi comparado às três cavernas. |
| [`metodos.csv`](metodos.csv) | Um método. Nas métricas pareadas, média das medianas das cavernas. Nas GANs, a mediana dos escores entre os três treinos vem com mínimo e máximo. |
| [`referencias.csv`](referencias.csv) | Um interior candidato e seus descritores. |
| [`guias.json`](guias.json) | Um recorte e a origem da grade, os waypoints em XYZ local, o estado do caminhante e os hashes dos arquivos do grafo usados no RW. |
| [`ajuste.json`](ajuste.json) | Candidatos e tempos da busca e da validação do CA. A busca aleatória aparece como controle interno do ajuste. O campeão do GA é a configuração usada nas saídas de teste. |
| [`repeticoes.csv`](repeticoes.csv) | Duas repetições da semente zero de cada método em CPU, no primeiro recorte. |
| [`complexidade.csv`](complexidade.csv) | Linhas de código e dependências Python dos símbolos atribuídos à geração, por método. |
| [`cobertura-imagens.json`](cobertura-imagens.json) | Registro das imagens de reconstrução exportadas e dos ZIPs T4 necessários para completar o lote. |

`gen_s` é a medida na plataforma de origem. Em CPU, cobre até a máscara booleana. Na T4, cobre até o campo contínuo no host. `pre_s` é a preparação por recorte e pode ser reutilizada. As distâncias de superfície estão em metros. `air_iou` e as razões são frações. Os campos pareados das GANs ficam vazios. Os nomes e hashes no CSV identificam as máscaras locais em `results/benchmark_final/reconstrucao/mascaras`. Os detalhes dos seis treinos permanecem no [arquivo original da T4](../benchmark-final/treinos-t4.csv). [Protocolo e reprodução](../../relatorios/escrita/benchmark-reconstrucao-protocolo.md)
