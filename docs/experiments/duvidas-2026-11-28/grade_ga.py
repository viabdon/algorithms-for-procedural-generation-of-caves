"""Busca exaustiva do espaco do GA do CA (31 chances x 20 sensibilidades = 620 pontos).

Com a tabela completa, repete o GA e a busca aleatoria com muitas seeds de busca
sem rodar o CA de novo (a nota e deterministica). Grava só na pasta deste script.
"""
import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from cavegen.generators.cellular_automata.genetico.algoritmo import (
    ConfiguracaoGA,
    busca_aleatoria,
    evoluir,
)
from cavegen.generators.cellular_automata.genetico.busca import (
    SEMENTES_AJUSTE,
    carregar_caverna,
    resolver_cavernas,
)
from cavegen.generators.cellular_automata.genetico.ca import ACRESCIMO_ALVO, GENES_CA, AvaliadorCA

SAIDA = Path(__file__).with_name("grade_ga.json")
_avaliador = None


def novo_avaliador():
    cavernas = [carregar_caverna(c)[0] for c in resolver_cavernas(None)]
    return AvaliadorCA(cavernas, SEMENTES_AJUSTE)


def iniciar():
    global _avaliador
    _avaliador = novo_avaliador()


def avaliar(par):
    chance, sens = par
    nota, det = _avaliador({"chance_inicial": chance, "sensibilidade": sens})
    ec = det["entre_cavernas"]
    return [chance, sens, float(nota), int(det["iteracoes"]), ec["por_caverna"]]


def main():
    if not SAIDA.exists():
        chances = [round(0.2 + 0.02 * i, 2) for i in range(31)]
        pares = [(c, s) for c in chances for s in range(1, 21)]
        with Pool(int(sys.argv[1]), initializer=iniciar) as pool:
            tabela = []
            for i, linha in enumerate(pool.imap(avaliar, pares), 1):
                tabela.append(linha)
                if i % 62 == 0:
                    print(f"{i}/620", flush=True)
        SAIDA.write_text(json.dumps({"acrescimo_alvo": ACRESCIMO_ALVO, "tabela": tabela}))
    tabela = json.loads(SAIDA.read_text())["tabela"]
    notas = {(round(c, 2), s): (n, it) for c, s, n, it, _ in tabela}
    ordem = sorted(tabela, key=lambda l: -l[2])
    print("acrescimo", ACRESCIMO_ALVO, "| com nota:", sum(np.isfinite(l[2]) for l in tabela),
          "| positivas:", sum(l[2] > 0 for l in tabela))
    print("top 10:")
    for l in ordem[:10]:
        print(" ", l[:4], l[4])

    def consulta(genes):
        n, it = notas[(round(float(genes["chance_inicial"]), 2), int(genes["sensibilidade"]))]
        return n, {"iteracoes": it}

    otimo = ordem[0][2]
    top10 = ordem[9][2]
    for orc in (40, 100, 200, 400):
        for nome, f in (("GA", lambda s: evoluir(GENES_CA, consulta, ConfiguracaoGA(orcamento=orc), seed=s)),
                        ("aleatoria", lambda s: busca_aleatoria(GENES_CA, consulta, orc, seed=s))):
            melhores = np.array([f(s).melhores(1)[0].nota for s in range(200)])
            print(f"orc {orc:>3} {nome:<9} | mediana {np.median(melhores):.4f} | p10 {np.percentile(melhores,10):.4f}"
                  f" | achou o otimo {100*np.mean(melhores >= otimo-1e-12):.0f}% | chegou ao top10 "
                  f"{100*np.mean(melhores >= top10-1e-12):.0f}%")


if __name__ == "__main__":
    main()
