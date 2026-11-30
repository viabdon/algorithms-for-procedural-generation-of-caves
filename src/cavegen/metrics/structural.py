"""Calcula métricas estruturais sem depender da geração ou da medição de recursos."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import numpy as np

from cavegen.core.volume import Volume3D
from cavegen.metrics.connectivity import connected_components
from cavegen.metrics.morphology import distance_transform_stats
from cavegen.metrics.validation import (
    Connectivity,
    SpacingZYX,
    validate_connectivity,
    validate_spacing,
    validate_volume,
)

STRUCTURAL_SCHEMA_VERSION = "structural-v1"
MetricValue = str | int | float | bool | None


@dataclass(frozen=True, slots=True)
class StructuralMetrics:
    """Reúne as métricas imutáveis de um volume gerado.

    As distâncias são medidas entre centros, na unidade do espaçamento. Grades só de ar ou só de
    rocha têm distâncias ausentes e motivo explícito.

    Veja docs/metricas-estruturais.md.
    """

    total_voxels: int
    open_voxels: int
    open_ratio: float
    component_count: int
    largest_component_voxels: int
    largest_component_ratio: float
    distance_mean: float | None
    distance_median: float | None
    distance_max: float | None
    connectivity: Connectivity
    is_degenerate: bool
    degenerate_reason: Literal["no_open_voxels", "no_solid_voxels"] | None
    shape_zyx: tuple[int, int, int]
    spacing_zyx: SpacingZYX

    def to_record(self) -> dict[str, MetricValue]:
        """Retorna as métricas em colunas escalares versionadas. Distâncias ausentes ficam como None."""
        return {
            "structural_schema_version": STRUCTURAL_SCHEMA_VERSION,
            "axis_order": "ZYX",
            "shape_depth": self.shape_zyx[0],
            "shape_height": self.shape_zyx[1],
            "shape_width": self.shape_zyx[2],
            "spacing_z": self.spacing_zyx[0],
            "spacing_y": self.spacing_zyx[1],
            "spacing_x": self.spacing_zyx[2],
            "distance_unit": "voxel" if self.spacing_zyx == (1.0, 1.0, 1.0) else "spacing_unit",
            "exterior_policy": "solid",
            "distance_reference": "voxel_centers",
            "connectivity": self.connectivity,
            "total_voxels": self.total_voxels,
            "open_voxels": self.open_voxels,
            "open_ratio": self.open_ratio,
            "component_count": self.component_count,
            "largest_component_voxels": self.largest_component_voxels,
            "largest_component_ratio": self.largest_component_ratio,
            "dt_mean": self.distance_mean,
            "dt_median": self.distance_median,
            "dt_max": self.distance_max,
            "is_degenerate": self.is_degenerate,
            "degenerate_reason": self.degenerate_reason,
        }


def evaluate_structure(
    volume: Volume3D,
    *,
    connectivity: Connectivity = 6,
    spacing_zyx: SpacingZYX = (1.0, 1.0, 1.0),
) -> StructuralMetrics:
    """Avalia um Volume3D booleano em ZYX e devolve métricas determinísticas.

    Informe a conectividade e o espaçamento. A avaliação aceita qualquer grade 3D não vazia e
    preserva os voxels.

    Veja docs/metricas-estruturais.md.
    """
    if not isinstance(volume, Volume3D):
        raise TypeError("volume must be a Volume3D; raw arrays belong to individual metrics.")
    data = validate_volume(volume.data)
    connectivity = validate_connectivity(connectivity)
    spacing_zyx = validate_spacing(spacing_zyx)
    labeled, component_count = connected_components(data, connectivity)
    sizes = np.bincount(labeled.ravel())
    largest_size = int(sizes[1:].max()) if component_count else 0
    del labeled, sizes
    open_voxels = int(np.count_nonzero(data))
    reason = None
    if open_voxels == 0:
        reason = "no_open_voxels"
    elif open_voxels == data.size:
        reason = "no_solid_voxels"
    distances = distance_transform_stats(data, spacing_zyx=spacing_zyx)
    return StructuralMetrics(
        total_voxels=int(data.size),
        open_voxels=open_voxels,
        open_ratio=float(open_voxels / data.size),
        component_count=component_count,
        largest_component_voxels=largest_size,
        largest_component_ratio=float(largest_size / open_voxels) if open_voxels else 0.0,
        distance_mean=distances["dt_mean"],
        distance_median=distances["dt_median"],
        distance_max=distances["dt_max"],
        connectivity=connectivity,
        is_degenerate=reason is not None,
        degenerate_reason=reason,
        shape_zyx=volume.shape,
        spacing_zyx=spacing_zyx,
    )
