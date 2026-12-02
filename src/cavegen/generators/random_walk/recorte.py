"""Gera um volume por recorte com waypoints automáticos na linha central."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from cavegen.core.seed import numpy_rng
from cavegen.core.volume import Volume3D
from cavegen.datastream.centreline import Passage, passages_from_graph, read_graph
from cavegen.datastream.centreline_walk import COMPLETE, WalkSettings, reverse, walk_route
from cavegen.datastream.surface_io import load_surface_npz
from cavegen.datastream.voxel_io import save_volume_npz
from cavegen.generators.random_walk.caminhada import gerar_caminhos
from cavegen.generators.random_walk.cena import Grafo
from cavegen.generators.random_walk.voxelizacao import escavar_caminhos

ROOT = Path(__file__).resolve().parents[4]
SURVEYS = ROOT / "configs/experiments/holdout_carste_centreline.json"
SCENE_PARAMETERS = {"weight": 1.0, "k": 30.0, "spacer": 5.0, "radius": 7.0}
SCENE_UNITS_PER_VOXEL = 2.0
WAYPOINT_SPACERS = 3


@dataclass(frozen=True)
class CropFrame:
    """Grade de destino no sistema de coordenadas local do recorte (XYZ em metros)."""

    origin_xyz: np.ndarray
    shape_zyx: tuple[int, int, int]
    voxel_size: float

    @classmethod
    def from_spec(cls, spec: dict, window: dict | None = None) -> CropFrame:
        origin = np.array(spec["origin_xyz"], dtype=float)
        shape = tuple(spec["shape_zyx"])
        size = float(spec["voxel_size"])
        if spec["units"] != "m" or not np.isfinite(size) or size <= 0:
            raise ValueError("O recorte precisa de escala física em metros.")
        if window is not None:
            if tuple(window["native_shape_zyx"]) != shape:
                raise ValueError("A janela não corresponde à grade nativa do recorte.")
            offset = np.subtract(window["source_start_zyx"], window["target_start_zyx"])
            origin += offset[::-1] * size
            shape = (window["resolution"],) * 3
        return cls(origin, shape, size)

    def cut_distance(self, sections: list[dict]) -> np.ndarray:
        """Menor distância assinada às duas seções, positiva no interior do recorte."""
        z, y, x = np.ogrid[tuple(slice(n) for n in self.shape_zyx)]
        xyz = (x, y, z)
        distances = []
        for section in sections:
            point = np.asarray(section["point_xyz"], dtype=float)
            normal = np.asarray(section["inward_normal_xyz"], dtype=float)
            normal = normal / np.linalg.norm(normal)
            distances.append(sum((self.origin_xyz[i] + (axis + 0.5) * self.voxel_size
                                  - point[i]) * normal[i] for i, axis in enumerate(xyz)))
        if len(distances) != 2:
            raise ValueError("Esperado recorte de galeria com duas seções.")
        return np.minimum(*distances)


@dataclass(frozen=True)
class WaypointWalk:
    frame: CropFrame
    waypoints_xyz: np.ndarray
    inside: np.ndarray
    guide_m: float
    statuses: tuple[str, ...]
    endpoint_gap_m: float

    def generate(self, seed: int) -> Volume3D:
        frame = self.frame
        # No espaço de Oliveira e Freitas, Y é a vertical. Conserva a escala nos três eixos.
        metres_per_unit = frame.voxel_size / SCENE_UNITS_PER_VOXEL
        positions = (self.waypoints_xyz - frame.origin_xyz)[:, [0, 2, 1]] / metres_per_unit
        names = [f"waypoint_{i}" for i in range(len(positions))]
        indices = np.arange(len(positions))
        graph = Grafo("recorte", names, positions, np.column_stack((indices[:-1], indices[1:])),
                      SCENE_PARAMETERS)
        points, starts = gerar_caminhos(graph, numpy_rng(seed))
        # Unity XYZ -> mundo ZYX, com os centros dos voxels em índice inteiro.
        grid_points = points[:, [1, 2, 0]] / SCENE_UNITS_PER_VOXEL - 0.5
        radius = SCENE_PARAMETERS["radius"] / SCENE_UNITS_PER_VOXEL
        air = escavar_caminhos(grid_points, starts, frame.shape_zyx, radius) & self.inside
        return Volume3D(air, metadata={
            "algorithm": "rw_linha_central", "seed": int(seed), "axis_order": "ZYX",
            "semantic": "true_means_cave_air", "origin_xyz": frame.origin_xyz.tolist(),
            "voxel_size": frame.voxel_size, "waypoints_xyz": self.waypoints_xyz.tolist(),
            "scene_parameters": dict(SCENE_PARAMETERS), "metres_per_scene_unit": metres_per_unit,
            "guide_m": self.guide_m, "guide_statuses": list(self.statuses),
            "endpoint_gap_m": self.endpoint_gap_m,
        })


def guide_path(spec: dict, surveys: Path = SURVEYS) -> Path:
    """Resolve o levantamento pela chave estável, inclusive após mover os dados de máquina."""
    entries = json.loads(surveys.read_text(encoding="utf-8"))["surveys"]
    matches = [item for item in entries if (item["cave"], item["survey"]) ==
               (spec["cave"], spec["survey"])]
    if len(matches) != 1:
        raise ValueError(f"Esperado um grafo para {spec['cave']} / {spec['survey']}.")
    return ROOT / matches[0]["centreline"]


def prepare_waypoints(wall: np.ndarray, spec: dict, frame: CropFrame,
                      passages: list[Passage]) -> WaypointWalk:
    """Refina o ramo com a parede medida e amostra a trajetória entre as duas seções."""
    native = CropFrame.from_spec(spec)
    if wall.dtype != bool or wall.shape != native.shape_zyx or not wall.any():
        raise ValueError("Esperada a parede observada na grade nativa do recorte.")

    branch = int(spec["branch"].removeprefix("passagem_")) - 1
    if not 0 <= branch < len(passages):
        raise ValueError(f"Ramo fora do grafo guia: {spec['branch']}.")
    line = passages[branch]
    begin, end = spec["proposal"]["cut_stations"]
    size = frame.voxel_size
    if not 0 <= begin < end <= line.stations[-1]:
        raise ValueError("Estações do recorte fora do ramo guia.")
    stations = np.r_[begin, line.stations[(line.stations > begin) & (line.stations < end)], end]
    xyz = line.at(stations) - spec["source_origin_xyz"]
    cuts = [section["point_xyz"] for section in spec["sections"]]
    if np.any(np.linalg.norm(xyz[[0, -1]] - cuts, axis=1) > size):
        raise ValueError("O grafo guia não está registrado com as seções do recorte.")
    route = Passage(xyz, stations - begin, (False, False))

    points = native.origin_xyz + (np.argwhere(wall)[:, ::-1] + 0.5) * size
    tree = cKDTree(points)
    settings = WalkSettings(step=size)
    statuses = []
    for backwards, candidate in enumerate((route, reverse(route))):
        walk = walk_route(points, candidate, settings, tree=tree)
        statuses.append(walk.status)
        if walk.status == COMPLETE and len(walk.xyz) >= 2:
            break
    else:
        raise ValueError(f"Caminhada da linha central incompleta: {', '.join(statuses)}.")

    # Fecha no ponto da seção, mantendo a ordem do ramo mesmo ao caminhar em sentido inverso.
    gap = float(np.linalg.norm(walk.xyz[-1] - candidate.xyz[-1]))
    curve = np.vstack((walk.xyz, candidate.xyz[-1])) if gap > 1e-9 else walk.xyz
    if backwards:
        curve = curve[::-1]
    along = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(curve, axis=0), axis=1))]
    spacing = WAYPOINT_SPACERS * SCENE_PARAMETERS["spacer"] * size / SCENE_UNITS_PER_VOXEL
    waypoint_stations = np.linspace(0.0, along[-1], int(np.ceil(along[-1] / spacing)) + 1)
    waypoints = np.stack([np.interp(waypoint_stations, along, axis) for axis in curve.T], axis=1)
    inside = frame.cut_distance(spec["sections"]) >= -1e-8
    return WaypointWalk(frame, waypoints, inside, float(along[-1]), tuple(statuses), gap)


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--surface", type=Path, required=True, help="surface.npz do recorte")
    parser.add_argument("--centreline", type=Path, help="Grafo que orientou o planejamento")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    wall, metadata = load_surface_npz(args.surface)
    spec = metadata["config"]
    source = args.centreline or guide_path(spec)
    frame = CropFrame.from_spec(spec)
    walk = prepare_waypoints(wall, spec, frame, passages_from_graph(*read_graph(source)))
    volume = walk.generate(args.seed)
    volume.metadata.update(crop=spec["crop_id"], survey=spec["survey"], cave=spec["cave"])
    save_volume_npz(volume, args.output)
    print(f"{args.output}: {len(walk.waypoints_xyz)} waypoints, {volume.data.sum()} voxels de ar")


if __name__ == "__main__":
    main()
