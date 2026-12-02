# Revisão do experimento final do TC

## Frente científica de reconstrução cárstica

O benchmark avalia quatro métodos com papéis explícitos. CA e Random Walk produzem uma realização para um recorte cadastrado. As duas GANs aprendem com recortes reais e geram novos volumes livres no teste. Os quatro podem ser avaliados quanto à semelhança estrutural das suas saídas. A fidelidade ao recorte correspondente é medida nos dois métodos condicionados. [Protocolo](benchmark-reconstrucao-protocolo.md)

| Método | Pergunta respondida pelo experimento |
| --- | --- |
| **CA guiado por SDF + GA** | A evolução do CA com parâmetros ajustados em outras cavernas aproveita a parede de entrada para reproduzir o interior inferido do trecho de teste? |
| **Random Walk por linha central** | Até que ponto a escavação com o RW de Oliveira e Freitas (2024), guiado por pontos derivados automaticamente do eixo medido, recupera a forma de cada trecho? |
| **GAN de ocupação** | Quanto a distribuição estrutural de uma rede treinada para gerar máscaras de ar se aproxima dos recortes de cavernas reservadas? |
| **GAN SDF** | A representação por campo de distância assinado truncado altera essa aproximação, em comparação com a ocupação treinada nas mesmas referências? |

Foram conferidos os **52 recortes do manifesto anterior**, divididos em 29 de treino, oito de validação e 15 de teste. Na recoleta, cada método condicionado gerou 75 máscaras em CPU, com cinco sementes nos 15 recortes. Os seis checkpoints de GAN contribuíram com 384 saídas arquivadas. As grades têm 64³ voxels de 0,16 m. O novo conjunto científico reúne **150 gerações em CPU e 384 registros reutilizados da T4**, além de quatro repetições de CPU registradas à parte. [Dados por saída](../auditoria/benchmark-reconstrucao/saidas.csv)

### Reconstrução por recorte

| Método | IoU do ar ↑ | Superfície gerada → parede ↓ | Parede → superfície gerada ↓ | Ar gerado / ar candidato | Superfície lateral gerada / candidata | Parede medida como ar ↓ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| CA guiado por SDF + GA | 0,560 | 0,150 m | 0,218 m | 1,845 | 0,915 | 97,77% |
| RW por linha central | 0,084 | 0,904 m | 1,916 m | 0,121 | 0,176 | 0,48% |

Os valores são médias das medianas por caverna. Cada caverna resume as medianas de seus recortes, calculadas entre as cinco sementes. A IoU compara ar com ar na mesma grade. As distâncias comparam a fronteira gerada com a parede observada nas duas direções, excluindo a faixa junto às tampas. A razão de superfície compara a fronteira lateral gerada à fronteira lateral do **ar candidato**, extraída pela mesma regra. A parede observada e o ar candidato têm papéis distintos. [Dados por caverna](../auditoria/benchmark-reconstrucao/por-caverna.csv) · [Dados por recorte](../auditoria/benchmark-reconstrucao/por-recorte.csv)

O CA teve **58/75** volumes com todo o ar em um componente por faces. O RW teve **75/75**. A parcela da superfície lateral no maior componente por faces, arestas e cantos foi de 99,87% no CA e 100% no RW, na agregação da tabela. Uma fronteira conectada pode cobrir apenas uma pequena parte da parede, como ocorreu no RW. [Razões por saída](../auditoria/benchmark-reconstrucao/saidas.csv)

- **CA guiado.** O campeão voltou a ser probabilidade inicial 0,30, sensibilidade 9 e seis iterações. As 75 máscaras coincidiram com as da coleta anterior. A fronteira gerada ficou próxima da parede medida e a IoU sugere sobreposição com parte do interior candidato. Ao mesmo tempo, o volume de ar foi cerca de 1,84 vez o candidato, e 97,77% da parede foi classificada como ar segundo a agregação por caverna. A proximidade da fronteira pode coexistir com a ocupação indevida da parede. As medidas descrevem aderência a evidências compartilhadas com a entrada. O significado de interior no SDF e o acréscimo de 1,5 no alvo de aptidão são escolhas relevantes para investigar o excesso de ar. [Ajuste e finalistas](../auditoria/benchmark-reconstrucao/ajuste.json)
- **RW por linha central.** Os 15 recortes obtiveram waypoints. Em dois, o caminhante completou a rota na tentativa em sentido inverso. As 75 saídas tiveram um componente de ar por faces. O tubo de raio constante cobriu pouco volume nas galerias largas. O ar gerado equivaleu a cerca de 24,5% do ar candidato em Madeleine, 7,1% em Rupt du Puits e 4,8% em Vallorbe, usando a mediana de cada caverna. A distância de parede para superfície gerada expõe essa baixa cobertura, mesmo quando o gerador preserva a continuidade. A posição segue o eixo, e o raio de 0,56 m fixa a seção transversal. [Waypoints e estados do caminhante](../auditoria/benchmark-reconstrucao/guias.json)

### Estrutura das saídas e custo computacional

| Método | Saídas | Escore distribucional ↓ | Tempo mediano da geração ou inferência | Preparação por recorte | Linhas e dependências diretas |
| --- | ---: | ---: | --- | ---: | --- |
| CA guiado por SDF + GA | 75 | 1,408 | 71,3 ms até a máscara, CPU | 47,5 ms | 98 · NumPy e SciPy |
| RW por linha central | 75 | 1,971 | 5,8 ms até a máscara, CPU | 49,4 ms | 388 · NumPy e SciPy |
| GAN de ocupação | 192 | 1,712 [1,487–1,788] | 11,4 ms até o campo no host, T4 histórica | — | 76 · NumPy e PyTorch |
| GAN SDF | 192 | 1,865 [1,610–2,010] | 11,7 ms até o campo no host, T4 histórica | — | 76 · NumPy e PyTorch |

O escore combina descritores de ar, conectividade, espessura local e padrões de vizinhança. Nas GANs, o valor central é a mediana entre três checkpoints e os colchetes mostram mínimo e máximo. A ocupação teve mediana menor, com faixas sobrepostas e inversão de ordem no treino de semente 29. As redes recebem informação real no treino e ruído no teste. Uma comparação espacial de seu resultado com um recorte exigiria uma condição de entrada que estabelecesse esse pareamento. [Resumo por método](../auditoria/benchmark-reconstrucao/metodos.csv)

As duas recoletas ocorreram no mesmo Intel Core i5-10210U. A mediana da latência de preparação + geração foi 119,2 ms para o CA e 55,8 ms para o RW, calculada por saída. O ajuste genético teve seu tempo registrado à parte. A amostragem de CPU e RAM foi feita durante a geração, a cada 10 ms. As gerações curtas do RW tiveram uma leitura cada. Os registros históricos das GANs medem outra plataforma e terminam antes da decodificação da máscara. O pico de 231,4 MiB da T4 é de tensores alocados durante o treino. O inventário de linhas cobre a preparação geométrica e a geração a parâmetros fixos. O custo de treino ou ajuste pertence à sua própria etapa. [Ambiente](../auditoria/benchmark-reconstrucao/ambiente.json) · [Complexidade](../auditoria/benchmark-reconstrucao/complexidade.csv) · [Treinos T4](../auditoria/benchmark-final/treinos-t4.csv)

Os **278 PNGs** da frente científica estão indexados em `results/figures/reconstrucao/indice.csv`. São 150 saídas da CPU e 128 saídas das GANs com treino 17. Cada imagem mostra uma vista 3D e três cortes, com o ar candidato nos cortes das saídas pareadas. Para renderizar as 256 máscaras restantes, o exportador precisa dos quatro ZIPs T4 das sementes de treino 29 e 43. Seus registros numéricos estão no Git. [Exportação e cobertura](benchmark-reconstrucao-protocolo.md#reprodução-e-imagens)

## Frente de jogos e modelagem de ambientes virtuais

O catálogo apresenta o CA sem guia para experimentar cavidades e espaços abertos, o Random Walk de pontos sorteados para construir redes de túneis, o híbrido RW → SDF → CA para texturizar essas redes e o fluxo de geodos para compor câmaras e suas ligações. O resultado é uma coleção de bases voxelizadas para blocagem, edição e exportação de malhas. Cada experimento tem um objetivo visual próprio e pode ser mostrado por semente. A utilidade para desenvolvedores é discutida a partir dos tipos de forma e das possibilidades de edição. A exportação criou 32 imagens, oito configurações nas sementes 0 a 3, em `results/figures/catalogo-procedural/`. [Catálogo, objetivos de cada variante e comandos](../experiments/catalogo-procedural-jogos.md)

## Alterações no artigo

### O que mudou e por quê

| Ponto no artigo atual | Alteração e motivo |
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
- docs/relatorios/revisao-experimento-final.md
- docs/relatorios/benchmark-reconstrucao-protocolo.md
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
