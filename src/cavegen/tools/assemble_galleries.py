"""Monta máscaras de galeria alinhadas e verifica a continuidade do ar por faces."""

from __future__ import annotations

import argparse
from collections.abc import Sequence
import json
from pathlib import Path

import numpy as np

from cavegen.core.volume import Volume3D
from cavegen.datastream.voxel_io import load_volume_npz, save_volume_npz
from cavegen.metrics.connectivity import connected_components


def assemble_galleries(parts: Sequence[tuple[Volume3D, Sequence[int]]], *, voxel_size: float) -> Volume3D:
    """Posiciona as máscaras por deslocamentos inteiros ZYX e une os voxels de ar."""
    if not parts or type(voxel_size) not in (int, float) or not np.isfinite(voxel_size) or voxel_size <= 0:
        raise ValueError("Provide at least one gallery and a positive, finite voxel size in meters")

    for index, (volume, offset) in enumerate(parts, 1):
        if len(offset) != 3 or any(type(coord) is not int for coord in offset):
            raise ValueError(f"Gallery {index}: offset must contain three integer ZYX coordinates")
        if not volume.data.any() or volume.data.all():
            raise ValueError(f"Gallery {index}: expected both air and solid voxels")
        if volume.metadata.get("axis_order", "ZYX") != "ZYX":
            raise ValueError(f"Gallery {index}: expected ZYX axis order")
        declared_size = volume.metadata.get("voxel_size", voxel_size)
        if declared_size != voxel_size:
            raise ValueError(f"Gallery {index}: voxel size differs from assembly plan")

    origin = [min(offset[axis] for _, offset in parts) for axis in range(3)]
    stop = [max(offset[axis] + volume.shape[axis] for volume, offset in parts) for axis in range(3)]
    data = np.zeros(tuple(hi - lo for lo, hi in zip(origin, stop)), dtype=bool)
    for volume, offset in parts:
        region = tuple(slice(o - start, o - start + width)
                       for o, start, width in zip(offset, origin, volume.shape))
        data[region] |= volume.data

    _, count = connected_components(data, connectivity=6)
    if count != 1:
        raise ValueError(f"Assembly has {count} air components. Align galleries with face contact or overlap.")
    return Volume3D(data, {"algorithm": "gallery_assembly", "semantic": "true_means_cave_air",
                           "axis_order": "ZYX", "voxel_size": voxel_size, "units": "m",
                           "origin_zyx": origin, "connectivity": 6,
                           "parts": [{"offset_zyx": list(offset), "shape_zyx": list(volume.shape),
                                      "air_voxels": volume.open_voxels}
                                     for volume, offset in parts]})


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path, help="JSON with voxel_size and parts (volume, offset_zyx)")
    parser.add_argument("--output", type=Path, required=True, help="New output NPZ")
    args = parser.parse_args(argv)
    if args.output.suffix != ".npz" or args.output.exists():
        parser.error("Choose a new .npz output file")
    plan = json.loads(args.plan.read_text(encoding="utf-8"))
    files = [args.plan.parent / row["volume"] for row in plan["parts"]]
    parts = [(load_volume_npz(path), row["offset_zyx"]) for path, row in zip(files, plan["parts"])]
    volume = assemble_galleries(parts, voxel_size=plan["voxel_size"])
    for record, path, (part, _) in zip(volume.metadata["parts"], files, parts):
        record["volume"] = str(path.resolve())
        for name in ("seed", "checkpoint_sha256", "training_step"):
            if name in part.metadata:
                record[name] = part.metadata[name]
    save_volume_npz(volume, args.output)
    print(f"{args.output}: {volume.open_voxels:,} air voxels in one component")


if __name__ == "__main__":
    main()
