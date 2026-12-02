import numpy as np
import pytest

from cavegen.datastream.centreline import passages_from_graph
from cavegen.datastream.centreline_walk import COMPLETE, Walk
from cavegen.generators.random_walk import recorte


def gallery():
    """Galeria em Y para distinguir a vertical da Unity da vertical do levantamento."""
    spec = {
        "units": "m", "origin_xyz": [10., 20., 30.], "source_origin_xyz": [1., 2., 3.],
        "voxel_size": 0.16, "shape_zyx": [28, 30, 20], "branch": "passagem_001",
        "proposal": {"cut_stations": [0., 3.]},
        "sections": [{"point_xyz": [11., y, 32.], "inward_normal_xyz": [0., sign, 0.]}
                     for y, sign in [(20.8, 1.), (23.8, -1.)]],
    }
    nodes = np.array([section["point_xyz"] for section in spec["sections"]])
    passages = passages_from_graph(nodes + spec["source_origin_xyz"], np.array([[0, 1]]))
    wall = np.zeros(spec["shape_zyx"], dtype=bool)
    wall[9:16, 5:24, [1, 12]] = True
    return spec, passages, wall


def test_gera_na_posicao_das_secoes_e_aplica_a_janela_do_manifesto(monkeypatch):
    spec, passages, wall = gallery()
    original = recorte.CropFrame.from_spec(spec)
    shifted = recorte.CropFrame.from_spec(spec, {
        "resolution": 20, "native_shape_zyx": spec["shape_zyx"],
        "source_start_zyx": [4, 5, 0], "target_start_zyx": [0, 0, 0],
    })
    monkeypatch.setattr(recorte, "walk_route", lambda _, path, *a, **k: Walk(path.xyz, COMPLETE))
    walk = recorte.prepare_waypoints(wall, spec, original, passages)
    first = walk.generate(0)
    transformed = recorte.prepare_waypoints(wall, spec, shifted, passages).generate(0)
    np.testing.assert_allclose(walk.waypoints_xyz[[0, -1]], passages[0].xyz - spec["source_origin_xyz"])
    assert np.array_equal(first.data, walk.generate(0).data)
    assert not np.array_equal(first.data, walk.generate(1).data)
    assert np.array_equal(transformed.data, first.data[4:24, 5:25, :])
    assert first.data.any()
    assert not np.any(first.data & (original.cut_distance(spec["sections"]) < -1e-8))
    assert transformed.metadata["scene_parameters"] == {"weight": 1, "k": 30, "spacer": 5, "radius": 7}


def test_tenta_sentido_inverso_sem_trocar_a_ordem_dos_waypoints(monkeypatch):
    spec, passages, wall = gallery()
    frame = recorte.CropFrame.from_spec(spec)

    def walk(_, path, *args, **kwargs):
        if path.xyz[0, 1] < path.xyz[-1, 1]:
            return Walk(path.xyz[:1], "longe_do_grafo")
        middle = path.at(path.stations[-1] / 2) + [0.2, 0., 0.]
        return Walk(np.vstack((path.xyz[0], middle, path.xyz[-1])), COMPLETE)

    monkeypatch.setattr(recorte, "walk_route", walk)
    result = recorte.prepare_waypoints(wall, spec, frame, passages)
    assert result.statuses == ("longe_do_grafo", COMPLETE)
    assert np.all(np.diff(result.waypoints_xyz[:, 1]) > 0)
    assert result.waypoints_xyz[:, 0].max() > 11.


def test_recusa_grafo_deslocado_e_trajetoria_incompleta(monkeypatch):
    spec, passages, wall = gallery()
    frame = recorte.CropFrame.from_spec(spec)
    spec["source_origin_xyz"] = [3., 2., 1.]
    with pytest.raises(ValueError, match="registrado"):
        recorte.prepare_waypoints(wall, spec, frame, passages)
    spec["source_origin_xyz"] = [1., 2., 3.]
    monkeypatch.setattr(recorte, "walk_route", lambda *a, **k: Walk(np.empty((0, 3)), "fora_da_nuvem"))
    with pytest.raises(ValueError, match="incompleta"):
        recorte.prepare_waypoints(wall, spec, frame, passages)
