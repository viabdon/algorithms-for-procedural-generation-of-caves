"""Grava grades de superfície em NPZ com metadados em JSON. True marca parede observada."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping

import numpy as np


def save_surface_npz(
    surface_voxels: np.ndarray,
    path: str | Path,
    metadata: Mapping[str, Any],
) -> None:
    """Grava a grade surface_voxels e os metadados em um NPZ.

    Cria as pastas necessárias e armazena a grade como uint8.
    """

    _validate_surface_voxels(surface_voxels)
    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        output_path,
        surface_voxels=surface_voxels.astype(np.uint8),
        metadata=json.dumps(dict(metadata)),
    )


def load_surface_npz(path: str | Path) -> tuple[np.ndarray, dict[str, Any]]:
    """Lê uma grade booleana com surface_voxels e metadados JSON válidos."""

    with np.load(Path(path), allow_pickle=False) as file:
        if "surface_voxels" not in file or "metadata" not in file:
            raise ValueError("Surface archive must contain surface_voxels and metadata.")
        surface_voxels = file["surface_voxels"].astype(bool)
        metadata_raw = str(file["metadata"])

    _validate_surface_voxels(surface_voxels)
    try:
        metadata = json.loads(metadata_raw)
    except json.JSONDecodeError as error:
        raise ValueError("Surface archive metadata must be valid JSON.") from error
    if not isinstance(metadata, dict):
        raise ValueError("Surface archive metadata must be a JSON object.")
    return surface_voxels, metadata


def _validate_surface_voxels(surface_voxels: np.ndarray) -> None:
    """Valida o formato tridimensional da grade de superfície."""

    if not isinstance(surface_voxels, np.ndarray):
        raise TypeError("surface_voxels must be a numpy.ndarray.")
    if surface_voxels.ndim != 3:
        raise ValueError(
            "surface_voxels must be a 3D array, "
            f"got shape {surface_voxels.shape}."
        )
    if surface_voxels.dtype != np.bool_:
        raise TypeError("surface_voxels must use bool dtype.")
