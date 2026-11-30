"""Testa a serialização sem perdas de volumes booleanos em bytes."""

from __future__ import annotations

import unittest

import numpy as np

from cavegen.core.volume import Volume3D
from cavegen.datastream.grpc_adapter import raw_bytes_to_volume, volume_to_raw_bytes


class GrpcAdapterTests(unittest.TestCase):
    """Verifica que a serialização preserva as dimensões e os valores do volume."""

    def test_round_trips_a_non_byte_aligned_volume(self) -> None:
        """Verifica que os bits excedentes no último byte não alteram os voxels."""
        source = Volume3D(
            np.array(
                [[[True, False, True], [False, True, False]], [[False, True, True], [True, False, False]]]
            )
        )

        shape, payload = volume_to_raw_bytes(source)
        restored = raw_bytes_to_volume(shape, payload)

        self.assertEqual(shape, source.shape)
        np.testing.assert_array_equal(restored.data, source.data)
        self.assertEqual(restored.metadata, {"source": "grpc_payload"})


if __name__ == "__main__":
    unittest.main()
