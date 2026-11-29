# Notebooks Colab

O [fold ativo de galerias](../../docs/relatorios/inventario-gan-holdout-carste.md)
é `holdout_carste`, com 29 recortes de treino, oito de validação e 15 de
teste. O [template](template_01_gan_reference_volumes.ipynb) lê o fold e a
raiz de dados do pacote e concentra as opções na célula **Parâmetros do
experimento**. A rodada 17 foi executada em Colab com os
notebooks de [ocupação](gan-piloto-holdout-carste/gan-occupancy64.ipynb)
e [SDF](gan-piloto-holdout-carste/gan-sdf64.ipynb), arquivados com as
saídas da execução. Os NPZ precisam estar
disponíveis nos caminhos registrados no manifesto de galerias.
[Relatório do piloto](../../docs/relatorios/gan-piloto-holdout-carste.md)

## Preparar e abrir

Na raiz do projeto, empacote os 52 recortes auditados:

```bash
PYTHONPATH=src python -m cavegen.training.prepare_colab \
  --reference-root data/processed \
  --splits docs/auditoria/gan/holdout_carste/splits.json \
  --fold holdout_carste --output data/processed/gan_colab_holdout_carste.zip
```

O empacotador confere os hashes e reúne código, configurações, inventários,
os NPZ do fold e as máscaras necessárias para verificar as referências.
Se o destino já existir, use um nome novo. Os argumentos sem seleção explícita
ainda servem ao pacote histórico de grades globais.

1. Para um novo experimento, faça uma cópia do template e abra em uma VM
   Colab. Use GPU quando a configuração exigir CUDA. Envie o ZIP quando
   solicitado. O notebook confere o SHA-256 de cada arquivo.
2. Ative `USE_DRIVE=True` para persistir checkpoints entre sessões, se desejar.
3. Confira partições, escala e tamanho da grade no preflight. Para
   `holdout_carste`, são 29/8/15 recortes em 64³ a 0,16 m. As
   referências de ar continuam candidatas a revisão.

O template mantém `RUN_TRAINING=False` e `RUN_EVALUATION=False`. Selecione
o JSON de configuração em `configs/gan` e confirme a semente de treino,
as sementes de inferência e o orçamento antes de habilitar as etapas.
`RESUME=True`
usa o último passo completo de `latest.pt`, preservando Adam e RNG.
`best.pt` registra a escolha em validação. Use o checkpoint e o limiar
congelados no teste. A rodada documentada usou uma Tesla T4.

## Avaliar e exportar

A célula de avaliação compara as saídas de um checkpoint congelado aos
recortes das cavernas de teste, com controles de cópia e todo-sólido. O
piloto registrou 259 sementes de inferência por variante. Os inteiros da
lista pertencem a `[0,2**63)`. O guia registra um par repetido e o
diagnóstico previsto para os latentes. [Guia de avaliação](../../docs/relatorios/guia-intuitivo-gan-piloto.md#o-que-sabemos-sobre-novidade)

Para abrir resultados exportados no template, indique a pasta do treino
em `RUN_DIR_OVERRIDE` e configure a mesma lista de sementes de inferência
da execução. As células de inspeção leem o relatório e a máscara
exportada com treino e avaliação desativados.

Para uso fora do notebook com um checkpoint disponível:

```bash
python -m cavegen.training.evaluate_gan \
  --root data/processed --splits docs/auditoria/gan/holdout_carste/splits.json \
  --checkpoint CAMINHO/best.pt --output results/gans/gan_test \
  --seed-start 0 --count 256 --device cuda
# Ou uma lista explícita:
python -m cavegen.training.evaluate_gan \
  --root data/processed --splits docs/auditoria/gan/holdout_carste/splits.json \
  --checkpoint CAMINHO/best.pt --output results/gans/gan_extremos \
  --seeds 0 42 4294967295 9223372036854775807
```

Guardar `evaluation.json`, campos `*.field.npz`, volumes `seed_N.npz`,
logs e checkpoints em `results/gans/`, ignorado pelo Git. Versionar a
configuração, o manifesto e a auditoria compacta com os hashes das
execuções. Identificar hardware e versões ao relatar tempos de Colab e
de execução local. PCGRL, PCGARL e a integração com o benchmark dos
clássicos têm etapas próprias no [plano neural](../../docs/plano-redes-neurais.md).

Cada seed produz um trecho gerado. Para montar vários trechos num volume
maior, use um plano com posições ZYX e verifique a continuidade do ar.
[Montagem de galerias](../../src/cavegen/tools/README.md#montagem-de-galerias)
