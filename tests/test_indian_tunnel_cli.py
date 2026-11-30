"""Exercise the experimental Indian Tunnel CLI with paths supplied by the caller."""

import subprocess
import sys
from pathlib import Path

import numpy as np

from cavegen.datastream.surface_io import load_surface_npz

SCRIPT = Path(__file__).resolve().parents[1] / "indian_tunnel_temp" / "voxelizacao.py"


def test_indian_tunnel_cli_accepts_explicit_input_and_output(tmp_path):
    cloud = tmp_path / "nuvem com espaço.f32"
    points = np.zeros((2, 7), dtype="<f4")
    points[1, :3] = [1, 2, 3]
    points.tofile(cloud)
    output = tmp_path / "saídas" / "surface.npz"

    subprocess.run(
        [sys.executable, str(SCRIPT), "8", "--input", str(cloud), "--output", str(output)],
        check=True,
        capture_output=True,
    )

    surface, metadata = load_surface_npz(output)
    assert surface.shape == (8, 8, 8)
    assert surface.any()
    assert metadata["bounds_path"] is None
    assert np.allclose(metadata["max_xyz"], [1, 2, 3])


def test_indian_tunnel_cli_rejects_an_empty_cloud_before_writing(tmp_path):
    cloud = tmp_path / "empty.f32"
    cloud.touch()
    output = tmp_path / "surface.npz"

    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--input", str(cloud), "--output", str(output)],
        capture_output=True,
    )

    assert result.returncode == 2
    assert b"--input" in result.stderr
    assert b"F32" in result.stderr
    assert not output.exists()
