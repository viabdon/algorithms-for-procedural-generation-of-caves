"""Verifica que a montagem preserva o ar e rejeita trechos desconectados."""

import json

import numpy as np
import pytest

from cavegen.core.volume import Volume3D
from cavegen.datastream.voxel_io import load_volume_npz, save_volume_npz
from cavegen.tools.assemble_galleries import assemble_galleries, main


def gallery():
    data = np.zeros((64, 64, 64), dtype=bool)
    data[29:35, 29:35, 2:62] = True
    return Volume3D(data, {"voxel_size": 0.16})


def test_assembly_joins_existing_air_without_adding_voxels():
    volume = gallery()
    merged = assemble_galleries([(volume, (0, 0, -20)), (volume, (0, 0, 39))], voxel_size=0.16)
    assert merged.metadata["origin_zyx"] == [0, 0, -20]
    assert merged.shape == (64, 64, 123)
    expected = np.zeros(merged.shape, dtype=bool)
    expected[29:35, 29:35, 2:121] = True
    np.testing.assert_array_equal(merged.data, expected)


def test_assembly_accepts_face_contact_and_rejects_a_gap_or_different_scale():
    volume = gallery()
    assert assemble_galleries([(volume, (0, 0, 0)), (volume, (0, 0, 60))],
                              voxel_size=0.16).open_voxels == 2 * volume.open_voxels
    with pytest.raises(ValueError, match="2 air components"):
        assemble_galleries([(volume, (0, 0, 0)), (volume, (0, 0, 61))], voxel_size=0.16)
    with pytest.raises(ValueError, match="voxel size differs"):
        assemble_galleries([(volume, (0, 0, 0))], voxel_size=0.28)


def test_assembly_cli_reads_parts_relative_to_plan_and_keeps_provenance(tmp_path):
    volume = gallery()
    volume.metadata["seed"] = 17
    save_volume_npz(volume, tmp_path / "seed_17.npz")
    plan = tmp_path / "plan.json"
    plan.write_text(json.dumps({"voxel_size": 0.16, "parts": [
        {"volume": "seed_17.npz", "offset_zyx": [0, 0, offset]} for offset in (0, 60)
    ]}))
    output = tmp_path / "cave.npz"
    main([str(plan), "--output", str(output)])
    saved = load_volume_npz(output)
    assert saved.metadata["parts"][1]["seed"] == 17
    assert saved.open_voxels == 2 * volume.open_voxels
