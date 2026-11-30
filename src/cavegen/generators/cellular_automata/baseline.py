"""Contém o autômato celular usado pelo benchmark estrutural e pelo menu de geração."""

import numpy as np

from cavegen.core.seed import numpy_rng
from cavegen.core.volume import Volume3D
from cavegen.generators.cellular_automata.generator import BorderTreatment, neighbor_counts


def generate_cellular_automata(
    shape: tuple[int, int, int] = (64, 64, 64),
    seed: int | None = None,
    initial_open_probability: float = 0.45,
    iterations: int = 5,
    threshold_open_neighbors: int = 13,
    keep_border_solid: bool = True,
) -> Volume3D:
    """Gera o volume de referência do benchmark com a regra histórica de 26 vizinhos."""
    if not 0.0 <= initial_open_probability <= 1.0:
        raise ValueError("initial_open_probability must be between 0 and 1.")
    if iterations < 0:
        raise ValueError("iterations must be non-negative.")
    if not 0 <= threshold_open_neighbors <= 26:
        raise ValueError("threshold_open_neighbors must be between 0 and 26.")

    volume = numpy_rng(seed).random(shape) < initial_open_probability
    if keep_border_solid:
        _close_border(volume)
    for _ in range(iterations):
        # A contagem compartilhada inclui a célula central. Subtraia-a para contar só os vizinhos.
        neighbors = neighbor_counts(volume, BorderTreatment.ZEROS) - volume
        volume = neighbors >= threshold_open_neighbors
        if keep_border_solid:
            _close_border(volume)

    return Volume3D.from_array(
        volume,
        algorithm="cellular_automata",
        seed=seed,
        initial_open_probability=initial_open_probability,
        iterations=iterations,
        threshold_open_neighbors=threshold_open_neighbors,
    )


def _close_border(volume: np.ndarray) -> None:
    volume[[0, -1], :, :] = False
    volume[:, [0, -1], :] = False
    volume[:, :, [0, -1]] = False
