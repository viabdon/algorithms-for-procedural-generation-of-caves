"""Reavalia um volume salvo sem regenerar sua geometria."""

from __future__ import annotations

from pathlib import Path
from zipfile import BadZipFile

from cavegen.benchmark.records import (
    append_experiment_record,
    create_experiment_context,
    make_experiment_record,
)
from cavegen.datastream.voxel_io import load_volume_npz
from cavegen.metrics.structural import MetricValue
from cavegen.metrics.validation import Connectivity, SpacingZYX


def evaluate_archive(
    volume_path: str | Path,
    out_csv: str | Path,
    *,
    connectivity: Connectivity = 6,
    spacing_zyx: SpacingZYX = (1.0, 1.0, 1.0),
) -> dict[str, MetricValue]:
    """Acrescenta ao CSV as métricas de um Volume3D salvo em NPZ.

    Preserva o arquivo de origem e deixa tempo de geração e RSS em branco. Um NPZ de superfície
    é rejeitado.
    """
    source = Path(volume_path)
    try:
        volume = load_volume_npz(source)
    except OSError as error:
        raise OSError(f"{source}: {error.strerror or error}") from error
    except (KeyError, TypeError, ValueError, BadZipFile) as error:
        raise ValueError(f"{source}: expected a Volume3D NPZ with data, not surface_voxels.") from error
    if not isinstance(volume.metadata, dict):
        raise ValueError(f"{source}: volume metadata must be a JSON object.")
    row = make_experiment_record(
        volume,
        context=create_experiment_context("structural_reevaluation", "existing_volume"),
        algorithm=str(volume.metadata.get("algorithm", "unknown")),
        seed=volume.metadata.get("seed"),
        volume_path=source,
        parameters=volume.metadata,
        variant="structural_evaluation",
        connectivity=connectivity,
        spacing_zyx=spacing_zyx,
    )
    append_experiment_record(out_csv, row)
    return row
