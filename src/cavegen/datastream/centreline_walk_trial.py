"""Trial of the random-walk centreline on one junction, with metrics and a Plotly preview.

Example (the first run also cuts the cloud box around the node given in source XYZ):
    uv run python -m cavegen.datastream.centreline_walk_trial --juncao juncao_003 \
        --nuvem data/raw/CascadeDeMotiers/MainGallery/pointclouds/CLOUD.las \
        --no 2537657.327 1195235.534 775.26 \
        --recortes data/processed/experiments/linha_central_rw/cascade_las5cm_16cm_rev/recortes
"""

import argparse
import json
from dataclasses import fields
from pathlib import Path
from time import perf_counter

import numpy as np
from scipy.spatial import cKDTree

from cavegen.datastream.centreline import passages_from_graph, read_graph
from cavegen.datastream.centreline_recentering import _crossings
from cavegen.datastream.centreline_walk import WalkSettings, walk_junction
from cavegen.datastream.crop_preview import _outline, _sample_ply
from cavegen.datastream.gallery_junctions import CONTEXT, MAX_STATION, PADDING, _indices
from cavegen.datastream.point_cloud import iter_point_cloud_xyz
from cavegen.profiling.resource_tracker import ResourceSampler, resumo_da_execucao

DEFAULT_ROOT = Path("data/processed/experiments/linha_central_rw/juncoes")
DEFAULT_GRAPH = Path("data/raw/CascadeDeMotiers/MainGallery/centreline") / (
    "CascadeDeMotiers_MainGallery_nodes_from_LBC.txt"
)
BUTTON_LABELS = {"nuvem": "nuvem", "recortes": "recortes", "tampas": "tampas",
                 "atual": "linha central atual", "rw": "linha central RW"}


def gather_junction(name, source, node_xyz, *, root=DEFAULT_ROOT, graph=DEFAULT_GRAPH,
                    size=0.16, batch_size=262_144):
    """Save the cloud box around a node, with the same reach as the junction search.

    Points are translated to the graph's first node, the origin used by the crop planner.
    """
    root = Path(root)
    points_path, meta_path = root / f"{name}_pontos.npy", root / f"{name}.json"
    if points_path.exists() or meta_path.exists():
        raise FileExistsError(f"A caixa da junção {name} já existe em {root}.")
    nodes, _ = read_graph(Path(graph))
    origin = nodes[0].copy()
    joint = np.asarray(node_xyz, dtype=float) - origin
    reach = (MAX_STATION + CONTEXT + PADDING) * size
    parts = []
    for batch in iter_point_cloud_xyz(source, batch_size, origin_xyz=origin):
        keep = np.all(np.abs(batch - joint) <= reach, axis=1)
        if keep.any():
            parts.append(batch[keep])
    if not parts:
        raise ValueError("Nenhum ponto da nuvem cai na caixa da junção.")
    points = np.concatenate(parts)
    root.mkdir(parents=True, exist_ok=True)
    np.save(points_path, points)
    meta = {"origem_xyz": origin.tolist(), "no_local": joint.tolist(), "alcance_m": reach,
            "pontos": len(points), "fonte": str(source)}
    meta_path.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return points_path, meta_path


def line_metrics(xyz, tree, wall, size):
    """Wall voxels crossed (same rule as the junction search) and clearance to the cloud."""
    stations = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(xyz, axis=0), axis=1))]
    along = np.r_[np.arange(0, stations[-1], 0.05), stations[-1]]
    samples = np.stack([np.interp(along, stations, axis) for axis in xyz.T], axis=-1)
    clearance, _ = tree.query(samples)
    return {
        "comprimento_m": float(stations[-1]),
        "voxels_de_parede_cruzados": len(_crossings(xyz, wall, size)),
        "folga_min_m": float(clearance.min()),
        "folga_p10_m": float(np.percentile(clearance, 10)),
        "folga_mediana_m": float(np.median(clearance)),
    }


def _nearby_crops(recortes, local, joint, reach, lines):
    """Crops of the incident branches whose cut stations fall within reach of the node."""
    found = []
    if recortes is None:
        return found
    for config in sorted(Path(recortes).glob("ramo_*/crop.json")):
        crop = json.loads(config.read_text(encoding="utf-8"))
        branch = int(crop["branch"].removeprefix("passagem_")) - 1
        if branch not in local:
            continue
        line = lines[branch]
        stations = np.asarray(crop["proposal"]["cut_stations"], dtype=float)
        at_start = np.allclose(line.xyz[0], joint)
        from_node = stations if at_start else line.stations[-1] - stations
        if from_node.min() <= reach and (config.parent / "cloud.ply").is_file():
            found.append((config.parent.name, config.parent / "cloud.ply", crop))
    return found


def write_preview(output, title, points, result, joint, crops, max_points=150_000):
    """Same layers and show/hide buttons as the crop preview, plus the walked centreline."""
    import plotly.graph_objects as go
    from plotly.colors import qualitative

    figure = go.Figure()
    groups = {key: [] for key in BUTTON_LABELS}

    def add(group, **trace):
        groups[group].append(len(figure.data))
        figure.add_trace(go.Scatter3d(**trace))

    def xyz(array):
        return dict(x=array[:, 0], y=array[:, 1], z=array[:, 2])

    rows = np.linspace(0, len(points) - 1, min(len(points), max_points), dtype=np.intp)
    add("nuvem", **xyz(points[rows]), mode="markers", name="Nuvem em volta da junção",
        marker=dict(size=1.5, opacity=0.35, color="#9AA0A6"),
        hovertemplate="X %{x:.2f}<br>Y %{y:.2f}<br>Z %{z:.2f}<extra></extra>")
    for index, (name, ply, crop) in enumerate(crops):
        sample, _ = _sample_ply(ply, 20_000)
        add("recortes", **xyz(sample), mode="markers", name=name,
            marker=dict(size=2, opacity=0.65, color=qualitative.Dark24[index % 24]))
        for position, spec in zip(("inicial", "final"), crop.get("sections", [])):
            if spec.get("polygon_uv"):
                color = "#E66100" if position == "inicial" else "#5E3C99"
                add("tampas", **xyz(_outline(spec)), mode="lines", visible="legendonly",
                    name=f"Tampa {position} · {name}", line=dict(color=color, width=6))
    for index, line in result["ramos_locais"].items():
        add("atual", **xyz(line.xyz), mode="lines", name=f"Linha central atual · ramo {index + 1}",
            line=dict(color="#252934", width=6))
    add("atual", **xyz(joint[None]), mode="markers", name="Nó da junção no grafo",
        marker=dict(size=6, color="#252934", symbol="diamond"))
    walks = [("rota principal", result["principal"], "#D62728")]
    walks += [(f"ramo {i + 1}", walk, "#FF9F1C") for i, walk in result["ramos"].items()]
    for name, walk, color in walks:
        add("rw", **xyz(walk.xyz), mode="lines", name=f"Linha central RW · {name}",
            line=dict(color=color, width=7))
    marks = [result["principal"].xyz[0]] + [c["xyz"] for c in result["principal"].checkpoints]
    add("rw", **xyz(np.array(marks)), mode="markers", name="Início e checkpoints do RW",
        marker=dict(size=6, symbol="diamond",
                    color=["#2CA02C"] + ["#D62728"] * (len(marks) - 1)))
    buttons = [
        dict(label=f"{action} {BUTTON_LABELS[key]}", method="restyle",
             args=[{"visible": visible}, indices])
        for key, indices in groups.items() if indices
        for action, visible in (("Mostrar", True), ("Ocultar", "legendonly"))
    ]
    figure.update_layout(
        title=title, margin=dict(l=210),
        scene=dict(aspectmode="data", xaxis_title="X local", yaxis_title="Y local",
                   zaxis_title="Z local"),
        updatemenus=[dict(type="buttons", direction="down", x=0, xanchor="right", y=1,
                          yanchor="top", pad=dict(r=12), showactive=False, buttons=buttons)],
    )
    with Path(output).open("x", encoding="utf-8") as stream:
        stream.write(figure.to_html(full_html=True, include_plotlyjs=True))
    return output


def run_trial(name, *, root=DEFAULT_ROOT, graph=DEFAULT_GRAPH, recortes=None, label="base",
              settings=None, reach=12.0, size=0.16):
    root = Path(root)
    meta = json.loads((root / f"{name}.json").read_text(encoding="utf-8"))
    points = np.load(root / f"{name}_pontos.npy")
    joint = np.asarray(meta["no_local"])
    nodes, edges = read_graph(Path(graph))
    lines = passages_from_graph(nodes - np.asarray(meta["origem_xyz"]), edges)
    settings = settings or WalkSettings()
    output = root / name / label
    output.mkdir(parents=True, exist_ok=False)
    started = perf_counter()
    with ResourceSampler() as sampler:
        result = walk_junction(points, lines, joint, settings, reach=reach, size=size)
    usage = resumo_da_execucao("walk_junction", f"{name}/{label}", "sucesso", "",
                               perf_counter() - started, sampler.samples)

    def key(index):
        return f"ramo_{index + 1}"

    tree = cKDTree(points)
    wall = set(map(tuple, np.unique(_indices(points, size), axis=0)))
    walks = {"rota_principal": result["principal"],
             **{key(i): walk for i, walk in result["ramos"].items()}}
    current = {key(i): line_metrics(line.xyz, tree, wall, size)
               for i, line in result["ramos_locais"].items()}
    walked = {k: line_metrics(walk.xyz, tree, wall, size) for k, walk in walks.items()}
    record = {
        "juncao": name, "metodo": result["metodo"], "parametros": result["parametros"],
        "alcance_m": reach, "voxel_m": size, "inicio": result["inicio"],
        "rota_principal": [key(i) for i in result["rota_principal"]],
        "regra_rota_principal": result["regra_rota_principal"],
        "maior_caminho_por_ramo_m": {key(i): v
                                     for i, v in result["maior_caminho_por_ramo_m"].items()},
        "status": {k: walk.status for k, walk in walks.items()},
        "raio_do_kernel_m": {
            k: {"min": float(walk.kernel_radii.min()), "max": float(walk.kernel_radii.max()),
                "mediana": float(np.median(walk.kernel_radii))}
            for k, walk in walks.items() if len(walk.kernel_radii)
        },
        "checkpoints": [{**c, "ramo": key(c["ramo"])} for c in result["principal"].checkpoints],
        "metricas_linha_atual": current, "metricas_linha_rw": walked,
        "recursos": usage,
        "eixos_rw_xyz": {k: walk.xyz.tolist() for k, walk in walks.items()},
    }
    (output / "resultado.json").write_text(
        json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    crops = _nearby_crops(recortes, result["ramos_locais"], joint, reach, lines)
    crossed_now = sum(m["voxels_de_parede_cruzados"] for m in current.values())
    crossed_rw = sum(m["voxels_de_parede_cruzados"] for m in walked.values())
    status = ", ".join(f"{k}: {walk.status}" for k, walk in walks.items())
    title = (f"{name} · RW ({label}) · parede cruzada: atual {crossed_now} voxels, "
             f"RW {crossed_rw} voxels · {status}")
    write_preview(output / f"{name}.html", title, points, result, joint, crops)
    return record, output


def _settings(pairs):
    types = {f.name: f.type for f in fields(WalkSettings)}
    values = {}
    for pair in pairs:
        key, _, value = pair.partition("=")
        if key not in types:
            raise SystemExit(f"Parâmetro desconhecido: {key}")
        values[key] = int(value) if types[key] in (int, "int") else float(value)
    return WalkSettings(**values)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--juncao", required=True)
    parser.add_argument("--pasta", type=Path, default=DEFAULT_ROOT)
    parser.add_argument("--grafo", type=Path, default=DEFAULT_GRAPH)
    parser.add_argument("--recortes", type=Path)
    parser.add_argument("--rotulo", default="base")
    parser.add_argument("--alcance", type=float, default=12.0)
    parser.add_argument("--param", action="append", default=[],
                        help="Ex.: --param kernel_radius=1.2")
    parser.add_argument("--nuvem", type=Path,
                        help="Nuvem original para recortar a caixa da junção.")
    parser.add_argument("--no", type=float, nargs=3, metavar=("X", "Y", "Z"),
                        help="Nó da junção nas coordenadas da nuvem (com --nuvem).")
    args = parser.parse_args()
    if (args.nuvem is None) != (args.no is None):
        parser.error("Use --nuvem e --no juntos.")
    if args.nuvem is not None:
        gather_junction(args.juncao, args.nuvem, args.no, root=args.pasta, graph=args.grafo)
    record, output = run_trial(
        args.juncao, root=args.pasta, graph=args.grafo, recortes=args.recortes,
        label=args.rotulo, settings=_settings(args.param), reach=args.alcance,
    )
    summary = ("status", "checkpoints", "metricas_linha_atual", "metricas_linha_rw", "recursos")
    print(json.dumps({k: record[k] for k in summary}, ensure_ascii=False, indent=1))
    print(f"Saída: {output}")


if __name__ == "__main__":
    main()
