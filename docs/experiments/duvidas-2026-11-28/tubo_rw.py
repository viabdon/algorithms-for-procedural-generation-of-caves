"""Dia 9: um tunel mais grosso no RW procedural deixa o CA guiado conectado?

Só le o pacote e imprime tabelas; não grava nada no repositorio.
"""
import numpy as np
from scipy import ndimage

from cavegen.generators.cellular_automata.generator import cellular_automata
from cavegen.generators.cellular_automata.pesos import load_peso_matrix
from cavegen.generators.cellular_automata.seeds import generate_seed_matrix
from cavegen.sdf.manipulacao import comprimir_log
from cavegen.tools.random_walk_points.generator import escavar_rede, gerar_rede
from cavegen.tools.sdf.sdf import sdf_da_classificacao
from cavegen.generators.random_walk.voxelizacao import classificar

RAIOS = (1.5, 2.0, 2.5, 3.0)
REDES = range(1, 11)      # seeds do random walk procedural
SEEDS_CA = range(1, 11)   # seeds da matriz inicial do CA
SENS = (11, 12, 13)


def medir(vazio, guia):
    n = int(vazio.sum())
    if n == 0:
        return (0, 0, 0.0, 0.0, 0.0, 0)
    out = []
    for conn in (1, 3):
        rot, k = ndimage.label(vazio, structure=ndimage.generate_binary_structure(3, conn))
        tam = np.bincount(rot.ravel())[1:]
        out.append((k, tam.max() / n, int((tam >= 10).sum())))
    inter = int((vazio & guia).sum())
    return (n, out[0][0], out[0][1], inter / guia.sum(), inter / (vazio | guia).sum(),
            out[1][0], out[0][2])


res = {(r, s): [] for r in RAIOS for s in SENS}
info = {r: [] for r in RAIOS}
for rede_seed in REDES:
    rede = gerar_rede(rede_seed)  # parametros padrao (24 pontos, p = 0,5)
    for raio in RAIOS:
        vazio_guia, _ = escavar_rede(rede, 64, raio)
        guia = np.asarray(vazio_guia, dtype=bool)
        # Era calcular_sdf, do peso.py da random_walk_points, que saiu em 28/11/2026.
        sdf, _, _ = sdf_da_classificacao(classificar(guia))
        peso = comprimir_log(sdf.astype(np.float32), 2.0)
        _, k_guia = ndimage.label(guia)
        info[raio].append((int(guia.sum()), k_guia, float(peso.max())))
        for seed in SEEDS_CA:
            m0 = generate_seed_matrix(64, 0.5, seed)
            for s in SENS:
                final = cellular_automata(m0, s, "zeros", 4, peso=peso)[0].astype(bool)
                res[(raio, s)].append(medir(final, guia))

print("guia: raio | vazios | componentes(6) | peso max")
for r in RAIOS:
    a = np.array(info[r])
    print(r, a[:, 0].mean().round(), a[:, 1].mean().round(2), a[:, 2].mean().round(2))
print("\nraio s | vazios | comp6 media (min-max) | comp>=10vox | maior comp | cobre guia | IoU guia | comp26 | % execucoes 1 pedaco")
for (r, s), linhas in sorted(res.items()):
    a = np.array(linhas, dtype=float)
    print(f"{r} {s} | {a[:,0].mean():.0f} | {a[:,1].mean():.1f} ({a[:,1].min():.0f}-{a[:,1].max():.0f}) | "
          f"{a[:,6].mean():.1f} | {a[:,2].mean():.3f} | {a[:,3].mean():.2f} | {a[:,4].mean():.2f} | "
          f"{a[:,5].mean():.1f} | {100*(a[:,1]==1).mean():.0f}")

print("\nElaphes peso_004 (log x2), mesmas seeds do CA: s | vazios | comp6 | maior comp")
peso = load_peso_matrix(4)
for s in SENS:
    L = []
    for seed in SEEDS_CA:
        f = cellular_automata(generate_seed_matrix(64, 0.5, seed), s, "zeros", 4, peso=peso)[0].astype(bool)
        rot, k = ndimage.label(f)
        tam = np.bincount(rot.ravel())[1:]
        L.append((f.sum(), k, tam.max() / f.sum()))
    a = np.array(L, dtype=float)
    print(s, a.mean(axis=0).round(3))
