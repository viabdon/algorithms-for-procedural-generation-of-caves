"""Converte lotes em XYZ para índices da grade em ZYX.

Uma escala comum preserva as proporções e centraliza a nuvem.
"""

from __future__ import annotations

import numpy as np


def normalize_xyz_to_zyx_indices(
    xyz_batch: np.ndarray,
    min_xyz: np.ndarray,
    max_xyz: np.ndarray,
    volume_shape: tuple[int, int, int],
) -> np.ndarray:
    """Mapeia um lote XYZ de float32 para índices inteiros ZYX.

    Informe os limites globais da nuvem e uma grade com pelo menos dois voxels em cada eixo.

    Um eixo sem extensão é posicionado no centro da grade.
    """

    _validate_xyz_batch(xyz_batch)
    _validate_bounds(min_xyz, max_xyz)
    _validate_volume_shape(volume_shape)
    if np.any(xyz_batch < min_xyz) or np.any(xyz_batch > max_xyz):
        raise ValueError("xyz_batch coordinates must be within the global XYZ bounds.")

    if xyz_batch.shape[0] == 0:
        return np.empty((0, 3), dtype=np.intp)

    # Converte as dimensões ZYX nos últimos índices válidos em XYZ.
    depth, height, width = volume_shape
    target_span_xyz = np.array((width - 1, height - 1, depth - 1), dtype=np.float32)
    source_span_xyz = max_xyz - min_xyz
    non_degenerate = source_span_xyz > 0

    # Calcula uma escala comum usando os eixos com extensão.
    if np.any(non_degenerate):
        scale = np.min(target_span_xyz[non_degenerate] / source_span_xyz[non_degenerate])
    else:
        scale = np.float32(0.0)

    # Desloca o mínimo para zero, aplica a escala e centraliza a nuvem.
    padding_xyz = (target_span_xyz - source_span_xyz * scale) / np.float32(2.0)
    grid_xyz = (xyz_batch - min_xyz) * scale + padding_xyz

    # Posiciona eixos sem extensão no centro da dimensão correspondente.
    for axis, has_extent in enumerate(non_degenerate):
        if not has_extent:
            grid_center = target_span_xyz[axis] / np.float32(2.0)
            grid_xyz[:, axis] = grid_center

    # Arredonda e limita os índices às bordas da grade.
    indices_xyz = np.rint(grid_xyz).astype(np.intp)
    np.clip(
        a=indices_xyz,
        a_min=0,
        a_max=target_span_xyz.astype(np.intp),
        out=indices_xyz,
    )

    # As coordenadas chegam em XYZ. Os índices da grade saem em ZYX.
    return indices_xyz[:, (2, 1, 0)]


def _validate_xyz_batch(xyz_batch: np.ndarray) -> None:
    """Valida um lote XYZ de float32 com coordenadas finitas."""

    if not isinstance(xyz_batch, np.ndarray):
        raise TypeError("xyz_batch must be a numpy.ndarray.")
    if xyz_batch.ndim != 2 or xyz_batch.shape[1] != 3:
        raise ValueError(f"xyz_batch must have shape (N, 3), got {xyz_batch.shape}.")
    if xyz_batch.dtype != np.float32:
        raise TypeError(f"xyz_batch must use float32, got {xyz_batch.dtype}.")
    if not np.isfinite(xyz_batch).all():
        raise ValueError("xyz_batch must contain only finite coordinates.")


def _validate_bounds(min_xyz: np.ndarray, max_xyz: np.ndarray) -> None:
    """Valida limites XYZ finitos e ordenados."""

    for name, bound in (("min_xyz", min_xyz), ("max_xyz", max_xyz)):
        if not isinstance(bound, np.ndarray):
            raise TypeError(f"{name} must be a numpy.ndarray.")
        if bound.shape != (3,):
            raise ValueError(f"{name} must have shape (3,), got {bound.shape}.")
        if bound.dtype != np.float32:
            raise TypeError(f"{name} must use float32, got {bound.dtype}.")
        if not np.isfinite(bound).all():
            raise ValueError(f"{name} must contain only finite coordinates.")

    if np.any(min_xyz > max_xyz):
        raise ValueError("min_xyz must be less than or equal to max_xyz on every axis.")


def _validate_volume_shape(volume_shape: tuple[int, int, int]) -> None:
    """Valida as dimensões da grade em ZYX."""

    if len(volume_shape) != 3:
        raise ValueError(f"volume_shape must have three dimensions, got {volume_shape}.")
    if any(isinstance(size, bool) or not isinstance(size, (int, np.integer)) for size in volume_shape):
        raise TypeError("volume_shape dimensions must be integers.")
    if any(size < 2 for size in volume_shape):
        raise ValueError("volume_shape dimensions must be at least 2.")
