"""SDF cru x log escala 1 x log escala 2 como peso do CA, no Elaphes (peso_001).

So em memoria.
"""
import numpy as np
from scipy import ndimage
from cavegen.generators.cellular_automata.generator import cellular_automata
from cavegen.generators.cellular_automata.pesos import load_peso_matrix
from cavegen.generators.cellular_automata.seeds import generate_seed_matrix
from cavegen.sdf.manipulacao import comprimir_log

cru = load_peso_matrix(1)
forma = cru >= 0
fora_dist = np.where(cru < 0, -cru, 0)
pesos = {"cru": cru, "log x1": comprimir_log(cru, 1), "log x2": comprimir_log(cru, 2)}
print("peso mais negativo:", {k: round(float(v.min()), 2) for k, v in pesos.items()})
for s in (11, 12, 13):
    for nome, w in pesos.items():
        L = []
        for seed in range(1, 11):
            f = cellular_automata(generate_seed_matrix(64, 0.5, seed), s, "zeros", 3, peso=w)[0].astype(bool)
            n = f.sum()
            rot, k = ndimage.label(f)
            L.append((n, k, (f & forma).sum() / forma.sum(), (f & forma).sum() / max((f | forma).sum(), 1),
                      fora_dist[f].max() if n else 0))
        a = np.mean(L, axis=0)
        print(f"s={s} {nome:7} vazios {a[0]:7.0f} | pedacos {a[1]:5.1f} | cobre {a[2]:.2f} | IoU {a[3]:.2f} | alcance {a[4]:.1f}")
