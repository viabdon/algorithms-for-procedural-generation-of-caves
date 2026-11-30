"""Dia 5 / Dia 2: o comportamento das celulas vivas depende de quais parametros?

CA basico (sem peso), só em memoria.
"""
from collections import Counter

import numpy as np

from cavegen.generators.cellular_automata.generator import cellular_automata
from cavegen.generators.cellular_automata.seeds import generate_seed_matrix

SENS = range(0, 28)
CHANCES = (0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8)
BORDAS = ("zeros", "ones", "nearest")
SEEDS = (1, 2, 3)
ITER = 20
N = 64 ** 3


def classe(h):
    """Rotulo da trajetoria h (vivas do passo 0 ao 20), com limiares de 1% da grade."""
    h = np.asarray(h, dtype=float) / N
    tol = 0.01
    ini, fim, mn, mx = h[0], h[-1], h.min(), h.max()
    if fim == 0:
        return "morre"
    if fim == 1 or fim > 0.999:
        return "enche"
    caiu = ini - mn > tol
    subiu = mx - ini > tol
    if caiu and fim - mn > tol:
        return "cai_e_sobe"
    if subiu and mx - fim > tol:
        return "sobe_e_cai"
    if fim - ini > tol:
        return "cresce"
    if ini - fim > tol:
        return "decai_forte" if ini - fim > 0.5 * ini else "decai_suave"
    return "estavel"


mapa = {}
for b in BORDAS:
    for p in CHANCES:
        sementes = {s: generate_seed_matrix(64, p, s) for s in SEEDS}
        for sens in SENS:
            cls = [classe(cellular_automata(sementes[s], sens, b, ITER)[1]) for s in SEEDS]
            mapa[(b, p, sens)] = cls

total = len(mapa)
iguais_seed = sum(len(set(v)) == 1 for v in mapa.values())
print("combinacoes:", total, "| mesma classe nas 3 seeds:", iguais_seed)
print("divergentes:", [(k, v) for k, v in mapa.items() if len(set(v)) > 1])
iguais_borda = sum(len({mapa[(b, p, s)][0] for b in BORDAS}) == 1 for p in CHANCES for s in SENS)
print("pares (chance, sens) com a mesma classe nas 3 bordas:", iguais_borda, "de", len(CHANCES) * len(SENS))
print("contagem:", Counter(v[0] for v in mapa.values()))
for b in BORDAS:
    print(f"\n== borda {b} (seed 1): linha = chance, coluna = sensibilidade 0..27")
    letras = {"morre": "M", "enche": "E", "cai_e_sobe": "U", "sobe_e_cai": "N", "cresce": "C",
              "decai_forte": "D", "decai_suave": "d", "estavel": "="}
    print("     " + " ".join(f"{s:>2}" for s in SENS))
    for p in CHANCES:
        print(f"{p:>4} " + " ".join(f"{letras[mapa[(b, p, s)][0]]:>2}" for s in SENS))

# limiar de transicao: maior s que ainda enche / menor s que morre
print("\n(zeros) por chance: s das classes nao triviais (nem enche nem morre)")
for p in CHANCES:
    print(p, [(s, mapa[("zeros", p, s)][0]) for s in SENS if mapa[("zeros", p, s)][0] not in ("enche", "morre")])
