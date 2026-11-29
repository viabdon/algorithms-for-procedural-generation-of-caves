"""Walk a centreline through the point cloud, using the existing graph only as a map.

Proposal and rules: docs/auditoria/gan/proposta-linha-central-random-walk.md.
The walker counts cloud points per sector of a kernel to stay away from the
walls, follows the graph tangent, avoids side branches near known junctions
and, in a second pass, walks each pending branch from its checkpoint.
"""

from dataclasses import asdict, dataclass, field

import numpy as np
from scipy.spatial import cKDTree

from cavegen.core.seed import numpy_rng
from cavegen.datastream.centreline import Passage
from cavegen.datastream.centreline_recentering import _section_centres

METHOD = "random_walk_guiado_por_grafo"


@dataclass(frozen=True)
class WalkSettings:
    step: float = 0.16
    kernel_radius: float = 1.0
    kernel_max_radius: float = 3.0
    kernel_growth: float = 1.5
    sector_angle: float = 60.0
    candidates: int = 96
    max_turn: float = 30.0
    guide_lookahead: float = 1.0
    wall_min_points: int = 30
    min_clearance: float = 0.10
    proximity_falloff: float = 1.0
    guide_weight: float = 1.0
    inertia_weight: float = 1.0
    reverse_weight: float = 4.0
    wall_weight: float = 2.0
    branch_weight: float = 1.0
    branch_radius: float = 2.5
    branch_probe: float = 2.0
    visited_weight: float = 2.0
    temperature: float = 0.0
    seed: int = 0
    max_steps_factor: float = 3.0
    max_graph_distance: float = 2.0

    def __post_init__(self):
        for key in ("step", "kernel_radius", "kernel_max_radius", "kernel_growth",
                    "guide_lookahead", "branch_radius", "branch_probe",
                    "max_steps_factor", "max_graph_distance"):
            value = getattr(self, key)
            if type(value) not in (int, float) or not np.isfinite(value) or value <= 0:
                raise ValueError(f"{key} deve ser positivo e finito.")
        for key in ("min_clearance", "proximity_falloff", "guide_weight", "inertia_weight",
                    "reverse_weight", "wall_weight", "branch_weight", "visited_weight",
                    "temperature"):
            value = getattr(self, key)
            if type(value) not in (int, float) or not np.isfinite(value) or value < 0:
                raise ValueError(f"{key} deve ser finito e não negativo.")
        for key in ("sector_angle", "max_turn"):
            value = getattr(self, key)
            if type(value) not in (int, float) or not 0 < value < 90:
                raise ValueError(f"{key} deve ficar entre 0 e 90 graus.")
        if self.kernel_max_radius < self.kernel_radius or self.kernel_growth <= 1:
            raise ValueError("kernel_max_radius deve ser ≥ kernel_radius e kernel_growth > 1.")
        for key, minimum in (("candidates", 8), ("wall_min_points", 1), ("seed", 0)):
            value = getattr(self, key)
            if type(value) is not int or value < minimum:
                raise ValueError(f"{key} deve ser um inteiro ≥ {minimum}.")


@dataclass
class Walk:
    xyz: np.ndarray
    status: str
    checkpoints: list = field(default_factory=list)
    kernel_radii: np.ndarray = field(default_factory=lambda: np.empty(0))


def _unit(vector):
    norm = np.linalg.norm(vector, axis=-1, keepdims=True)
    return vector / np.where(norm > 0, norm, 1)


def _cap(count, angle):
    """Fibonacci directions on a spherical cap around +Z."""
    i = np.arange(count) + 0.5
    z = 1 - (1 - np.cos(np.radians(angle))) * i / count
    r = np.sqrt(np.clip(1 - z**2, 0, None))
    phi = np.pi * (1 + 5**0.5) * i
    return np.column_stack((r * np.cos(phi), r * np.sin(phi), z))


def _rotation_to(direction):
    """Rotation that maps +Z onto `direction`."""
    z = _unit(np.asarray(direction, dtype=float))
    helper = np.array([1.0, 0, 0]) if abs(z[0]) < 0.9 else np.array([0, 1.0, 0])
    x = _unit(np.cross(helper, z))
    return np.column_stack((x, np.cross(z, x), z))


def reverse(passage: Passage) -> Passage:
    xyz = passage.xyz[::-1].copy()
    return Passage(xyz, passage.stations[-1] - passage.stations[::-1], passage.junctions[::-1])


def clip(passage: Passage, length: float) -> Passage:
    end = min(length, passage.stations[-1])
    stations = np.r_[passage.stations[passage.stations < end], end]
    return Passage(passage.at(stations), stations, (passage.junctions[0], False))


def join(first: Passage, second: Passage) -> Passage:
    """Concatenate two passages that share first.xyz[-1] == second.xyz[0]."""
    xyz = np.vstack((first.xyz, second.xyz[1:]))
    stations = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(xyz, axis=0), axis=1))]
    return Passage(xyz, stations, (first.junctions[0], second.junctions[1]))


def direction_from(passage: Passage, probe: float) -> np.ndarray:
    """Mean outward direction of the first metres, since the graph drifts at the node."""
    return _unit(passage.at(min(probe, passage.stations[-1])) - passage.xyz[0])


class _Route:
    def __init__(self, passage: Passage, spacing=0.05):
        self.passage = passage
        self.length = passage.stations[-1]
        self.stations = np.r_[np.arange(0, self.length, spacing), self.length]
        self.samples = passage.at(self.stations)

    def project(self, xyz, previous):
        window = (self.stations >= previous - 1.0) & (self.stations <= previous + 2.0)
        index = np.flatnonzero(window)
        nearest = index[np.argmin(np.linalg.norm(self.samples[index] - xyz, axis=1))]
        return self.stations[nearest]

    def tangent(self, station, lookahead):
        ahead = self.passage.at(min(station + lookahead, self.length))
        behind = self.passage.at(max(station - lookahead, 0.0))
        return _unit(ahead - behind)


def _sector_share(relative, directions, cos_sector, floor, radius, falloff):
    """Share of (proximity-weighted) points per sector, 1 for the most crowded one."""
    if not len(relative):
        return np.zeros(len(directions))
    distance = np.linalg.norm(relative, axis=1)
    weights = np.clip(1 - distance / radius, 0, 1) ** falloff
    unit = relative / np.maximum(distance, 1e-9)[:, None]
    counts = (unit @ directions.T >= cos_sector).T @ weights
    return counts / max(counts.max(), floor * weights.mean())


def walk_route(points, route: Passage, settings: WalkSettings, *, tree=None, start=None,
               heading=None, side_branches=(), visited=None) -> Walk:
    """Walk from `start` (or the route start) until the projection reaches the route end."""
    tree = cKDTree(points) if tree is None else tree
    guide = _Route(route)
    rng = numpy_rng(settings.seed)
    cap = _cap(settings.candidates, settings.max_turn)
    cos_sector = np.cos(np.radians(settings.sector_angle))
    visited_tree = cKDTree(visited) if visited is not None and len(visited) else None
    position = route.xyz[0].copy() if start is None else np.asarray(start, dtype=float)
    station = 0.0
    heading = guide.tangent(0.0, settings.guide_lookahead) if heading is None else _unit(heading)
    closest = {i: (np.inf, None) for i in range(len(side_branches))}
    path = [position.copy()]
    radii = []
    empty = 0
    limit = int(np.ceil(settings.max_steps_factor * guide.length / settings.step)) + 1
    status = "limite_de_passos"
    for _ in range(limit):
        station = guide.project(position, station)
        if station >= guide.length - settings.step / 2:
            status = "fim_da_rota"
            break
        # The graph is displaced, but not by metres: farther than that, the walker left the cave.
        if np.linalg.norm(position - route.at(station)) > settings.max_graph_distance:
            status = "longe_do_grafo"
            break
        tangent = guide.tangent(station, settings.guide_lookahead)
        directions = cap @ _rotation_to(heading).T
        radius = settings.kernel_radius
        nearby = tree.query_ball_point(position, radius)
        # Wide galleries: grow the kernel until it sees the walls again.
        while len(nearby) < settings.wall_min_points and radius < settings.kernel_max_radius:
            radius = min(radius * settings.kernel_growth, settings.kernel_max_radius)
            nearby = tree.query_ball_point(position, radius)
        radii.append(radius)
        empty = empty + 1 if len(nearby) < settings.wall_min_points else 0
        if empty >= 5:
            status = "fora_da_nuvem"
            break
        walls = _sector_share(points[nearby] - position, directions, cos_sector,
                              settings.wall_min_points, radius, settings.proximity_falloff)
        score = (settings.guide_weight * directions @ tangent
                 + settings.inertia_weight * directions @ heading
                 - settings.reverse_weight * np.clip(-(directions @ tangent), 0, None)
                 - settings.wall_weight * walls)
        for i, (node, branch) in enumerate(side_branches):
            distance = np.linalg.norm(position - node)
            if distance < closest[i][0]:
                closest[i] = (distance, position.copy())
            if distance < settings.branch_radius:
                fade = 1 - distance / settings.branch_radius
                score -= settings.branch_weight * fade * np.clip(directions @ branch, 0, None)
        if visited_tree is not None:
            seen = visited_tree.query_ball_point(position, radius)
            if seen:
                score -= settings.visited_weight * _sector_share(
                    visited[seen] - position, directions, cos_sector, 1, radius, 0)
        if settings.min_clearance > 0:
            # Hard rule: a step may not end against the wall. Isolated noise points can
            # block every candidate; then keep the one with the largest clearance.
            clearance, _ = tree.query(position + settings.step * directions)
            blocked = clearance < settings.min_clearance
            if blocked.all():
                score = clearance
            else:
                score = np.where(blocked, -np.inf, score)
        if settings.temperature > 0:
            weights = np.exp((score - score.max()) / settings.temperature)
            choice = rng.choice(len(directions), p=weights / weights.sum())
        else:
            choice = int(np.argmax(score))
        heading = directions[choice]
        position = position + settings.step * heading
        path.append(position.copy())
    checkpoints = [
        {"lateral": i, "no_xyz": np.asarray(side_branches[i][0]).tolist(), "xyz": xyz.tolist(),
         "distancia_ao_no_m": float(d)}
        for i, (d, xyz) in closest.items() if xyz is not None
    ]
    return Walk(np.array(path), status, checkpoints, np.array(radii))


def _centred_start(route: Passage, station, points, tree, size):
    """Start from the measured centre of the first section, when the slice closes."""
    anchor, candidates = _section_centres(route, station, points, tree, size)
    if anchor is not None:
        return anchor.xyz, "ancora_da_secao"
    if candidates:
        region = [c for c in candidates if c.region == candidates[0].region]
        return max(region, key=lambda c: c.clearance).xyz, "centro_da_secao"
    return route.at(station), "eixo_original"


def longest_outward(passages, joint):
    """Longest graph path leaving `joint` through each incident passage (the graph is a tree)."""
    ends = {}
    for index, line in enumerate(passages):
        a, b, length = tuple(line.xyz[0]), tuple(line.xyz[-1]), line.stations[-1]
        ends.setdefault(a, []).append((index, b, length))
        ends.setdefault(b, []).append((index, a, length))

    def beyond(node, via):
        return max((length + beyond(other, index) for index, other, length in ends[node]
                    if index != via), default=0.0)

    return {index: float(length + beyond(other, index))
            for index, other, length in ends.get(tuple(np.asarray(joint, dtype=float)), [])}


def main_pair(lengths, directions, tolerance=0.05):
    """Pair with the longest path through the node; near ties go to the most collinear pair."""
    pairs = [(a, b) for a in lengths for b in lengths if a < b]
    best = max(lengths[a] + lengths[b] for a, b in pairs)
    close = [(a, b) for a, b in pairs if lengths[a] + lengths[b] >= (1 - tolerance) * best]
    return min(close, key=lambda pair: float(directions[pair[0]] @ directions[pair[1]]))


def walk_junction(points, passages, joint, settings: WalkSettings, *, reach=12.0, size=0.16):
    """First pass along the longest path through the node, second pass on the other branches."""
    joint = np.asarray(joint, dtype=float)
    local = {}
    for index, line in enumerate(passages):
        if np.allclose(line.xyz[0], joint):
            local[index] = clip(line, reach)
        elif np.allclose(line.xyz[-1], joint):
            local[index] = clip(reverse(line), reach)
    if len(local) < 3:
        raise ValueError("O nó informado não é uma junção do grafo.")
    directions = {i: direction_from(line, settings.branch_probe) for i, line in local.items()}
    lengths = longest_outward(passages, joint)
    first, second = main_pair(lengths, directions)
    route = join(reverse(local[first]), local[second])
    side = [i for i in local if i not in (first, second)]
    tree = cKDTree(points)
    start, start_rule = _centred_start(route, settings.step, points, tree, size)
    main = walk_route(points, route, settings, tree=tree, start=start,
                      side_branches=[(joint, directions[i]) for i in side])
    branches, visited = {}, main.xyz
    for checkpoint in main.checkpoints:
        i = side[checkpoint["lateral"]]
        checkpoint["ramo"] = i
        branch = walk_route(points, local[i], settings, tree=tree, start=checkpoint["xyz"],
                            heading=directions[i], visited=visited)
        branches[i] = branch
        visited = np.vstack((visited, branch.xyz))
    return {
        "metodo": METHOD,
        "parametros": asdict(settings),
        "alcance_m": reach,
        "voxel_m": size,
        "rota_principal": [first, second],
        "regra_rota_principal": "maior_caminho_no_grafo_empate_5pct_par_mais_colinear",
        "maior_caminho_por_ramo_m": lengths,
        "inicio": start_rule,
        "ramos_locais": local,
        "principal": main,
        "ramos": branches,
    }
