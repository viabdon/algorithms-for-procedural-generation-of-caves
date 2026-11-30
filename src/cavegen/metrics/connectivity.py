from __future__ import annotations

import numpy as np
from scipy import ndimage

from cavegen.metrics.validation import validate_connectivity, validate_volume

_STRUCTURE_6 = ndimage.generate_binary_structure(rank=3, connectivity=1)
_STRUCTURE_26 = ndimage.generate_binary_structure(rank=3, connectivity=3)


def connected_components(volume: np.ndarray, connectivity: int = 6) -> tuple[np.ndarray, int]:
    """Rotula os componentes de ar e retorna a grade de rótulos e a contagem.

    Conectividade 6 une faces. Conectividade 26 inclui arestas e cantos. O rótulo 0 indica
    rocha.
    """
    volume = validate_volume(volume)
    connectivity = validate_connectivity(connectivity)
    structure = _STRUCTURE_6 if connectivity == 6 else _STRUCTURE_26
    labeled, count = ndimage.label(volume, structure=structure)
    return labeled, int(count)


def largest_component(volume: np.ndarray, connectivity: int = 6) -> np.ndarray:
    """Retorna a máscara do maior componente de ar.

    Em empate usa o primeiro rótulo. Uma grade de rocha produz uma máscara vazia.
    """
    labeled, count = connected_components(volume, connectivity=connectivity)
    if count == 0:
        return np.zeros_like(volume, dtype=bool)
    component_sizes = np.bincount(labeled.ravel())
    component_sizes[0] = 0
    largest_label = int(component_sizes.argmax())
    return labeled == largest_label


def largest_component_ratio(volume: np.ndarray, connectivity: int = 6) -> float:
    """Retorna a fração dos voxels de ar no maior componente, ou zero se não houver ar."""
    volume_bool = validate_volume(volume)
    connectivity = validate_connectivity(connectivity)
    open_voxels = int(volume_bool.sum())
    if open_voxels == 0:
        return 0.0
    return float(largest_component(volume_bool, connectivity=connectivity).sum() / open_voxels)
