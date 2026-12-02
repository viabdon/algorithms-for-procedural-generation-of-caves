"""Fidelidade espacial entre um volume gerado e a evidência do mesmo recorte."""

from __future__ import annotations

import numpy as np
from scipy.ndimage import binary_erosion, distance_transform_edt, generate_binary_structure

from cavegen.metrics.connectivity import largest_component_ratio
from cavegen.metrics.iou import voxel_iou
from cavegen.metrics.validation import validate_volume

FACES = generate_binary_structure(3, 1)


def air_boundary(air: np.ndarray) -> np.ndarray:
    """Centros dos voxels de ar com face em contato com sólido dentro da grade."""
    return air & ~binary_erosion(air, structure=FACES, border_value=1)


class AlignedReconstruction:
    """Mantém a parede observada e o ar candidato como referências distintas."""

    def __init__(self, reference_air: np.ndarray, wall: np.ndarray, lateral: np.ndarray,
                 voxel_size: float):
        self.reference_air = validate_volume(reference_air)
        self.wall = validate_volume(wall)
        self.lateral = validate_volume(lateral)
        if self.wall.shape != reference_air.shape or self.lateral.shape != reference_air.shape:
            raise ValueError("A comparação espacial exige a mesma grade registrada.")
        if not np.isfinite(voxel_size) or voxel_size <= 0:
            raise ValueError("Esperado espaçamento positivo em metros.")
        self.voxel_size = voxel_size
        self.observed_wall = wall & lateral
        self.wall_distance = (distance_transform_edt(~self.observed_wall, sampling=voxel_size)
                              if self.observed_wall.any() else None)
        self.reference_surface_voxels = int(np.count_nonzero(air_boundary(reference_air) & lateral))
        self.reference_air_voxels = int(reference_air.sum())
        self.wall_voxels = int(wall.sum())

    def evaluate(self, air: np.ndarray) -> dict:
        air = validate_volume(air)
        if air.shape != self.reference_air.shape:
            raise ValueError("A máscara gerada não está na grade registrada do recorte.")
        surface = air_boundary(air) & self.lateral
        surface_voxels = int(surface.sum())
        forward = reverse = None
        if surface_voxels and self.wall_distance is not None:
            forward = float(self.wall_distance[surface].mean())
            distances = distance_transform_edt(~surface, sampling=self.voxel_size)
            reverse = float(distances[self.observed_wall].mean())
        return {
            "surface_to_wall_mean_m": forward, "wall_to_surface_mean_m": reverse,
            "air_iou": voxel_iou(air, self.reference_air) if self.reference_air_voxels else None,
            "wall_as_air": float((self.wall & air).sum() / self.wall_voxels) if self.wall_voxels else None,
            "air_size_ratio": float(air.sum() / self.reference_air_voxels) if self.reference_air_voxels else None,
            "surface_voxels": surface_voxels,
            "surface_size_ratio": (surface_voxels / self.reference_surface_voxels
                                   if self.reference_surface_voxels else None),
            "largest_surface_ratio": (largest_component_ratio(surface, connectivity=26)
                                      if surface_voxels else None),
        }
