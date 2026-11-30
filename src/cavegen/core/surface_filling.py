"""Identifica regiões cercadas pela superfície com flood fill externo.

Aberturas e lacunas permitem que o exterior alcance a cavidade. Veja docs/preparacao-volumes.md.
"""

import numpy as np

from cavegen.tools.flood_fill import inundar

EXTERIOR = 0
SURFACE = 1
INTERIOR = 2


def classify_surface_by_flood_fill(surface: np.ndarray) -> np.ndarray:
    """Retorna rótulos uint8: 0 para exterior, 1 para superfície observada e 2 para vazio cercado.

    A busca parte de fora da grade e avança por faces. A entrada e os voxels observados são
    preservados.
    """
    if not isinstance(surface, np.ndarray):
        raise TypeError("surface must be a numpy.ndarray.")
    if surface.ndim != 3 or any(size == 0 for size in surface.shape):
        raise ValueError("surface must be a nonempty 3D grid.")
    if surface.dtype != np.bool_:
        raise TypeError("surface must have boolean dtype.")
    _, enclosed = inundar(surface)
    classification = np.zeros(surface.shape, dtype=np.uint8)
    classification[surface] = SURFACE
    classification[enclosed] = INTERIOR
    return classification
