# Roteiro de revisão do artigo em 02/12/2026

> **Registro editorial.** Este roteiro descreve a transição da versão anterior do artigo para a recoleta. Para consultar o experimento, use a [síntese de resultados](../escrita/revisao-experimento-final.md) e o [índice de fontes](../README.md).

### O que mudou e por quê

| Ponto na versão anterior do artigo | Alteração e motivo |
| --- | --- |
| O **Protocolo do experimento final** lista 22 condições. O bloco de **Rendimento estrutural e custo computacional** abre com as 1.283 saídas de 30/11. | A coleta antiga continua como registro histórico e fonte das 384 inferências neurais. O novo experimento científico tem quatro métodos, com 150 gerações pareadas reexecutadas e os lotes neurais reaproveitados. Os resultados dos procedimentos livres passam ao catálogo visual. Cada frente responde a uma pergunta própria e tem um conjunto de evidências proporcional a essa pergunta. |
| **Geradores clássicos e variantes guiadas** descreve o RW de cena de Knotlow como a versão medida. A **Discussão** dá destaque ao escore 1,637 do RW de pontos com raio 3. | O RW científico agora gera no sistema de coordenadas de cada recorte de Madeleine, Rupt du Puits e Vallorbe. O algoritmo de caminhada e o raio relativo ao passo vêm do porte de Oliveira e Freitas. A automação troca a fonte dos pontos de passagem e preserva escala e posição na rasterização. A cena de Knotlow pode ilustrar a origem do porte. O resultado `1,637` descrevia um gerador livre que sorteava o próprio guia e, por isso, fica fora da comparação atual com as GANs e o CA. |
| A **Proximidade com as galerias, consistência e diversidade** usa o escore distribucional como régua central e compara controles e geradores com entradas diferentes. | O escore permanece para a pergunta de semelhança estrutural. Para o CA e o RW por recorte, acrescentar IoU do ar, as duas distâncias de superfície, a ocupação da parede e as proporções volumétricas e de superfície. A mudança de 97,96% para 97,77% no CA vem da agregação por recorte e caverna. As 75 máscaras do CA são idênticas às de 30/11. Apresentar as GANs como geradores aprendidos sem um alvo espacial atribuído a cada semente. Os flood fills e o sinal do SDF explicam a preparação ou os controles históricos, e a busca aleatória documenta o ajuste do CA. |
| A métrica de distância descrita no artigo é a EDT do ar ao sólido. A discussão cita a IoU 0,49 de Elaphes e valores entre resoluções como diagnósticos. | Manter a EDT como descritor de espessura. A nova média de superfície procura a parede observada mais próxima na mesma janela registrada, em metros. A IoU do ar candidato mede sobreposição volumétrica. Os números de Elaphes e Indian Tunnel continuam pertencendo aos ensaios específicos de onde vieram. |
| As figuras de custo, rendimento e escores reúnem plataforma, fase de medição e finalidade diferentes. O apêndice também lista linhas por escopos antigos. | Identificar CPU e T4 e explicitar até onde o cronômetro vai em cada plataforma. Distinguir preparação, geração e ajuste. Substituir as contagens da geração pelo inventário com o escopo novo, descrito em `complexidade.csv`. Uma análise teórica de tempo ou contagem de código de treino pode ser preservada como resultado próprio se sua delimitação continuar correta. |
| O **Resumo**, a **Discussão** e as **Considerações finais** centralizam o rendimento do RW procedural e a limpeza das GANs. | Dar destaque científico à diferença entre continuidade, aderência à parede e cobertura do volume. A evidência do CA e do RW mostra modos distintos de erro: sobrepreenchimento no primeiro e pouca cobertura lateral no segundo. Separar a contribuição criativa do catálogo em uma frase própria. O resumo e o abstract devem refletir as mesmas unidades, resultados e ressalvas. |

### Ordem sugerida para a seção de resultados

1. **Das paredes medidas às referências de teste.** Conservar a trilha de preparação que sustenta o experimento. Identificar os interiores candidatos e resumir partições, escala e fechamento. Manter o ensaio de linha central de 207 propostas como evidência de preparação dos recortes, com seus próprios denominadores.
2. **Reconstrução condicionada por recorte.** Abrir a avaliação com uma tabela de IoU, distância em ambas as direções, razão de ar e parede classificada como ar para CA e RW. Mostrar o mesmo recorte nas figuras dos dois métodos, de preferência um trecho em que a diferença de cobertura aparece claramente. O recorte 004–003 de Vallorbe, já ilustrado na versão anterior, permite atualizar o painel com o novo RW.
3. **Semelhança estrutural e desempenho da frente científica.** Apresentar o escore dos quatro métodos com a informação que cada um recebe. Expor os três treinos de cada GAN e a variação entre eles. Reportar em um quadro separado o tempo até a máscara dos dois clássicos, a preparação, os registros históricos de treino e inferência das GANs e o escopo da contagem de código. A figura da distribuição de fração de ar das GANs pode permanecer com a procedência da T4 explícita.
4. **Catálogo procedural para jogos.** Apresentar imagens de CA sem guia, túneis por pontos sorteados, híbrido guiado pelo SDF sintético e geodos. Cada legenda deve dizer o que a combinação oferece ao modelador e qual escolha de parâmetro aparece. Figuras históricas como `fig:ca-extremos`, `fig:hibridos-rw-sdf-ca` e `fig:geodos` podem servir a esta subseção quando a legenda identifica a origem sintética do resultado.

Em `capitulos/cap2/metodologia.tex`, revisar o diagrama `fig:fluxo`, **Geradores clássicos e variantes guiadas**, **Protocolo do experimento final** e **Métricas e critérios de análise**. Em `capitulos/cap2/resultados.tex`, substituir os trechos que usam as 22 condições e os rankings mistos. Em `postextuais/apendice-a-tabelas.tex`, atualizar `qua:bracos`, `tab:escore`, `tab:custo`, `tab:consistencia` e `tab:complexidade` a partir da nova auditoria. `fig:custo-escore`, `fig:parede-escore` e `fig:condicionados-vallorbe` precisam ser revistas com os dados atuais. Conferir também `capitulos/cap2/discussao.tex`, `consideracoes.tex`, `introducao.tex` e os pretextuais. A discussão deve conservar os limites da seleção de galerias fecháveis, da sobreposição de recortes e das apenas três cavernas reservadas.

### Prompt para atualizar o artigo

```text
Atualize o manuscrito LaTeX do meu TCC no repositório tcc-escrita-artigo.
Leia as instruções em docs/artigo/tcc-latex/AGENTS.md antes de editar.

Use como fontes principais estes arquivos do repositório CaveGen:
- docs/relatorios/escrita/revisao-experimento-final.md
- docs/relatorios/escrita/benchmark-reconstrucao-protocolo.md
- docs/auditoria/benchmark-reconstrucao/ (especialmente metodos.csv,
  por-recorte.csv, por-caverna.csv, complexidade.csv e ambiente.json)
- docs/experiments/catalogo-procedural-jogos.md
Use o benchmark de 30/11 apenas como registro histórico e fonte dos treinos da T4.

Reestruture os resultados em duas frentes independentes. Na frente científica,
apresente os quatro métodos e identifique a entrada de cada um. Mostre primeiro
IoU, distância média bidirecional entre as superfícies, parede como ar e razões
de tamanho no CA guiado por SDF com GA e no Random Walk por linha central.
No RW, descreva os waypoints automáticos por recorte e a reutilização da caminhada
ponderada de Oliveira e Freitas na grade registrada. Explique por que a baixa
IoU e a continuidade coexistem em um tubo de raio constante.

Depois apresente a semelhança estrutural dos quatro métodos. As GANs são livres
na inferência e vêm dos três checkpoints históricos de cada representação.
Mostre a variação dos escores entre treinos e deixe as medidas pareadas das GANs
como inaplicáveis. Identifique a referência de ar como candidata. Distinga a
distância à parede observada, a EDT interna e a IoU volumétrica. Discuta a
parede absorvida pelo CA mesmo com distância de superfície baixa. Em custo,
discrimine preparação, geração até a máscara na CPU, inferência até o campo
no host na T4 e treino. Use o escopo de complexidade declarado no inventário.

Para jogos, monte um catálogo qualitativo dos experimentos livres, com imagens
e legendas que descrevam para que serve cada variação. Preserve exemplos visuais
de CA, RW de pontos, híbridos RW + SDF + CA e geodos. Mantenha os experimentos
procedurais livres fora das tabelas da frente científica.

Atualize o diagrama da metodologia, as tabelas e figuras do apêndice, resultados,
discussão e considerações. Revise introdução, resumo e abstract para que os dois
objetivos, os números e as conclusões se correspondam. Preserve as citações e
o template do CESUPA. Confira os dados nas fontes, os denominadores, as unidades
e as referências cruzadas. Compile o LaTeX, inspecione a paginação e resuma as
alterações e eventuais figuras que dependam de máscaras locais indisponíveis.
```
