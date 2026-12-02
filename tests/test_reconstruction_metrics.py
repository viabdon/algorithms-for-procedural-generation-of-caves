import numpy as np
import pytest

from cavegen.metrics.reconstruction import AlignedReconstruction, air_boundary


def test_distancia_entre_superficies_e_direcional_e_em_metros():
    air = np.zeros((9, 9, 9), dtype=bool)
    air[4, 4, 2] = True
    wall = np.zeros_like(air)
    wall[4, 4, [3, 7]] = True
    evaluation = AlignedReconstruction(air, wall, np.ones_like(air), 0.16)
    result = evaluation.evaluate(air)
    assert result["surface_to_wall_mean_m"] == pytest.approx(0.16)
    assert result["wall_to_surface_mean_m"] == pytest.approx(0.48)
    assert result["air_iou"] == result["air_size_ratio"] == result["surface_size_ratio"] == 1
    assert result["wall_as_air"] == 0


def test_tampas_e_vazio_degenerado_ficam_fora_da_distancia():
    reference = np.zeros((6, 6, 6), dtype=bool)
    reference[1:5, 2:4, 2:4] = True
    wall = air_boundary(reference)
    lateral = np.ones_like(wall)
    lateral[[1, 4], :, :] = False
    evaluation = AlignedReconstruction(reference, wall, lateral, 0.16)
    result = evaluation.evaluate(reference)
    assert result["surface_voxels"] == 8
    assert result["surface_to_wall_mean_m"] == result["wall_to_surface_mean_m"] == 0
    assert result["largest_surface_ratio"] == 1
    assert evaluation.evaluate(np.zeros_like(wall))["surface_to_wall_mean_m"] is None
    assert evaluation.evaluate(np.zeros_like(wall))["air_iou"] == 0
    assert not air_boundary(np.ones_like(wall)).any()
    with pytest.raises(ValueError, match="mesma grade"):
        AlignedReconstruction(reference, wall[1:], lateral, 0.16)


def test_historico_incorpora_apenas_lotes_neurais_sem_pares():
    import json

    from cavegen.benchmark.reconstruction import ARCHIVE, CONFIG, archived_gans

    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    outputs, scores, trainings = archived_gans(config, ARCHIVE)
    assert {r["method"] for r in outputs} == {"gan_occupancy", "gan_sdf"}
    assert len(outputs) == 384 and len(scores) == 18 and len(trainings) == 6
    assert all("crop" not in r and "air_iou" not in r for r in outputs)
