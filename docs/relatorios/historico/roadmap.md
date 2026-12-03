# Roadmap do TCC

> **Registro histórico.** Plano de trabalho registrado em 30/11, anterior à recoleta. [Fontes para a escrita](../README.md)

**Atualizado em 30/11/2026.** O benchmark de encerramento comparou os clássicos em CPU e as duas GANs em Colab T4. A auditoria verificou seis treinos no fold cárstico. A generalização em novas cavernas e a transferência para Indian Tunnel ficaram como extensões. [Benchmark final](benchmark-final.md) · [Linha do tempo](linha-do-tempo-do-tcc.md)

A decisão de retorno ao pipeline de volumes gerados permanece vigente: não há
interior real validado do Elaphes, logo SDF real e IoU volumétrica contra o
scan estão fora do benchmark. Os documentos externos do projeto de TC,
inclusive os denominados atualizados, antecedem esse rollback. O
[resumo quinzenal](resumo-quinzenal-tcc-2026-10-18.docx), a
[arquitetura](architecture.md) e a [metodologia](methodology-adjustments.md)
registram os limites e os experimentos preservados.

## Base integrada e limitações verificadas

- [x] `Volume3D` booleano ZYX (`True = ar`), NPZ e extração de malha para
  visualização; leitores incrementais de PLY/F32 e voxelização diagnóstica da
  superfície. A superfície do scan não representa o ar interior.
- [x] Pacotes de CA com peso espacial e Random Walk ponderado por waypoints,
  testes e ferramentas próprias. A origem dos waypoints condiciona a
  independência do Random Walk; detalhes em [Random Walk](../../random-walk.md).
- [x] `evaluate_structure`, contrato `structural-v1`, casos degenerados e
  testes de métricas geométricas; ver [métricas estruturais](../../metricas-estruturais.md).
- [x] Código de registro incremental CSV, configuração inicial `64³` e
  amostragem de recursos; isso não comprova uma coleta final ou integração
  funcional do benchmark. Esquema e protocolo de hardware ainda precisam evoluir.
- [ ] Concluir a integração do CA: em `a7dd1e7`, benchmark e menu importam
  `generate_cellular_automata`, ausente no pacote atual. A suíte local executou
  116 testes com 2 erros de importação e 2 ignorados em 06/11; os módulos de
  testes do menu e dos registros são os afetados. Felipe conduz a correção.
- [ ] Substituir a referência obsoleta do peso 002 do CA ao SDF removido com
  `random_walk_temp/`, se essa extensão voltar ao escopo.
- [x] Preparar a infraestrutura GAN: auditoria, folds por caverna, variantes
  ocupação/SDF, treino/checkpoints, inferência, avaliação e notebook Colab.
- [x] Substituir, no piloto da GAN, as grades globais por recortes de
  galerias com escala física de 16 cm. O manifesto ativo registra os 52
  candidatos aprovados na triagem. [Auditoria](../../auditoria/gan/README.md#manifesto-ativo-de-galerias-a-16-cm)
- [x] Treinar e avaliar ocupação e SDF no piloto cárstico com a semente
  de treino 17 e 259 saídas por variante. [Resultados do piloto](../complementares/gan-piloto-holdout-carste.md)
- [ ] Preparar o primeiro ensaio de PCGRL. PCGARL aguarda definição.

## Frente de Felipe — clássicos, métricas e tabela

- [ ] Finalizar CA e Random Walk, corrigir integração ao benchmark e validar
  importação, teste pequeno de ponta a ponta, NPZ e registro no CSV.
- [ ] Confirmar com Pablo conectividade, spacing, degeneração, métricas comuns,
  resolução `64³`, seeds independentes, repetições, parâmetros e versões antes
  da coleta final. Testes pequenos de desenvolvimento podem usar outras grades.
- [ ] Padronizar tempo, CPU/RSS e GPU/VRAM quando disponíveis; separar geração,
  ajuste, treino, inferência, transferência e visualização. Registrar leituras
  indisponíveis como ausentes, não zero.
- [ ] Consolidar tabela com um registro por execução e arquivos preservados:
  identificação, código/configuração, algoritmo/variante, seed, repetição,
  hardware/backend, tempo por etapa, métricas, falhas e caminho do volume.
  O esquema existente exige cabeçalho fixo e um escritor sequencial; versionar
  eventual extensão e migração sem misturar colunas incompatíveis.
- [ ] Definir sumários e dispersão por condição, distinguindo sementes de
  geometria de repetições de tempo. Não comparar diretamente tempos de máquinas
  distintas como se medissem o mesmo ambiente.
- [ ] Se houver ajuste evolutivo, definir espaços, aptidão, orçamento e sementes
  reservadas; comparar com busca simples e relatar custo de busca separado.
- [ ] Implementar e avaliar a proposta de linha central por Random Walk de
  Felipe. Começar com um recorte em falha e depois comparar o eixo atual
  com o candidato no lote de junções. O trabalho consta como proposta na
  branch `r-walk-center-line`. [Plano da comparação](../../planejamento-recortes-voxelizacao.md#proposta-de-linha-central-por-random-walk)

## Frente de Pablo — modelos neurais

- [ ] Adicionar **Visualizar resultados da GAN** ao menu. Selecionar uma
  execução exportada e uma semente, mostrar os metadados e as métricas
  de `evaluation.json` e abrir a máscara `seed_N.npz` em Plotly.
  Reutilizar o visualizador de volumes e manter a inspeção independente
  do treino e da inferência.
- [ ] Na outra máquina, executar o primeiro ensaio de montagem com
  máscaras das GANs e registrar o plano e a conectividade da união.
  [Procedimento de montagem](../../../src/cavegen/tools/README.md#montagem-de-galerias)
- [x] Ampliar a busca de cortes de Archamps e aplicar as rotinas em
  outros levantamentos. Registrar os fechamentos, as intervenções por
  recorte e as falhas remanescentes. [Histórico](../../auditoria/gan/historico-voxelizacao.md)
- [x] Executar o preflight de `holdout_carste` e registrar os checkpoints
  das duas variantes, escolhidos em Markov Spodmol. [Auditoria da semente 17](../../auditoria/gan/holdout_carste/piloto-semente-17.json)
- [x] Repetir ocupação e SDF com sementes 29 e 43 e medir diversidade, cópias exatas e distância ao treino. [Resultados](benchmark-final.md)
- [ ] Avaliar a cobertura de formas e a generalização em novas cavernas.
- [ ] Definir estado, ações, transições, recompensa, término e orçamento do
  PCGRL; validar ambiente pequeno e política aleatória antes do treinamento.
- [x] Auditar os dados atuais de GAN e definir folds por caverna, registrando
  origem, hashes, resolução e limitações. Isso não aprovou os interiores.
- [x] Implementar o piloto com origem local, seleção em lotes, tampas e
  diagnóstico por janelas. Registrar reparos em máscara própria e distinguir
  um fechamento verificado de um recorte que continua vazando.
- [ ] Revisar a geometria das tampas auxiliares e medir a VRAM do
  primeiro passo completo no ambiente usado pelo piloto.
- [ ] Confirmar o significado de PCGARL e definir gerador, adversário, objetivo,
  avaliação de alcançabilidade e custo antes de implementá-lo.
- [x] Comparar os clássicos e as GANs sob o protocolo final, com registro das guias, sementes e plataformas. [Tabelas comparativas](benchmark-final-tabelas.md)
- [ ] Acordar com Felipe como registrar seeds de treino/geração, dataset,
  checkpoint, backend e métricas, sem preencher metadados desconhecidos com zero.

## Frentes auxiliares

- [ ] Inventariar novas point clouds e verificar existência, término de extração,
  formato, eixos e unidade antes do parsing incremental. Caminhos e estado dos
  dados externos são locais e precisam de confirmação; não presumir que `D:`
  esteja montado ou que as três extrações históricas tenham terminado.
- [ ] Validar guia procedural independente do scan antes de comparar CA guiado;
  o SDF da parede voxelizada não é SDF validado do ar real.
- [ ] Inspecionar os volumes gerados no Plotly. A avaliação de ROCm fica para depois do benchmark principal.
- [ ] Atualizar a escrita do TCC após análise, registrando protocolo e decisões
  durante o trabalho; não apresentar hipóteses como resultados confirmados.

## Após a conclusão do TCC

O porte da visualização para Unity fica como trabalho futuro. No TCC, a inspeção usa Plotly e a comparação dos algoritmos usa as métricas calculadas nos volumes em Python.
