import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from cavegen.datastream.centreline import passages_from_graph
from cavegen.datastream.centreline_refinement import refine_centreline
from cavegen.datastream.centreline_walk import (
    WalkSettings, longest_outward, main_pair, walk_junction, walk_route,
)
from cavegen.datastream.centreline_walk_trial import gather_junction

SIDE_ORIGIN = np.array([8.0, 0.0, 0.0])
SIDE_AXIS = np.array([0.0, 0.6, 0.8])


def _tube(start, axis, length, radius, spacing=0.08):
    axis = axis / np.linalg.norm(axis)
    u = np.cross(axis, [1.0, 0, 0] if abs(axis[0]) < 0.9 else [0, 1.0, 0])
    u /= np.linalg.norm(u)
    v = np.cross(axis, u)
    along = np.arange(0, length, spacing)
    angle = np.arange(0, 2 * np.pi, spacing / radius)
    a, t = np.meshgrid(along, angle, indexing="ij")
    ring = np.cos(t)[..., None] * u + np.sin(t)[..., None] * v
    return (start + a[..., None] * axis + radius * ring).reshape(-1, 3)


def _side_distance(xyz):
    relative = xyz - SIDE_ORIGIN
    along = relative @ SIDE_AXIS
    return np.linalg.norm(relative - along[:, None] * SIDE_AXIS, axis=1), along


def _cave():
    """Monta a superfície de uma galeria reta com raio de 1 m e um ramo mais estreito a partir de x = 8
    m.
    """
    main = _tube(np.zeros(3), np.array([1.0, 0, 0]), 16, 1.0)
    side = _tube(SIDE_ORIGIN, SIDE_AXIS, 5, 0.6)
    distance, along = _side_distance(main)
    main = main[~((distance < 0.6) & (along > 0))]
    side = side[np.hypot(side[:, 1], side[:, 2]) >= 1.0]
    return np.vstack((main, side))


def _guide():
    """Simula o efeito da contração deslocando o nó da junção 0,78 m na direção do ramo."""
    joint = [8.0, 0.5, 0.6]
    nodes = np.array([[1.0, 0, 0], [4.0, 0, 0], joint, [12.0, 0, 0], [15.0, 0, 0],
                      [8.0, 1.8, 2.4], [8.0, 3.0, 4.0]])
    edges = np.array([[0, 1], [1, 2], [2, 3], [3, 4], [2, 5], [5, 6]])
    return nodes, edges, np.array(joint)


def _graph():
    nodes, edges, joint = _guide()
    return passages_from_graph(nodes, edges), joint


class CentrelineWalkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.points = _cave()
        cls.passages, cls.joint = _graph()
        cls.result = walk_junction(cls.points, cls.passages, cls.joint, WalkSettings(), reach=6.5)

    def test_main_route_stays_centred_instead_of_following_the_displaced_node(self):
        # A contagem simples em setores de 30° se afastava da parede, mas desviava cerca de 0,5 m do eixo.
        main = self.result["principal"]
        self.assertEqual(main.status, "fim_da_rota")
        self.assertLess(np.hypot(main.xyz[:, 1], main.xyz[:, 2]).max(), 0.3)

    def test_main_route_is_not_pulled_into_the_side_branch(self):
        self.assertLess(self.result["principal"].xyz[:, 2].max(), 0.3)
        self.assertEqual(len(self.result["principal"].checkpoints), 1)

    def test_second_pass_walks_inside_the_side_branch_from_the_checkpoint(self):
        (branch,) = self.result["ramos"].values()
        self.assertEqual(branch.status, "fim_da_rota")
        np.testing.assert_allclose(branch.xyz[0], self.result["principal"].checkpoints[0]["xyz"])
        distance, along = _side_distance(branch.xyz)
        self.assertGreater(along[-1], 4.0)
        self.assertLess(distance[along > 0.8].max(), 0.3)

    def test_kernel_grows_in_a_gallery_wider_than_its_radius(self):
        points = _tube(np.zeros(3), np.array([1.0, 0, 0]), 12, 2.0, spacing=0.12)
        nodes = np.array([[1.0, 0, 0], [6.0, 0, 0], [11.0, 0, 0]])
        (route,) = passages_from_graph(nodes, np.array([[0, 1], [1, 2]]))
        walk = walk_route(points, route, WalkSettings(kernel_radius=1.0))
        self.assertEqual(walk.status, "fim_da_rota")
        self.assertGreater(walk.kernel_radii.max(), 1.0)
        self.assertLess(np.hypot(walk.xyz[:, 1], walk.xyz[:, 2]).max(), 0.5)

    def test_walker_far_from_the_graph_is_reported_instead_of_accepted(self):
        points = _tube(np.zeros(3), np.array([1.0, 0, 0]), 12, 1.0)
        nodes = np.array([[1.0, 2.6, 0], [6.0, 2.6, 0], [11.0, 2.6, 0]])
        (route,) = passages_from_graph(nodes, np.array([[0, 1], [1, 2]]))
        walk = walk_route(points, route, WalkSettings(), start=[1.0, 0, 0])
        self.assertEqual(walk.status, "longe_do_grafo")
        self.assertEqual(len(walk.xyz), 1)

    def test_stochastic_walk_is_reproducible_by_seed(self):
        settings = WalkSettings(temperature=0.05, seed=3)
        first = walk_junction(self.points, self.passages, self.joint, settings, reach=6.5)
        second = walk_junction(self.points, self.passages, self.joint, settings, reach=6.5)
        np.testing.assert_array_equal(first["principal"].xyz, second["principal"].xyz)

    def test_longest_outward_measures_each_branch_through_the_graph(self):
        lengths = sorted(longest_outward(self.passages, self.joint).values())
        gallery = np.linalg.norm(self.joint - [4.0, 0, 0]) + 3.0
        branch = np.linalg.norm(self.joint - [8.0, 1.8, 2.4]) + 2.0
        np.testing.assert_allclose(lengths, [branch, gallery, gallery])

    def test_main_pair_uses_length_and_breaks_ties_by_collinearity(self):
        x, y = np.array([1.0, 0, 0]), np.array([0, 1.0, 0])
        self.assertEqual(main_pair({0: 30.0, 1: 5.0, 2: 20.0}, {0: x, 1: -x, 2: y}), (0, 2))
        self.assertEqual(main_pair({0: 10.0, 1: 10.0, 2: 10.0}, {0: x, 1: y, 2: -x}), (0, 2))

    def test_invalid_kernel_bounds_are_rejected(self):
        with self.assertRaises(ValueError):
            WalkSettings(kernel_radius=2.0, kernel_max_radius=1.0)
        with self.assertRaises(ValueError):
            WalkSettings(max_turn=95)

    def test_refinement_preserves_branch_ids_and_joins_all_branches_at_the_walk(self):
        nodes, edges, joint = _guide()
        xyz, links, station_maps, report = refine_centreline(
            [self.points], nodes, edges, .16, WalkSettings(),
        )
        refined = passages_from_graph(xyz, links)
        self.assertEqual(report["refined_branches"], [1, 2, 3])
        self.assertEqual([line.junctions for line in refined], [line.junctions for line in self.passages])
        self.assertEqual(len(links), len(xyz) - 1)
        junctions = [line.xyz[0 if line.junctions[0] else -1] for line in refined]
        np.testing.assert_array_equal(junctions[0], junctions[1])
        np.testing.assert_array_equal(junctions[0], junctions[2])
        self.assertLess(np.linalg.norm(junctions[0][1:]), np.linalg.norm(joint[1:]))
        for original, adjusted, (before, after) in zip(self.passages, refined, station_maps):
            np.testing.assert_allclose([before[-1], after[-1]],
                                       [original.stations[-1], adjusted.stations[-1]])


class GatherJunctionTests(unittest.TestCase):
    def test_keeps_the_box_around_the_node_in_the_graph_frame(self):
        origin = np.array([1000.0, 2000.0, 300.0])
        node = origin + [5.0, 0, 0]
        cloud = np.array([node + [0.5, 0, 0], node + [0, -0.8, 0.3], node + [2.0, 0, 0],
                          origin, node + [0, 0, -0.95]])
        with TemporaryDirectory() as folder:
            folder = Path(folder)
            source = folder / "nuvem.xyz"
            source.write_text("\n".join(" ".join(map(str, p)) for p in cloud) + "\n")
            graph = folder / "grafo.npz"
            np.savez(graph, nodes_xyz=np.array([origin, node, node + [3.0, 0, 0]]),
                     edges=np.array([[0, 1], [1, 2]]))
            # Com voxels de 0,01 m, a soma de 50, 32 e 8 voxels alcança 0,9 m ao redor do nó.
            points_path, meta_path = gather_junction("juncao_x", source, node, root=folder,
                                                     graph=graph, size=0.01)
            points = np.load(points_path)
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            with self.assertRaises(FileExistsError):
                gather_junction("juncao_x", source, node, root=folder, graph=graph, size=0.01)
        # O leitor XYZ usa float32 antes da translação, com precisão de cerca de 10⁻⁴ m nessa escala.
        np.testing.assert_allclose(points, cloud[:2] - origin, atol=1e-3)
        np.testing.assert_allclose(meta["no_local"], [5.0, 0, 0])
        np.testing.assert_allclose(meta["origem_xyz"], origin)
        self.assertAlmostEqual(meta["alcance_m"], 0.9)


if __name__ == "__main__":
    unittest.main()
