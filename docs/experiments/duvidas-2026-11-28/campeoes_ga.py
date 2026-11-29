"""Pendencias do GA: IoU entre seeds (decalque?) e forma da caverna dos campeoes.

Roda nas 10 seeds reservadas, so em memoria.
"""
from itertools import combinations

import numpy as np
from scipy import ndimage

from cavegen.generators.cellular_automata.generator import iterate
from cavegen.generators.cellular_automata.genetico.busca import (
    SEMENTES_RESERVADAS,
    carregar_caverna,
    resolver_cavernas,
)
from cavegen.generators.cellular_automata.genetico.ca import BORDA
from cavegen.generators.cellular_automata.seeds import generate_seed_matrix

cavernas = [carregar_caverna(c)[0] for c in resolver_cavernas(None)]
CONFIGS = [("ga_016 campeao", 0.6, 13, (12, 40)), ("ga_016 9o", 0.56, 12, (22, 40))]

print("config | caverna | iter | vazios | comp6 | maior comp | comp26 | maior26 | cobre forma | IoU entre seeds")
for nome, p, s, iters in CONFIGS:
    for cav in cavernas:
        forma = cav.peso >= 0  # borda + interno
        passos = {n: [] for n in iters}
        for seed in SEMENTES_RESERVADAS:
            m = generate_seed_matrix(cav.lado, p, seed)
            for i in range(1, max(iters) + 1):
                m = iterate(m, s, BORDA, cav.peso)
                if i in passos:
                    passos[i].append(m.astype(bool))
        for n, vols in passos.items():
            linhas = []
            for v in vols:
                q = int(v.sum())
                out = [q]
                for c in (1, 3):
                    rot, k = ndimage.label(v, structure=ndimage.generate_binary_structure(3, c))
                    tam = np.bincount(rot.ravel())[1:]
                    out += [k, tam.max() / q if q else 0]
                out.append((v & forma).sum() / forma.sum())
                linhas.append(out)
            a = np.mean(linhas, axis=0)
            iou = np.mean([(x & y).sum() / max((x | y).sum(), 1) for x, y in combinations(vols, 2)])
            print(f"{nome} | {cav.nome} | {n} | {a[0]:.0f} | {a[1]:.1f} | {a[2]:.2f} | {a[3]:.1f} | {a[4]:.2f} | {a[5]:.2f} | {iou:.2f}")
