"""Fit the guided Random Walk to a whole graph while preserving its passage IDs."""

from collections import defaultdict
from collections.abc import Callable, Iterable
from dataclasses import asdict

import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

from cavegen.datastream.centreline import Passage, passage_paths, passages_from_graph
from cavegen.datastream.centreline_walk import (
    METHOD, WalkSettings, _centred_start, walk_junction, walk_route,
)
from cavegen.tools.centreline import first_point_per_cell


JUNCTION_REACH = 12.0
MAX_WALL_SAMPLES = 1_000_000
COMPLETE = "fim_da_rota"


def _sample_wall(batches: Iterable[np.ndarray], spacing: float):
    """Keep a bounded representative wall in the shared local reference frame."""
    chunks = [np.empty((0, 3))]
    queued = total = 0

    def compact(parts, cell):
        points = first_point_per_cell(np.concatenate(parts), cell)
        while len(points) > MAX_WALL_SAMPLES:
            cell *= 2
            points = first_point_per_cell(points, cell)
        return points, cell

    for batch in batches:
        total += len(batch)
        points = first_point_per_cell(batch, spacing)
        chunks.append(points)
        queued += len(points)
        if queued >= 2 * MAX_WALL_SAMPLES:
            points, spacing = compact(chunks, spacing)
            chunks = [points]
            queued = len(points)
    points, spacing = compact(chunks, spacing)
    return points, spacing, total


def _junction_curves(result):
    """Split the main walk at a shared checkpoint, with curves facing outwards."""
    main = result["principal"]
    branches = result["ramos"]
    statuses = {"principal": main.status, **{str(i + 1): w.status for i, w in branches.items()}}
    first, second = result["rota_principal"]
    side = set(result["ramos_locais"]) - {first, second}
    if set(branches) != side or any(status != COMPLETE for status in statuses.values()):
        return {}, statuses
    checkpoint = min(main.checkpoints, key=lambda c: c["distancia_ao_no_m"])
    split = int(np.argmin(np.linalg.norm(main.xyz - checkpoint["xyz"], axis=1)))
    if split in (0, len(main.xyz) - 1) or any(len(walk.xyz) < 2 for walk in branches.values()):
        return {}, statuses
    shared = main.xyz[split]
    curves = {first: main.xyz[:split + 1][::-1], second: main.xyz[split:]}
    for branch, walk in branches.items():
        curves[branch] = (
            walk.xyz if np.array_equal(walk.xyz[0], shared) else np.vstack((shared, walk.xyz))
        )
    return curves, statuses


def _arclength(xyz):
    return np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(xyz, axis=0), axis=1))]


def _resample(curve, distances, guide_length):
    stations = _arclength(curve)
    return np.stack([np.interp(distances / guide_length * stations[-1], stations, axis)
                     for axis in curve.T], axis=-1)


def _fit_passage(path: Passage, corrections, whole, step):
    """Map points at guide stations to the refined line and taper local joins."""
    length = path.stations[-1]
    spans = {}
    stations = [path.stations]
    if whole is not None:
        stations.append(np.arange(0, length, step))
    for tip, (_, guide_length) in corrections.items():
        span = min(guide_length, length / 2) if all(path.junctions) else guide_length
        spans[tip] = span
        outward = np.r_[np.arange(0, span, step), span]
        stations.append(outward if tip == 0 else length - outward)
    guide = np.unique(np.concatenate(stations))
    interior = guide[(np.diff(guide, prepend=0) > 1e-8) & (guide < length - 1e-8)]
    guide = np.r_[0.0, interior, length]
    xyz = path.at(guide)
    if whole is not None:
        xyz = _resample(whole, guide, length)
    for tip, (curve, guide_length) in corrections.items():
        distance = guide if tip == 0 else length - guide
        span = spans[tip]
        # The end of the walked span joins the original route with zero slope in the blend.
        weight = np.clip((span - distance) / min(2.0, span / 2), 0, 1)
        weight = (weight**2 * (3 - 2 * weight))[:, None]
        xyz += weight * (_resample(curve, distance, guide_length) - xyz)
    refined = _arclength(xyz)
    if np.any(np.diff(refined) <= 1e-10):
        raise ValueError("O refinamento produziu uma aresta de comprimento zero.")
    return xyz, (guide, refined)


def _make_graph(paths, curves):
    # Keep endpoints in original index order and give each chain interior nodes in
    # passage order. The graph reader then recovers the same orientations and IDs.
    ends = sorted({vertices[index] for vertices, _ in paths for index in (0, -1)})
    anchors = {vertex: i for i, vertex in enumerate(ends)}
    nodes = [None] * len(ends)
    edges = []
    for (vertices, _), curve in zip(paths, curves):
        a, b = anchors[vertices[0]], anchors[vertices[-1]]
        nodes[a], nodes[b] = curve[0], curve[-1]
        inner = curve[1:-1] if len(curve) > 2 else curve.mean(axis=0)[None]
        chain = [a, *range(len(nodes), len(nodes) + len(inner)), b]
        nodes.extend(inner)
        edges.extend(zip(chain, chain[1:]))
    return np.asarray(nodes), np.asarray(edges, dtype=int)


def refine_centreline(
    batches: Iterable[np.ndarray], nodes: np.ndarray, edges: np.ndarray,
    size: float, settings: WalkSettings, *, progress: Callable[[str, int], None] | None = None,
):
    """Return a refined, indexed graph, the guide-to-refined station maps and evidence."""
    edges = np.unique(np.sort(edges, axis=1), axis=0)
    adjacency = csr_matrix((np.ones(len(edges)), edges.T), shape=(len(nodes), len(nodes)))
    count = connected_components(adjacency, directed=False, return_labels=False)
    if len(edges) != len(nodes) - count:
        raise ValueError("O Random Walk requer uma linha central guia sem ciclos.")
    paths = passage_paths(len(nodes), edges)
    lines = passages_from_graph(nodes, edges)
    points, spacing, total = _sample_wall(batches, size / 2)
    if not len(points):
        raise ValueError("A nuvem não contém pontos para refinar a linha central.")
    tree = cKDTree(points)
    corrections = defaultdict(dict)
    junctions = defaultdict(list)
    for branch, (indices, flags) in enumerate(paths):
        for tip, is_junction in enumerate(flags):
            if is_junction:
                junctions[indices[0 if tip == 0 else -1]].append((branch, tip))

    report = {"method": METHOD, "parameters": asdict(settings), "points_read": total,
              "wall_samples": len(points), "wall_sample_spacing": spacing,
              "junction_reach": JUNCTION_REACH, "junctions": [], "unbranched": []}
    for i, (node, incident) in enumerate(sorted(junctions.items()), 1):
        joint = nodes[node]
        nearby = tree.query_ball_point(joint, JUNCTION_REACH + settings.kernel_max_radius, p=np.inf)
        curves, statuses = {}, {}
        if len(nearby) >= settings.wall_min_points:
            result = walk_junction(points[nearby], lines, joint, settings, reach=JUNCTION_REACH, size=size)
            curves, statuses = _junction_curves(result)
            for branch, tip in incident:
                if branch in curves:
                    corrections[branch][tip] = curves[branch], result["ramos_locais"][branch].stations[-1]
        report["junctions"].append({
            "node": node, "branches": [i + 1 for i, _ in incident], "accepted": bool(curves),
            "statuses": statuses,
            "displacement": float(np.linalg.norm(next(iter(curves.values()))[0] - joint)) if curves else None,
        })
        if progress is not None:
            progress("refinar_juncoes", i)

    curves, maps, refined_branches = [], [], []
    for branch, line in enumerate(lines):
        whole = None
        if not any(line.junctions):
            start, start_rule = _centred_start(line, min(settings.step, line.stations[-1] / 2),
                                               points, tree, size)
            walk = walk_route(points, line, settings, tree=tree, start=start)
            if walk.status == COMPLETE and len(walk.xyz) >= 2:
                whole = walk.xyz
            report["unbranched"].append({"branch": branch + 1, "status": walk.status,
                                         "start": start_rule, "accepted": whole is not None})
        if corrections[branch] or whole is not None:
            curve, station_map = _fit_passage(line, corrections[branch], whole, settings.step)
            refined_branches.append(branch + 1)
        else:
            curve, station_map = line.xyz, (line.stations, line.stations)
        curves.append(curve)
        maps.append(station_map)
    report["refined_branches"] = refined_branches
    refined_nodes, refined_edges = _make_graph(paths, curves)
    return refined_nodes, refined_edges, maps, report
