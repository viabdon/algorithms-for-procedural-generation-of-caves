"""GA x aleatoria contando só as avaliacoes unicas (as que rodam o CA), e o otimo da grade."""
import json
from itertools import combinations
from pathlib import Path

import numpy as np
from scipy import ndimage

from cavegen.generators.cellular_automata.generator import iterate
from cavegen.generators.cellular_automata.genetico.algoritmo import (
    ConfiguracaoGA,
    busca_aleatoria,
    evoluir,
)
from cavegen.generators.cellular_automata.genetico.busca import (
    SEMENTES_RESERVADAS,
    carregar_caverna,
    resolver_cavernas,
)
from cavegen.generators.cellular_automata.genetico.ca import BORDA, CORTES_PADRAO, GENES_CA
from cavegen.generators.cellular_automata.genetico.aptidao import nota_do_passo
from cavegen.generators.cellular_automata.seeds import generate_seed_matrix

tabela = json.loads(Path(__file__).with_name("grade_ga.json").read_text())["tabela"]
notas = {(round(c, 2), s): n for c, s, n, _, _ in tabela}
ordem = sorted(notas.values(), reverse=True)


def consulta(g):
    return notas[(round(float(g["chance_inicial"]), 2), int(g["sensibilidade"]))], {}


for orc in (40, 100, 200, 400, 800):
    for nome in ("GA", "aleatoria"):
        unicas, melhores = [], []
        for seed in range(500):
            if nome == "GA":
                r = evoluir(GENES_CA, consulta, ConfiguracaoGA(orcamento=orc), seed=seed)
            else:
                r = busca_aleatoria(GENES_CA, consulta, orc, seed=seed)
            unicas.append(len({(round(float(a.genes["chance_inicial"]), 2), a.genes["sensibilidade"]) for a in r.avaliacoes}))
            melhores.append(r.melhores(1)[0].nota)
        m = np.array(melhores)
        print(f"orc {orc:>3} {nome:<9} unicas {np.mean(unicas):6.1f} | media {m.mean():.4f} | p10 {np.percentile(m, 10):.4f}"
              f" | otimo {100 * np.mean(m >= ordem[0] - 1e-12):.0f}% | top10 {100 * np.mean(m >= ordem[9] - 1e-12):.0f}%")

print("\notimo da grade nas seeds reservadas")
cavernas = [carregar_caverna(c)[0] for c in resolver_cavernas(None)]
for p, s, it in ((0.46, 11, 26), (0.6, 13, 12)):
    todas = []
    for cav in cavernas:
        forma = cav.peso >= 0
        for n in (it, 40):
            vols, ns, comps, maior = [], [], [], []
            for seed in SEMENTES_RESERVADAS:
                m = generate_seed_matrix(cav.lado, p, seed)
                for _ in range(n):
                    m = iterate(m, s, BORDA, cav.peso)
                v = m.astype(bool)
                vols.append(v)
                nota = nota_do_passo(m, cav.alvo, CORTES_PADRAO)
                ns.append(nota)
                rot, k = ndimage.label(v)
                tam = np.bincount(rot.ravel())[1:]
                comps.append(k)
                maior.append(tam.max() / v.sum() if v.any() else 0)
            iou = np.mean([(x & y).sum() / max((x | y).sum(), 1) for x, y in combinations(vols, 2)])
            cob = np.mean([(v & forma).sum() / forma.sum() for v in vols])
            print(f"({p}, {s}) {cav.nome} iter {n}: nota {np.mean(ns):.3f} (pior {np.min(ns):.3f}) vazios "
                  f"{np.mean([v.sum() for v in vols]):.0f} comp {np.mean(comps):.1f} maior {np.mean(maior):.2f} "
                  f"cobre {cob:.2f} IoU {iou:.2f}")
