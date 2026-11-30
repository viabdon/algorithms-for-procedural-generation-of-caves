"""Cellular automaton used by the structural benchmark and generation menu."""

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
    """Generate the benchmark baseline with the historical 26-neighbor rule."""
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
        # The shared counter includes the center. The benchmark counts neighbors only.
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
