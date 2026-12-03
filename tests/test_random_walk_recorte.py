import json

import numpy as np
import pytest

from cavegen.benchmark.reconstruction import guide_record

from cavegen.datastream.centreline import passages_from_graph
from cavegen.datastream.centreline_walk import COMPLETE, Walk
from cavegen.generators.random_walk import recorte
from cavegen.generators.random_walk.voxelizacao import escavar_caminhos
from cavegen.training.reference_data import voxel_hash

# Hashes do RW de raio constante na galeria sintética, gerados antes do raio por seção.
CONSTANT_HASHES = {
    0: "7737c1892486fe7dfac4ab6e846bd2a8eafaf4b674fdf1a4a0fa62c0e1c1d967",
    1: "1f47e8890dde6c8ffcd967f436bf69c4718187c217077b6c49890957a5242185",
}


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
    walk = recorte.prepare_waypoints(wall, spec, original, passages, "constante")
    first = walk.generate(0)
    transformed = recorte.prepare_waypoints(wall, spec, shifted, passages, "constante").generate(0)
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


def cylinder(radius_m=1.2):
    """Galeria cilíndrica em Y com eixo no centro da grade e parede de um voxel."""
    size = 0.16
    shape = (40, 30, 40)
    spec = {
        "units": "m", "origin_xyz": [10., 20., 30.], "source_origin_xyz": [1., 2., 3.],
        "voxel_size": size, "shape_zyx": list(shape), "branch": "passagem_001",
        "proposal": {"cut_stations": [0., 3.]},
        "sections": [{"point_xyz": [13.28, y, 33.28], "inward_normal_xyz": [0., sign, 0.]}
                     for y, sign in [(20.8, 1.), (23.8, -1.)]],
    }
    nodes = np.array([section["point_xyz"] for section in spec["sections"]])
    passages = passages_from_graph(nodes + spec["source_origin_xyz"], np.array([[0, 1]]))
    z, _, x = np.indices(shape)
    distance = np.hypot(x - 20, z - 20) * size
    wall = np.abs(distance - radius_m) <= size / 2
    return spec, passages, wall, distance < radius_m - size / 2


def test_constante_mantem_os_volumes_anteriores(monkeypatch):
    spec, passages, wall = gallery()
    monkeypatch.setattr(recorte, "walk_route", lambda _, path, *a, **k: Walk(path.xyz, COMPLETE))
    walk = recorte.prepare_waypoints(wall, spec, recorte.CropFrame.from_spec(spec), passages,
                                     "constante")
    assert walk.radii_m is None
    for seed, digest in CONSTANT_HASHES.items():
        assert voxel_hash(walk.generate(seed).data) == digest


def test_raio_por_ponto_constante_repete_o_escalar_e_afunila_entre_pontas():
    rng = np.random.default_rng(3)
    points = rng.uniform(4, 28, (40, 3))
    starts = np.array([0, 15, 40])
    scalar = escavar_caminhos(points, starts, (32, 32, 32), 2.5)
    assert np.array_equal(scalar, escavar_caminhos(points, starts, (32, 32, 32), np.full(40, 2.5)))

    ends = np.array([[10., 10., 4.], [10., 10., 24.]])
    tube = escavar_caminhos(ends, np.array([0, 2]), (20, 20, 30), np.array([1.5, 4.5]))
    widths = tube[:, 10, :].sum(axis=0)
    assert widths[4] == 3 and widths[24] == 9 and widths[14] == 7
    with pytest.raises(ValueError, match="por ponto"):
        escavar_caminhos(ends, np.array([0, 2]), (20, 20, 30), np.array([1.5]))


@pytest.mark.parametrize("rule", ["mediana_secao", "area_equivalente"])
def test_cilindro_de_raio_r_gera_tubo_de_raio_r(monkeypatch, rule):
    radius = 1.2
    spec, passages, wall, interior = cylinder(radius)
    monkeypatch.setattr(recorte, "walk_route", lambda _, path, *a, **k: Walk(path.xyz, COMPLETE))
    frame = recorte.CropFrame.from_spec(spec)
    walk = recorte.prepare_waypoints(wall, spec, frame, passages, rule)
    # A parede tem um voxel de espessura: o raio fica dentro de um voxel de R, sem alcançá-la.
    assert np.all((walk.radii_m > radius - 0.16) & (walk.radii_m < radius))

    # Sem a caminhada, o tubo ao longo do eixo reproduz a seção do cilindro.
    axis = np.column_stack((np.full(2, 20.), [5., 24.], np.full(2, 20.)))
    tube = escavar_caminhos(axis, np.array([0, 2]), frame.shape_zyx,
                            np.full(2, walk.radii_m.mean() / 0.16))
    middle = np.s_[:, 15, :]
    assert np.sqrt(tube[middle].sum() / np.pi) * 0.16 == pytest.approx(radius, abs=0.16)
    assert not (tube & wall).any()

    record = json.loads(json.dumps(guide_record("recorte", {}, walk)))
    assert record["radius_rule"] == rule and record["radii_m"] == walk.radii_m.tolist()
    assert len(record["curve_xyz"]) == len(record["radii_m"])

    volume = walk.generate(0)
    assert volume.metadata["radius_rule"] == rule
    assert volume.metadata["radii_m"] == walk.radii_m.tolist()
    assert len(volume.metadata["curve_xyz"]) == len(walk.radii_m)
    air = volume.data[:, 8:22, :]
    ratio = air.sum() / interior[:, 8:22, :].sum()
    assert 0.6 < ratio < 1.4


def test_rejeita_regra_de_raio_desconhecida():
    spec, passages, wall = gallery()
    with pytest.raises(ValueError, match="Regra"):
        recorte.prepare_waypoints(wall, spec, recorte.CropFrame.from_spec(spec), passages, "maximo")
