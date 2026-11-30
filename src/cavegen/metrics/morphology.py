from __future__ import annotations

import numpy as np
from scipy import ndimage

from cavegen.metrics.validation import SpacingZYX, validate_spacing, validate_volume


def open_ratio(volume: np.ndarray) -> float:
    """Retorna a fração de voxels de ar na grade booleana ZYX."""
    volume_bool = validate_volume(volume)
    return float(volume_bool.sum() / volume_bool.size)


def distance_transform_stats(
    volume: np.ndarray,
    *,
    spacing_zyx: SpacingZYX = (1.0, 1.0, 1.0),
) -> dict[str, float | None]:
    """Resume as distâncias euclidianas do centro de cada voxel de ar ao centro de rocha mais próximo.

    Envolve a grade mista com uma camada sólida. Grades só de ar ou só de rocha retornam None
    nas métricas de distância.

    Veja docs/metricas-estruturais.md para unidades, convenções e casos degenerados.
    """
    volume_bool = validate_volume(volume)
    spacing_zyx = validate_spacing(spacing_zyx)
    if not volume_bool.any() or volume_bool.all():
        return {"dt_mean": None, "dt_median": None, "dt_max": None}
    padded = np.pad(volume_bool, 1, mode="constant", constant_values=False)
    distances = ndimage.distance_transform_edt(padded, sampling=spacing_zyx)
    open_distances = distances[1:-1, 1:-1, 1:-1][volume_bool]
    return {
        "dt_mean": float(open_distances.mean()),
        "dt_median": float(np.median(open_distances)),
        "dt_max": float(open_distances.max()),
    }
