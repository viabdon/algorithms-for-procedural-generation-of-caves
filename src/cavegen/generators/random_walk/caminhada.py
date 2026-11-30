"""Implementa a caminhada ponderada do projeto base entre dois pontos de referência.

O viés aproxima o caminhante do alvo. Veja docs/random-walk.md para a regra e os testes de
fidelidade.
"""
import sys
from itertools import product
from pathlib import Path

import numpy as np

from cavegen.core.seed import numpy_rng
from cavegen.generators.random_walk.cena import (
    Grafo,
    apelido,
    carregar_caverna,
    cavernas_disponiveis,
)

# Saídas da linha de comando, ao lado deste arquivo.
PASTA = Path(__file__).resolve().parent
PASTA_NPZ = PASTA / "npz"
PASTA_PLOTS = PASTA / "plots"

SEED_PADRAO = 1

# Operador == do Vector3 da Unity: iguais se a distância for menor que 1e-5.
TOLERANCIA_UNITY = 1e-5

# Trava de segurança: no original o while não tem limite.
MAXIMO_DE_PASSOS = 100_000

def movimentos_com_meio_passo() -> np.ndarray:
    """
        As 124 direções do original: -1, -0.5, 0, 0.5 e 1 em cada eixo, sem o (0, 0, 0).
        A ordem dos laços (x por fora, z por dentro) é a do C#, para o sorteio
        cair no mesmo movimento quando o número sorteado é o mesmo.
    """
    passos = (-1.0, -0.5, 0.0, 0.5, 1.0)
    return np.array([m for m in product(passos, repeat=3) if m != (0.0, 0.0, 0.0)])

def movimento_ponderado(direcao: np.ndarray, weight: float, k: float, spacer: float,
                        movimentos: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """
        Sorteia um movimento, com mais chance para os que apontam ao destino.
        direcao: vetor da posição atual até o destino.
        weight, k: parâmetros do CaveGenerator; o produto controla o viés.
        spacer: tamanho do passo.
        movimentos: saída de movimentos_com_meio_passo().
        rng: gerador de numpy_rng.
    """
    unitarios = movimentos / np.linalg.norm(movimentos, axis=1, keepdims=True)
    afinidades = unitarios @ (direcao / np.linalg.norm(direcao))
    probabilidades = np.exp(afinidades * weight * k)
    acumulada = np.cumsum(probabilidades / probabilidades.sum())

    # Primeiro movimento em que a probabilidade acumulada alcança o sorteio.
    escolhido = int(np.searchsorted(acumulada, rng.random(), side="left"))
    if escolhido == len(movimentos):
        # O original devolve zero quando o arredondamento deixa a soma abaixo do sorteio.
        return np.zeros(3)
    return movimentos[escolhido] * spacer

def iguais(a: np.ndarray, b: np.ndarray) -> bool:
    """
        Igualdade de pontos como na Unity.
        a, b: pontos (x, y, z).
    """
    return bool(np.linalg.norm(a - b) < TOLERANCIA_UNITY)

def cortar_lacos(caminho: list[np.ndarray]) -> list[np.ndarray]:
    """
        Uma passada do corte de laços do original, com a mesma indexação.
        Quando o ponto j repete o ponto i, tudo de i até j - 1 sai e o ponto j
        assume o lugar i. O j segue contando depois do corte, como no for do C#.
        caminho: lista de pontos.
    """
    caminho = list(caminho)
    i = 0
    while i < len(caminho):
        atual = caminho[i]
        j = i + 1
        while j < len(caminho):
            if iguais(atual, caminho[j]):
                del caminho[i:j]
            j += 1
        i += 1
    return caminho

def caminhar(inicio: np.ndarray, fim: np.ndarray, weight: float, k: float, spacer: float,
             rng: np.random.Generator) -> np.ndarray:
    """
        Um caminho de inicio até fim, como WeightedRandomWalk.Generate().
        inicio, fim: posições dos waypoints.
        weight, k, spacer: parâmetros do CaveGenerator.
        rng: gerador de numpy_rng.
    """
    movimentos = movimentos_com_meio_passo()
    caminho = [inicio]
    atual = inicio

    while np.linalg.norm(atual - fim) > spacer:
        if len(caminho) > MAXIMO_DE_PASSOS:
            raise RuntimeError(f"a caminhada passou de {MAXIMO_DE_PASSOS} passos sem chegar")
        atual = atual + movimento_ponderado(fim - atual, weight, k, spacer, movimentos, rng)
        caminho.append(atual)

    if not iguais(atual, fim):
        caminho.append(fim)

    # O original repete a mesma passada duas vezes.
    caminho = cortar_lacos(cortar_lacos(caminho))
    return np.array(caminho)

def gerar_caminhos(grafo: Grafo, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """
        Um caminho por ligação, como PathGenerator.Generate().
        Devolve (pontos, inicios): todos os pontos juntos e o índice onde cada
        caminho começa, com o total no fim (o caminho c vai de inicios[c] a
        inicios[c + 1]).
        grafo: saída de carregar_caverna().
        rng: gerador de numpy_rng.
    """
    p = grafo.parametros
    caminhos = [caminhar(grafo.posicoes[a], grafo.posicoes[b], p["weight"], p["k"],
                         p["spacer"], rng)
                for a, b in grafo.arestas]
    inicios = np.cumsum([0] + [len(c) for c in caminhos])
    return np.concatenate(caminhos), inicios

def caminho_npz(nome: str, seed: int) -> Path:
    """
        Arquivo dos caminhos de uma caverna.
        nome: nome da caverna na cena.
        seed: seed da caminhada.
    """
    return PASTA_NPZ / f"{apelido(nome)}_seed{seed:03d}_caminhos.npz"

def main():
    # Importado aqui para quem só gera volumes não carregar o plotly.
    from cavegen.generators.random_walk.plot import figura_caminhos

    seed = int(sys.argv[1]) if len(sys.argv) > 1 else SEED_PADRAO
    PASTA_NPZ.mkdir(exist_ok=True)
    PASTA_PLOTS.mkdir(exist_ok=True)

    for caverna in cavernas_disponiveis():
        grafo = carregar_caverna(caverna)
        # Uma rng por caverna: a caminhada de uma não muda se a ordem da cena mudar.
        pontos, inicios = gerar_caminhos(grafo, numpy_rng(seed))

        saida = caminho_npz(grafo.nome, seed)
        np.savez_compressed(
            saida,
            pontos=pontos,
            inicios=inicios,
            waypoints=grafo.posicoes,
            nomes=np.array(grafo.nomes),
            arestas=grafo.arestas,
            seed=seed,
            caverna=grafo.nome,
            **grafo.parametros,
        )

        titulo = (f"{grafo.nome} - random walk ponderado (seed {seed}): "
                  f"{len(inicios) - 1} caminhos, {len(pontos)} pontos")
        plot = PASTA_PLOTS / saida.with_suffix(".html").name
        figura_caminhos(grafo, pontos, inicios, titulo).write_html(plot, include_plotlyjs="cdn")

        print(f"{grafo.nome}: {len(inicios) - 1} caminhos, {len(pontos)} pontos -> {saida.name}")

if __name__ == "__main__":
    main()
