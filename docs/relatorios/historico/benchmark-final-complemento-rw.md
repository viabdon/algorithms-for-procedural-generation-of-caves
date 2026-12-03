# Complemento do protocolo para o CA guiado por um Random Walk

Registro de 30/11/2026, após a primeira coleta CPU e antes de gerar os quatro braços abaixo. Na revisão do diário localizamos uma combinação distinta dos geodos: Felipe usa o SDF de uma caminhada procedural para dar irregularidade aos túneis. Os parâmetros vêm do ensaio de 28/11, anterior à comparação final. Estes braços complementares serão identificados nas tabelas e na interpretação. O congelamento da série principal permanece identificável pelo hash em `ambiente.json`. [Ensaio de 28/11, seção 1](../experiments/duvidas-2026-11-28/README.md) · [Protocolo principal](benchmark-final-protocolo.md)

Usar as mesmas 64 sementes ordinais, as 52 referências e todas as regras de avaliação e limpeza da série principal. Para cada semente s, gerar a mesma rede de 24 pontos do braço RW de pontos. Nos braços que usam CA, inicializar sua matriz com s + 10.000, p=0,5, borda zeros, sensibilidade 13 contando o centro e quatro iterações. Esse deslocamento prefixado evita reutilizar diretamente o mesmo fluxo pseudoaleatório do traçado na matriz do CA. Nenhum volume ou parâmetro do recorte de teste entra na geração.

| Braço adicional | Comparação que permite |
| --- | --- |
| CA27 sem peso | Regra e matriz idênticas às dos híbridos. Isola o efeito do guia |
| RW de pontos com raio 3 | Controle da espessura. O braço principal já cobre o raio 1,5 |
| RW + SDF + CA, raio 1,5 | Campo de distância do volume escavado, comprimido por 2 × sinal(d) × ln(1 + abs(d)), e quatro iterações do CA |
| RW + SDF + CA, raio 3 | Mesma rede, ruído e regra. A única alteração frente ao híbrido anterior é o raio do túnel |

Medir a geração de ponta a ponta, os tempos das etapas RW, SDF e CA, RSS do processo ao retornar e duas repetições adicionais da semente 0. Cada saída artefatada recebe hash. A análise compara estrutura, custo, diversidade e rendimento por semente. A comparação com o tubo sintético mede o efeito de um guia em uma geração livre. A avaliação científica continua distribucional.
