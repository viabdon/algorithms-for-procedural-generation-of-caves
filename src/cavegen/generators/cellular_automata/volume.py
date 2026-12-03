"""Gera um Volume3D com o CA27 para o benchmark estrutural e o menu de geração."""

from cavegen.core.seed import numpy_rng
from cavegen.core.volume import Volume3D
from cavegen.generators.cellular_automata.generator import BorderTreatment, cellular_automata


def generate_cellular_automata(
    shape: tuple[int, int, int] = (64, 64, 64),
    seed: int | None = None,
    initial_open_probability: float = 0.5,
    iterations: int = 4,
    threshold_open_neighbors: int = 13,
    border_treatment: str = "zeros",
) -> Volume3D:
    """Sorteia a grade inicial e aplica o CA27, que conta as 27 células do cubo 3x3x3.

    Os padrões são os do CA sem guia do catálogo: p=0,5, limiar 13, quatro iterações e borda
    sólida (fora da grade conta como rocha). Com a mesma semente, a grade inicial é a de
    generate_seed_matrix.
    """
    if not 0.0 <= initial_open_probability <= 1.0:
        raise ValueError("initial_open_probability must be between 0 and 1.")
    if iterations < 0:
        raise ValueError("iterations must be non-negative.")
    if not 0 <= threshold_open_neighbors <= 27:
        raise ValueError("threshold_open_neighbors must be between 0 and 27.")
    border = BorderTreatment(border_treatment)
    if border is BorderTreatment.RANDOM:
        raise ValueError("A borda sorteada usa o gerador global e não é reproduzível.")

    initial = (numpy_rng(seed).random(shape) < initial_open_probability).astype(int)
    air = cellular_automata(initial, threshold_open_neighbors, border, iterations)[0]
    return Volume3D.from_array(
        air,
        algorithm="cellular_automata",
        seed=seed,
        initial_open_probability=initial_open_probability,
        iterations=iterations,
        threshold_open_neighbors=threshold_open_neighbors,
        border_treatment=border.value,
    )
