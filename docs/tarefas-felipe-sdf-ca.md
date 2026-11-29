# Tarefas do Felipe — CA, Random Walk e algoritmo evolutivo

**Responsabilidades atualizadas em 02/11/2026; migração do Random Walk em `216f38d` a `e121f44`.** Felipe continua responsável pelo CA, já iniciou o progresso no Random Walk e, depois da estabilização desses geradores e da interface comum de métricas, implementará o algoritmo evolutivo. Flood fill e SDF real do Elaphes não são dependências do benchmark. Ver o [resumo quinzenal](relatorios/resumo-quinzenal-tcc-2026-10-18.docx), o [roadmap](roadmap.md) e as [tarefas de Pablo](tarefas-pablo-reconstrucao-modelos.md).


> **Atualização em 06/11/2026:** Felipe finaliza os clássicos e assume a coleta
> de métricas e a consolidação da tabela comparativa. Pablo inicia GAN, PCGRL e
> PCGARL; as definições comuns são acordadas pela dupla. As atribuições antigas
> a Pablo de coleta principal e de entrega da interface ficam superadas. O
> código da branch CA foi incorporado à main e à branch neural em `a7dd1e7`;
> a integração do CA ao benchmark continua pendente.

## Coleta e tabela comparativa

- [ ] Corrigir a integração do CA, testar importação e execução de ponta a ponta.
- [ ] Acordar com Pablo métricas estruturais, casos degenerados e a versão do
  esquema, usando `structural-v1` e sem assumir que o protocolo final já existe.
- [ ] Registrar por execução algoritmo, variante, configuração, revisão, seed,
  repetição, hardware/backend, métricas, custos, falhas e caminho do NPZ.
- [ ] Evoluir o CSV com versão de esquema e escrita sequencial; preservar
  resultados anteriores e registrar ausência de leituras como dado ausente.
- [ ] Separar treinamento, ajuste, geração e visualização; calcular sumários e
  dispersão por condição, distinguindo seeds de repetições de tempo.

Os resultados históricos abaixo identificam suas revisões; as tarefas seguem
o estado verificado neste checkout e o [roadmap](roadmap.md).

## Divisão de trabalho deste plano

Felipe finaliza a integração dos clássicos e conduz coleta de métricas e tabela comparativa; o algoritmo evolutivo continua planejado. Pablo conduz a frente neural. Os dois fecham juntos métricas, sementes, orçamento e hardware.

Em 02/11/2026 o gerador de Random Walk do pacote passou a ser o porte do projeto base feito pelo Felipe (ver [Random Walk](random-walk.md)), no lugar do random walk de 6 direções criado na estrutura inicial do projeto (`cab2d1e`, Pablo). Felipe conduz sua integração e experimentos no benchmark.

## Base disponível

- [x] CA básico produz matriz binária e histórico; falta adaptar a saída ao contrato `Volume3D` booleano em ZYX (`True = ar`).
- [x] O benchmark inicial mede tempo de geração, pico de RSS, proporção de vazio, fração da maior componente e estatísticas da transformada de distância.
- [x] Na branch `CA`, a contagem de vizinhos foi vetorizada por convolução 3D; testes comparam o resultado à versão em laço para bordas determinísticas. O modo de borda aleatório não é reproduzível bit a bit.
- [x] Na branch `CA`, há seeds e resultados NPZ, menu de execução/visualização, pesos espaciais opcionais e teste de equivalência do CA sem peso com peso zero. O peso é somado à contagem de vizinhos antes do limiar em cada iteração.
- [x] A branch inclui um amostrador de recursos do processo com tempo, CPU e RSS, além de GPU/VRAM quando disponíveis. A interpretação e a comparabilidade dessas medidas ainda dependem de protocolo.
- [ ] Os resultados comparáveis e a dispersão entre sementes ainda precisam ser coletados no protocolo comum.

## Prioridade imediata — consolidar CA e Random Walk

- [ ] Reparar a integração da branch com o benchmark, em versão própria do Felipe: `run_generation_benchmark.py`, `src/cavegen/menu.py` e os testes vieram da `main` usando `generate_cellular_automata`, `threshold_open_neighbors` e `keep_border_solid`, que o pacote do CA não tem. Até lá, `tests/test_menu.py` e `tests/test_experiment_records.py` falham na importação.
- [ ] Depois da correção, executar um caso pequeno de ponta a ponta e conferir contrato `Volume3D`, formato NPZ, linha CSV e tempo medido antes de iniciar a coleta final.
- [x] Registrar a configuração inicial `baseline_32.yaml`: volume ZYX `32³`, sementes `0` a `4` e parâmetros dos dois geradores clássicos.
- [x] Acordar `64³` em ZYX como grade das medições finais. `baseline_32.yaml` é configuração inicial, não o protocolo final.
- [ ] Fixar com Pablo sementes, repetições de medição, orçamento de ajuste, hardware e versões. A escala física do voxel só será declarada se houver conversão conhecida.
- [ ] Criar a configuração final do CA em `64³` ZYX, separada de `baseline_32.yaml`, com probabilidade inicial, sensibilidade, iterações e regra de borda registradas. Evitar a borda aleatória na comparação que exige reprodução bit a bit, ou controlar explicitamente seus sorteios.
- [ ] Reexecutar o CA básico e, depois do ajuste, o CA com parâmetros escolhidos; conferir arquivos NPZ e linhas CSV, registrar configuração e variação entre sementes.
- [x] Escolher a variante do Random Walk e integrá-la ao contrato público `Volume3D`: a ponderada por waypoints do projeto base. O benchmark e `python -m cavegen` já passam `caverna` e `raio_voxels`, mas só executam depois da integração do CA.
- [ ] Registrar os parâmetros do Random Walk, sua proveniência e as decisões de voxelização; manter o protótipo por waypoints separado do baseline quando houver condicionamento por dados reais. O gerador por waypoints é hoje o único Random Walk do pacote, então essa separação precisa ser revista com o Pablo.
- [ ] Executar casos pequenos dos dois geradores contra a interface comum de métricas.
- [ ] Inspecionar conectividade, componentes e ocupação, inclusive volume sem ar e volume quase todo aberto. Conferir a semântica das bordas no relatório.
- [ ] Registrar que a transformada de distância ao sólido depende da resolução e do espaçamento; seus resumos não são automaticamente a largura de todos os túneis.

## Extensão em protótipo — CA com campo de controle

- [x] Implementar a soma de um peso espacial à contagem de vizinhos do CA. Testes cobrem peso positivo/negativo, shape incompatível e equivalência entre ausência de peso e peso zero.
- [x] Criar um pipeline experimental em `random_walk_temp/`: portar a caminhada ponderada por waypoints de um projeto base, voxelizar os caminhos em tubos e calcular a distância à borda (`101aa24`, `2cf8f8c`, `a58155e`). O raio padrão de 1,5 voxel em `64³` foi escolhido para manter o túnel representável, mas engrossa a geometria em relação ao original. A caminhada e a voxelização foram depois migradas para o pacote (seção [Random Walk](#random-walk-ponderado-do-projeto-base)); o SDF não.
- [x] Adotar como contrato de SDF sintético o sinal positivo no interior do vazio, negativo no exterior sólido, zero na borda e distância euclidiana em voxels, na grade ZYX. O protótipo de SDF do Random Walk seguia esse sinal e unidade.
- [ ] Consolidar um campo de controle independente do scan de teste, com origem, regra de borda e parâmetros registrados, preservando o contrato acima. Os waypoints do Random Walk vêm de cavernas reais do projeto base.
- [ ] Comparar CA básico e condicionado com sementes e orçamento equivalentes, medindo ocupação, conectividade, aderência ao controle permitido, diversidade e custo. Separar o efeito do controle da geração sem condicionamento.

## Random Walk ponderado do projeto base

Detalhes, números medidos e limites em [Random Walk](random-walk.md).

- [x] Exportar os grafos de waypoints da cena do projeto base (3D-Cave-Generation, `7a6c617`) para `configs/random_walk/` (`example`, `knotlow_cavern`, `upper_long_churns`, `odins_mine`) com `exportar_cena.py`. O grafo de cada YAML é idêntico ao da cena nas quatro cavernas; o gerador lê os YAMLs versionados. Commit `216f38d`.
- [x] Migrar `random_walk_temp/` para `src/cavegen/generators/random_walk/` sem mudança de lógica, com `generate_random_walk(...) -> Volume3D` e `RandomWalkGenerator`, apagando o protótipo e o `random_walk.py` de 6 direções. Evidência: NPZ da seed 1 das quatro cavernas (caminhos, inícios, classificação `64³`) idênticos bit a bit aos do protótipo; `tests/test_random_walk.py` (17) e `tests/test_random_walk_fidelidade.py` (15); suíte com 93 testes em `fe3fd04`, só `test_f32` falhando (`PermissionError` do Windows, anterior). Commits `df9b27b`, `fe3fd04` e `e121f44`.
- [x] Criar o menu de terminal do Random Walk no padrão do CA: gera com caverna, seed, lado, raio e, opcionalmente, `weight`, `k` e `spacer` limitados às faixas do C#, grava `results/result_000.npz` medindo com `track_resources` e plota caminhos ou grade classificada. Evidência: `tests/test_random_walk_menu.py` (6); suíte com 99 testes em `e121f44`, só `test_f32` falhando. Commit `658d397`.
- [ ] Avisar o Pablo de que `src/cavegen/generators/random_walk.py` foi substituído pelo pacote (`caverna`, `weight`, `k`, `spacer`, `raio_voxels` no lugar de `steps` e `brush_radius`) e de que o merge da `main` de 04/11/2026 adaptou o lado do Random Walk no benchmark, em `src/cavegen/menu.py`, nas configurações e nos testes dele, trocando `SystemMonitor` por `ResourceSampler`. O lado do CA ficou como ele escreveu e não importa neste checkout até a integração própria do Felipe. Aceite: Pablo ciente.
- [x] Fazer o benchmark aceitar o Random Walk novo. Feito no merge da `main` de 04/11/2026; o import do CA segue pendente na integração própria do Felipe.
- [ ] Escolher com o Pablo a caverna de waypoints do protocolo (padrão atual `knotlow_cavern`). Aceite: caverna registrada na configuração final e nos metadados, e nenhuma das cavernas reais usadas como waypoints (Knotlow, Upper Long Churns, Odins Mine) usada como referência de avaliação do Random Walk.
- [ ] Se o GA buscar nos parâmetros do Random Walk, decidir com o Pablo se respeita as faixas do C# (`weight` em [0,1; 1], `k` e `spacer` inteiros em [1, 30]); hoje `generate_random_walk` aceita valores contínuos e fora delas. Aceite: limites escritos no espaço de busca.
- [ ] SDF do Random Walk, quando o Felipe decidir retomá-lo: migrar ou reescrever a etapa `sdf_caminhada.py` (histórico em `a58155e`) e regravar a origem do peso 002 do CA, que aponta para `random_walk_temp/npz/knotlow_cavern_seed001_64_sdf.npz`, arquivo que não existe mais. Aceite: SDF gerado pelo pacote igual ao do peso 002 ou diferença explicada.
- [ ] `configs/random_walk/` é encontrado por caminho relativo ao arquivo (`parents[4]`); funciona só rodando do repositório ou de instalação editável. Aceite: decisão registrada de manter assim (e onde o protocolo roda) ou de trocar o mecanismo.

## Ferramentas auxiliares (fora da comparação)

Decididas pelo Felipe em 28/11/2026.

- [x] Desacoplar a `random_walk_points` do SDF: ela grava só o volume, e o SDF sai da tool `sdf/`, que passou a aceitar o NPZ de resultado (chave `matrix`, com `metadata` opcional; o nome do campo leva a pasta da ferramenta). Saíram da `random_walk_points` o `peso.py`, a pasta `npz/` e a linha no `.gitignore`. Evidência: o `peso_005` do CA sai idêntico pelo caminho novo, `sdf.py <result> --log 2` seguido de `cellular_automata.pesos <sdf>` (diferença máxima 0,0), e os testes do peso em `tests/test_random_walk_points.py` e `tests/test_sdf.py` provam isso. O volume em `matrix` é classificado por erosão, e não pelo flood fill, para a rocha cercada de vazio continuar negativa (achado do revisor). Suíte com 489 testes em 28/11/2026, com as mesmas 8 falhas de antes da mudança (caminho curto do Windows em `test_run_reference_voxelization`, `test_f32`, `test_plot_volumes`, imports de `test_menu` e `test_experiment_records`).
- [x] Implementar a tool `ca_geodes` conforme as regras confirmadas em [`src/cavegen/tools/ca_geodes/README.md`](../src/cavegen/tools/ca_geodes/README.md): generator, results, plot com as seis etapas, menu, `tests/test_ca_geodes.py` (23 testes) e `tests/test_ca_geodes_revisor.py` (11, do revisor). O raio dos túneis (`2 · SDF + 2`) e o segundo CA (s=10, 40 iterações) foram calibrados. Evidência: resultados 001 a 005 com plots, de 90% a 100% dos nós da rede no mesmo pedaço com proporção 0,25.
- [x] Decidir o dilema da calibração da `ca_geodes` (rede ligada com caverna em bloco ou caverna menor com rede solta). Decidido pelo Felipe em 28/11/2026: menos geodos (proporção 0,22), mesma sensibilidade e iterações nos dois CAs (10 e 12), túneis mais finos que antes (`SDF + 1,5`, raio típico 2,5) e escavados na matriz inicial do segundo CA. Evidência: resultados 006 a 011, todos com 100% dos nós da rede no mesmo pedaço e caverna final entre 3,8% e 6,1% de vazio.
- [ ] Decidir qual regra fica como padrão da `ca_geodes`: a da rodada 3 (túneis escavados, raio 2,5, liga a rede inteira) ou a da rodada 4, que o Felipe preferiu (túneis só no peso, raio 4, a do resultado 004). A rodada 4 se parte quando os túneis são longos (016 a 018); com 160 iterações no segundo CA ela se liga, mas a caverna sobe para 9% a 12% de vazio. As quatro rodadas estão documentadas no README da tool. Aceite: padrão escolhido e registrado.
- [ ] Decidir o destino dos targets isolados da `ca_geodes` (de 3 a 7 por caverna com 0,22, que são os pedaços soltos da caverna final) e dos túneis que cruzam outro geodo (de 0 a 1 por caverna com 0,22). Aceite: decisão registrada no README da tool.

## Etapa seguinte — algoritmo evolutivo para os dois geradores

**Desenho do GA do CA decidido pelo Felipe em 12/11/2026.** Justificativa e limites em [ajustes metodológicos](methodology-adjustments.md#3-extensões-condicionadas-e-neurais). Estado verificado na branch `CA` em 28/11/2026 (`1fe2c39`): o GA está implementado em `cellular_automata/genetico/` e os testes dele passaram na suíte. Os itens abaixo seguem abertos até a conferência de cada critério de aceite. A busca aleatória de controle e o IoU entre seeds foram medidos de forma [exploratória](experiments/duvidas-2026-11-28/README.md); o valor do acréscimo, a escolha da iteração e a caverna fora da busca continuam sem decisão. O caminho até o artigo está no [mapa de evidências](artigo-evidencias.md).

Resumo do desenho: pacote `src/cavegen/generators/cellular_automata/genetico/` (até 22/11/2026, `src/cavegen/optimization/genetic/`), organizado em pipeline (`1_entrada/` → `campos.py` → `busca.py` → `resultados.py`, ver o README da pasta), com `algoritmo.py` (motor genérico, reaproveitável no Random Walk), `aptidao.py` (nota e penalidades) e `ca.py` (cromossomo e limites do CA); grade sempre `64³` ZYX; peso e alvo vindos do mesmo campo de cada caverna avaliada (padrão: só o Elaphes; revisão de 22/11/2026 em [ajustes metodológicos](methodology-adjustments.md#3-extensões-condicionadas-e-neurais)); borda sempre `NEAREST`; orçamento contado em avaliações; saídas em `results/`, fora do Git.

### Pré-requisitos do CA

- [x] `generate_seed_matrix` sorteia por `numpy_rng(seed)`, e não pelo `np.random` global, que tornava a busca irreprodutível. Feito em `89a28bf`; as seeds antigas continuam valendo pelo npz gravado, mas não se regeneram pelo número. Aceite: teste em `tests/` mostra que a mesma seed gera matriz idêntica bit a bit em duas chamadas, mesmo com o estado do `np.random` global alterado entre elas; suíte passando; commit citado aqui.
- [x] Tratamento de borda `NEAREST`: fora da grade replica a célula de borda mais próxima, o que é neutro, determinístico e deixa a caverna atravessar a beirada da grade. Não é gene. `RANDOM` continua no CA porque os results 008 e 009 o usam, mas fica fora do GA. Feito em `89a28bf`. Aceite: teste compara `NEAREST` com a versão em laço (oráculo) e mostra resultado bit a bit igual em duas execuções; suíte passando; commit citado aqui.

### GA do CA

- [ ] Motor genérico em `algoritmo.py`: população inicial sorteada dentro dos limites por `numpy_rng(seed)`, seleção por torneio, cruzamento, mutação e elitismo, sem nada específico do CA. Aceite: teste com aptidão sintética de ótimo conhecido mostra que o motor se aproxima dele; mesma seed reproduz a mesma sequência de populações; número de avaliações gasto nunca passa do orçamento declarado.
- [ ] Cromossomo e limites do CA em `ca.py`. Genes: `chance_inicial` (0,2 a 0,8, de 0,02 em 0,02) e `sensibilidade` (inteiro, 1 a 20); as faixas foram medidas com o alvo antigo (limiar −3) e não foram refeitas. A escala do log do peso foi gene até 15/11/2026 e hoje é fixa, por decisão metodológica (o decalque): em 1 até 22/11/2026 e em 2 desde então (decisão do Felipe, a mesma escala dos pesos que ele usa no CA). Iterações não são gene (ver a nota por passo abaixo) e borda não é gene (`NEAREST` fixo). Aceite: limites e tipo de cada gene escritos no código e gravados em cada execução; teste mostra que todo candidato sorteado, cruzado ou mutado fica dentro dos limites.
- [ ] Alvo da aptidão: desde 22/11/2026, o campo do peso de cada caverna (o SDF com log de escala 2, sem limiar, gravado pela etapa 2 do pipeline) mais um acréscimo em todo voxel (`ACRESCIMO_ALVO`, decisão do Felipe), fixo durante a busca; o GA não altera o alvo. O acréscimo foi 1 em `ga_015` e é 1,5 desde `ga_016`; **o valor está em aberto**, e escolher o que entra no TCC é tarefa pendente. Com 1,5, a borda (SDF 0) e a primeira camada de fora passam a ser positivas: no Elaphes `64³` são 2.170 voxels positivos (292 internos, 783 de borda e 1.095 da primeira camada de fora); no Indian Tunnel `64³`, 2.604 (com 1, eram 1.075 e 1.243). Antes do acréscimo, no mesmo dia, o alvo era o próprio peso (log x1, 292 e 265 positivos). De 12/11 a 22/11/2026 o alvo foi o SDF com limiar `L = −3` e log (5.201 positivos no Elaphes). Aceite: o arquivo de cada caverna e sua manipulação (limiar, log, origem, sha256) ficam gravados nos metadados de cada execução; teste mostra que o alvo é o mesmo array antes e depois da busca.
- [ ] Nota em `aptidao.py`: soma do campo-alvo nos voxels vazios (`VOID`, 1) da caverna gerada dividida pela soma do campo positivo; máximo 1. Aceite: testes com volumes construídos à mão (vazio exatamente na região positiva dá 1; tudo rocha dá 0; vazio só na região negativa dá nota negativa).
- [ ] Nota por passo: o CA roda sempre as 40 iterações e a nota é calculada a cada passo (custo de ~0,24 ms por nota em `64³`, informado pela sessão principal em 12/11/2026). A melhor iteração, escolhida pela média entre as seeds de ajuste e depois entre as cavernas, é uma só para todas as cavernas e faz parte do resultado do candidato. Aceite: teste mostra que a iteração registrada é a de maior nota média; o máximo de iterações fica gravado na execução.
- [ ] Faixa de vazio aceita, relativa ao número de voxels positivos do alvo de cada caverna e não à grade: vazio abaixo de 0,5× ou acima de 5× os positivos → nota mínima (`-inf`) naquele passo. Com o alvo de 22/11/2026: de 146 a 1.460 voxels no Elaphes e de 132,5 a 1.325 no Indian Tunnel (de 2.600,5 a 26.005 no Elaphes com o alvo antigo). Uma seed fora da faixa num passo leva a nota do candidato naquele passo a `-inf`. **Sem parada antecipada desde 22/11/2026:** a faixa só decide a nota, e o CA não para por vazio demais, vazio de menos nem convergência. **Pendente:** na validação curta de 22/11/2026, só 5 de 32 candidatos únicos ficaram na faixa no Elaphes; rever os fatores ou as faixas dos genes é decisão do Felipe. Aceite: regra escrita e testada com volumes dentro e fora da faixa; o CA roda todas as iterações e encher ou esvaziar a grade dá a nota mínima.
- [ ] Penalidades e registro estruturais: `component_count` e `largest_component_ratio` de `src/cavegen/metrics/structural.py` entram como penalidade e/ou registro, não como nota principal. Aceite: forma e peso da penalidade (ou a decisão de só registrar) escritos em `aptidao.py` e nos metadados; testes com volume de uma componente e de várias componentes.
- [ ] Seeds e orçamento: cada candidato roda o CA nas 5 seeds de ajuste (1 a 5; eram 3 até 22/11/2026), em cada caverna, e recebe a média; os melhores são avaliados nas 10 seeds reservadas (101 a 110), nunca vistas na busca, em todas as cavernas; orçamento = número de avaliações. Aceite: listas de seeds de ajuste e reservadas disjuntas, gravadas na execução, com teste que falha se houver interseção; número de seeds por candidato e orçamento total fixados antes da coleta. Não selecionar parâmetros usando os resultados reservados.
- [ ] Metadados de cada execução em `results/` (fora do Git): `viraram_1`/`viraram_0` por passo (mudanças), `historico` (faixa de vazio), tempo medido por `track_resources` (gravado, fora da nota), além de genes, limites, constantes de corte, alvo e seeds. Oscilação: descartada. Aceite: uma execução pequena grava esses campos e um teste os lê de volta.
- [ ] Controle de "cópia pura": nota do próprio peso binarizado (peso > 0 vira vazio), sem rodar o CA, nas mesmas condições do campeão. Obrigatório, porque peso e alvo vêm da mesma caverna; desde 22/11/2026, com o alvo igual ao peso, ela vale exatamente 1 em toda caverna e é a única referência (o teto trivial saiu). Aceite: nota da cópia pura de cada caverna registrada ao lado da nota do campeão nas seeds reservadas.
- [ ] Busca aleatória de mesmo orçamento como controle do GA do CA (só sorteia, sem seleção nem cruzamento: não é um GA; atalho `uv run poe busca-aleatoria`). Aceite: mesmas seeds de ajuste, mesmas cavernas, mesmo número de avaliações e mesmas seeds reservadas; notas dos dois campeões e tempo total de busca registrados.
- [ ] Várias cavernas na busca (**decidido em 22/11/2026**): o mesmo candidato é avaliado em várias cavernas dentro da busca (`--cavernas`), com a média entre elas como nota do ranking e a nota de cada caverna, o mínimo, o máximo e o desvio gravados. Já há o Indian Tunnel `64³` (`indian_tunnel_temp/npz/indian_tunnel_surface_64.npz`, campo em `cavegen/tools/sdf/npz/indian_tunnel_surface_64_sdf_log1.npz`). Isso mede robustez entre as cavernas da busca, **não generalização**: as seeds reservadas só trocam o ruído inicial, e os melhores são conferidos nas mesmas cavernas. Avaliar numa caverna que fique fora da busca (a proposta antiga de generalização) continua **pendente de decisão**. Aceite: campo de cada caverna gerado pela mesma ferramenta e manipulação (`--log 1`), e execução com mais de uma caverna registrada.
- [ ] Relatórios legíveis de cada execução (22/11/2026): `ga_NNN_melhores.md` e `ga_NNN_relatorio.html` com as figuras, gerados pela etapa 4 a partir do npz. Aceite: abrir a lista e o relatório de uma execução sem escrever código; `tests/test_genetico_pipeline.py` passando.
- [ ] Revisão pelo `revisor` antes de qualquer coleta: reprodutibilidade, vazamento entre seeds de ajuste e reservadas, contagem do orçamento. Aceite: revisão concluída sem bug aberto e suíte passando.

### Random Walk e comparação

- [ ] Definir cromossomo e limites dos parâmetros do **Random Walk** conforme a variante escolhida, sem forçar os mesmos parâmetros ou codificação do CA. O motor de `algoritmo.py` deve servir sem mudança; a aptidão do Random Walk ainda não foi decidida.
- [ ] Comparar o algoritmo evolutivo de cada gerador com busca simples de igual orçamento. Registrar número de avaliações e tempo total de busca; medir separadamente o tempo de gerar um volume com a configuração escolhida.

## Orçamento, repetições e hardware a fechar com Pablo

- [ ] Separar sementes diferentes para medir diversidade geométrica de repetições da mesma configuração para estimar variação de tempo. Definir quantidades antes da coleta e registrar cada execução.
- [ ] Usar o rastreador de CPU/RSS e de GPU/VRAM quando disponível, anotando máquina, threads, backend e versões. Verificar o intervalo de amostragem e execuções curtas; célula vazia de GPU significa leitura ausente.
- [ ] Manter o CA otimizado na CPU para o protocolo inicial. Não é necessário portá-lo para GPU porque GAN/PCGRL treinam no Colab. Uma porta para GPU seria experimento separado de aceleração, com teste de equivalência, transferências e sincronização medidos.
- [ ] Entregar a Pablo os resultados de CA e Random Walk, antes e depois do ajuste, e, se houver, variantes condicionadas, sempre com configuração, sementes, métricas e ambiente. Custos de CPU local e GPU do Colab devem ser apresentados por ambiente, sem uma classificação direta de velocidade entre máquinas diferentes.

## Limite da frente real

O PLY do Elaphes observa parede, não o interior. O pacote `cavegen.tools.sdf` usa a inundação de seis vizinhos de `cavegen.tools.flood_fill` e a EDT para produzir um campo experimental da grade de **parede** `64³`: 783 voxels de borda, 292 classificados como internos e 26 vazios fechados encontrados. O sinal é positivo no interno e negativo no externo, em voxels. Como entradas e frestas permitem comunicação com o exterior, esse "interno" não valida o ar transitável da caverna. O valor de IoU 0,49 relatado no diário da branch é uma sobreposição diagnóstica com a grade derivada do scan, não IoU volumétrica contra `VOID` real. As malhas avaliadas também não forneceram classificação interior/exterior confiável. Assim, esse campo não deve ser apresentado como SDF real validado nem como referência de avaliação. No GA do CA, ele vira peso e alvo da aptidão (com limiar `L = −3` no alvo de 12/11 a 22/11/2026; desde então, o mesmo campo com log, sem limiar); a nota mede aderência a esse campo, não ao vazio real do Elaphes.

Para cada mudança Python com contrato observável, adicionar teste em `tests/`; antes de concluir, executar a suíte e uma importação ou exemplo pertinente.
