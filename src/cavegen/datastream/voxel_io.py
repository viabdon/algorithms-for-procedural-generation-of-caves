"""Armazena volumes Volume3D em NPZ com máscara compacta e metadados em JSON.

True marca ar. Grades de superfície usam outro formato.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np

from cavegen.core.volume import Volume3D


def save_volume_npz(volume: Volume3D, path: str | Path) -> None:
    """Cria as pastas necessárias e salva o volume como uint8 com metadados em JSON."""

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(path, data=volume.data.astype(np.uint8), metadata=json.dumps(volume.metadata))


def load_volume_npz(path: str | Path) -> Volume3D:
    """Lê um NPZ e devolve o Volume3D com dados booleanos.

    Arquivos antigos sem JSON válido recebem metadados vazios.
    """

    with np.load(Path(path), allow_pickle=False) as file:
        data = file["data"].astype(bool)
        metadata_raw = str(file["metadata"]) if "metadata" in file else "{}"
    try:
        metadata: dict[str, Any] = json.loads(metadata_raw)
    except json.JSONDecodeError:
        metadata = {}
    return Volume3D(data=data, metadata=metadata)
