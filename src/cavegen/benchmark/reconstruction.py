"""Benchmark de carste: recoleta CA e RW, e incorpora os registros arquivados da T4."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
import platform
import subprocess
from time import perf_counter, process_time

import numpy as np
import psutil
import scipy

from cavegen.benchmark.final_cpu import (
    CONFIG, ROOT, evidence, field, references, save_json, search, weighted,
)
from cavegen.benchmark.final_report import distribution, structure, write_csv
from cavegen.benchmark.reconstruction_complexity import generation_footprint
from cavegen.datastream.centreline import passages_from_graph, read_graph
from cavegen.datastream.surface_io import load_surface_npz
from cavegen.generators.random_walk.recorte import (
    RADIUS_RULE, RADIUS_RULES, SURVEYS, CropFrame, guide_path, prepare_waypoints,
)
from cavegen.metrics.reconstruction import AlignedReconstruction
from cavegen.profiling.resource_tracker import BYTES_POR_MB, ResourceSampler
from cavegen.training.gan_evaluation import FEATURES, SCALE_FLOORS, pattern_histogram
from cavegen.training.reference_data import gallery_training_air, read_reference, sha256_file, voxel_hash

ARCHIVE = ROOT / "docs/auditoria/benchmark-final"
DEFAULT_OUTPUT = ROOT / "results/benchmark_final/reconstrucao"
SAMPLE_SECONDS = 0.01
CPU_METHODS = ("sdf_ga", "rw_linha_central")
GAN_METHODS = ("gan_occupancy", "gan_sdf")
PAIRED = ("air_iou", "surface_to_wall_mean_m", "wall_to_surface_mean_m", "wall_as_air",
          "air_size_ratio", "surface_size_ratio", "largest_surface_ratio")
TIMES = ("gen_s", "pre_s", "total_s", "cpu_s", "cpu_percent_peak", "rss_mib_peak")


def read_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def archived_gans(cfg: dict, archive: Path):
    """Seleciona somente as seis GANs verificadas na coleta histórica."""
    original = read_csv(archive / "saidas.csv")
    by_cave = read_csv(archive / "por-caverna.csv")
    trains = read_csv(archive / "treinos-t4.csv")
    seeds = list(range(cfg["free_seeds"][0], cfg["free_seeds"][1] + 1))
    outputs, caves = [], []
    for algorithm in GAN_METHODS:
        for seed in cfg["train_seeds_gan"]:
            name = f"{algorithm}_{seed}"
            batch = [r for r in original if r["method"] == name]
            scores = [r for r in by_cave if r["method"] == name]
            if sorted(int(r["seed"]) for r in batch) != seeds or len(scores) != 3:
                raise ValueError(f"Coleta T4 incompleta para {name}.")
            if sum(r["variant"] == algorithm.removeprefix("gan_") and
                   int(r["train_seed"]) == seed for r in trains) != 1:
                raise ValueError(f"Treino T4 ausente ou duplicado para {name}.")
            tag = {"method": algorithm, "train_seed": seed, "source": "t4_historico"}
            outputs.extend({k: r[k] for k in (*FEATURES, "seed", "gen_s", "hash", "is_degenerate")}
                           | tag for r in batch)
            caves.extend({k: r[k] for k in ("cave", "n_ref", "n", "score", "js", "copy_score",
                                            *(f"w_{key}" for key in FEATURES))} | tag for r in scores)
    return outputs, caves, trains


def measure(generate):
    """Cronometra do RNG até a máscara e amostra CPU e RSS no mesmo intervalo."""
    with ResourceSampler(interval_seconds=SAMPLE_SECONDS) as sampler:
        cpu_start = process_time()
        start = perf_counter()
        air = generate()
        gen_s = perf_counter() - start
        cpu_s = process_time() - cpu_start
    return air, {"gen_s": gen_s, "cpu_s": cpu_s, "samples": len(sampler.samples),
                 "cpu_percent_peak": max((s.cpu_percent for s in sampler.samples), default=None),
                 "rss_mib_peak": max((s.rss_bytes / BYTES_POR_MB for s in sampler.samples), default=None)}


def load_fold(cfg, manifest):
    items = []
    for row in manifest:
        path = ROOT / cfg["reference_root"] / row["path"]
        array, metadata, _ = read_reference(path)
        air = gallery_training_air(array, row)
        items.append(({"crop": row["path"], "cave": row["group"], "split": row["split"],
                       "hash": voxel_hash(air), **structure(air),
                       "_histogram": pattern_histogram(air)}, air, metadata["config"]))
    return items


def guide_record(crop, graph_files, walk):
    """Registra o guia do RW: waypoints, estado do caminhante, seções medidas e raio usado."""
    return {"crop": crop, "graph_files": graph_files, "origin_xyz": walk.frame.origin_xyz.tolist(),
            "waypoints_xyz": walk.waypoints_xyz.tolist(), "guide_m": walk.guide_m,
            "guide_statuses": list(walk.statuses), "endpoint_gap_m": walk.endpoint_gap_m,
            "radius_rule": walk.radius_rule, "radius_m": walk.radius_m,
            "curve_xyz": walk.curve_xyz.tolist(),
            "sections_m": None if walk.sections_m is None else walk.sections_m.tolist()}


def collect_cpu(cfg, test, fit, output, surveys, radius_rule=RADIUS_RULE):
    rows, repeats, guides = [], [], []
    graphs = {}
    winner = fit["strategies"]["ga"]["winner"]
    if winner is None:
        raise ValueError("A busca genética não produziu um finalista válido.")
    (output / "mascaras").mkdir()
    for index, (row, reference_air, spec, record) in enumerate(test):
        frame = CropFrame.from_spec(spec, row.get("air_window"))
        wall, barrier = evidence(cfg, row)
        lateral = frame.cut_distance(spec["sections"]) >= frame.voxel_size - 1e-8
        comparison = AlignedReconstruction(reference_air, wall, lateral, frame.voxel_size)
        start = perf_counter()
        weights = field(barrier)
        ca_pre_s = perf_counter() - start
        guide_error = None
        native, _ = load_surface_npz((ROOT / cfg["reference_root"] / row["path"]).with_name("surface.npz"))
        try:
            source = guide_path(spec, surveys)
            if source not in graphs:
                passages = passages_from_graph(*read_graph(source))
                links = source.with_name(source.name.replace("_nodes_from_LBC.txt", "_links_from_LBC.txt"))
                paths = (source, links) if links != source else (source,)
                graphs[source] = passages, {p.name: sha256_file(p) for p in paths}
            passages, hashes = graphs[source]
            start = perf_counter()
            walk = prepare_waypoints(native, spec, frame, passages, radius_rule)
            generate_rw = lambda s: walk.generate(s).data
            rw_pre_s = perf_counter() - start
            guides.append(guide_record(row["path"], hashes, walk))
        except (OSError, ValueError) as exc:
            guide_error = f"{type(exc).__name__}: {exc}"
            rw_pre_s = None
            generate_rw = None

        methods = (("sdf_ga", lambda s: weighted(weights, winner, s), ca_pre_s),
                   ("rw_linha_central", generate_rw, rw_pre_s))
        for name, generate, pre_s in methods:
            for seed in cfg["conditioned_seeds"]:
                entry = {"method": name, "source": "cpu_recoleta", "seed": seed,
                         "crop": row["path"], "cave": record["cave"], "pre_s": pre_s}
                if generate is None:
                    rows.append({**entry, "error": guide_error})
                    continue
                try:
                    air, timing = measure(lambda: generate(seed))
                    if air.shape != frame.shape_zyx or air.dtype != bool:
                        raise ValueError("Saída fora do contrato de ar booleano ZYX.")
                except (RuntimeError, ValueError) as exc:
                    rows.append({**entry, "error": f"{type(exc).__name__}: {exc}"})
                    continue
                digest = voxel_hash(air)
                mask = f"{name}-{index:02}-{seed}.npz"
                np.savez_compressed(output / "mascaras" / mask, bits=np.packbits(air), shape=air.shape)
                rows.append({**entry, **timing, "total_s": timing["gen_s"] + pre_s,
                             "hash": digest, "mask": mask, **structure(air),
                             **comparison.evaluate(air), "_histogram": pattern_histogram(air)})
                if index == 0 and seed == cfg["repeat_seed"]:
                    for rep in range(1, cfg["extra_measurements"] + 1):
                        again, timing = measure(lambda: generate(seed))
                        repeats.append({**entry, **timing, "rep": rep, "hash": voxel_hash(again),
                                        "matches": voxel_hash(again) == digest})
        print(f"CPU {index + 1}/{len(test)} · {record['cave']} · {spec['crop_id']}", flush=True)
    return rows, repeats, guides


def medians(rows, keys):
    values = {key: [float(row[key]) for row in rows if row.get(key) not in (None, "")]
              for key in keys}
    return {key: float(np.median(value)) if value else None for key, value in values.items()}


def summarize(cpu, refs, neural, historical_caves, cfg):
    test = [r for r in refs if r["split"] == "test"]
    train = [r for r in refs if r["split"] == "train"]
    names = sorted({r["cave"] for r in test})
    scale = np.maximum(np.std([[r[k] or 0 for k in FEATURES] for r in train], axis=0), SCALE_FLOORS)
    crops, caves, methods = [], [], []
    for name in CPU_METHODS:
        batch = [r for r in cpu if r["method"] == name]
        valid = [r for r in batch if not r.get("error")]
        per_cave = []
        for cave in names:
            target = [r for r in test if r["cave"] == cave]
            out = [r for r in valid if r["cave"] == cave]
            per_crop = []
            for ref in target:
                group = [r for r in out if r["crop"] == ref["crop"]]
                per_crop.append({"method": name, "cave": cave, "crop": ref["crop"], "n": len(group),
                                 "n_surface": sum(r["surface_to_wall_mean_m"] is not None for r in group),
                                 **medians(group, (*PAIRED, *FEATURES))})
            crops.extend(per_crop)
            per_cave.append({"method": name, "cave": cave, "source": "cpu_recoleta",
                             "n_ref": len(target), "n": len(out), **medians(per_crop, PAIRED),
                             **(distribution(out, target, scale) if out else {})})
        caves.extend(per_cave)
        macro = {}
        for key in (*PAIRED, "score"):
            vals = [c.get(key) for c in per_cave]
            macro[key] = float(np.mean(vals)) if all(x is not None for x in vals) else None
        methods.append({"method": name, "source": "cpu_recoleta", "n": len(batch),
                        "errors": len(batch) - len(valid), **macro,
                        **medians(valid, (*FEATURES, *TIMES))})
    for name in GAN_METHODS:
        batch = [r for r in neural if r["method"] == name]
        seed_scores, checkpoints = [], []
        for seed in cfg["train_seeds_gan"]:
            group = [r for r in batch if r["train_seed"] == seed]
            seed_scores.append(float(np.mean([float(r["score"]) for r in historical_caves
                                              if (r["method"], r["train_seed"]) == (name, seed)])))
            checkpoints.append(medians(group, (*FEATURES, "gen_s")))
        methods.append({"method": name, "source": "t4_historico", "n": len(batch), "errors": 0,
                        "score": float(np.median(seed_scores)), "score_min": min(seed_scores),
                        "score_max": max(seed_scores), **medians(checkpoints, (*FEATURES, "gen_s"))})
    return crops, caves + historical_caves, methods


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--surveys", type=Path, default=SURVEYS)
    parser.add_argument("--rw-raio", choices=RADIUS_RULES, default=RADIUS_RULE,
                        help="Regra do raio do RW; constante reproduz a coleta histórica")
    args = parser.parse_args(argv)
    cfg, manifest = references()
    neural, historical_caves, trainings = archived_gans(cfg, ARCHIVE)
    fold = load_fold(cfg, manifest)
    test = [(row, air, spec, record) for row, (record, air, spec) in zip(manifest, fold, strict=True)
            if row["split"] == "test"]
    output = args.output
    output.mkdir(parents=True, exist_ok=False)
    fit = search(cfg, manifest, output)
    cpu, repeats, guides = collect_cpu(cfg, test, fit, output, args.surveys, args.rw_raio)
    ref = [record for record, _, _ in fold]
    crops, caves, methods = summarize(cpu, ref, neural, historical_caves, cfg)
    for name, rows in (("saidas", cpu + neural), ("referencias", ref), ("por-recorte", crops),
                       ("por-caverna", caves), ("metodos", methods), ("repeticoes", repeats),
                       ("treinos-t4", trainings), ("complexidade", generation_footprint(ROOT))):
        write_csv(output / f"{name}.csv", rows)
    save_json(output / "guias.json", guides)
    save_json(output / "ambiente.json", {
        "splits_id": cfg["splits_id"], "shape_zyx": cfg["shape_zyx"], "voxel_size_m": cfg["voxel_size_m"],
        "conditioned_seeds": cfg["conditioned_seeds"], "profiling_interval_s": SAMPLE_SECONDS,
        "rw_radius_rule": args.rw_raio,
        "platform": platform.platform(), "cpu": cpu_description(),
        "logical_cpus": psutil.cpu_count(), "physical_cpus": psutil.cpu_count(logical=False),
        "ram_bytes": psutil.virtual_memory().total, "python": platform.python_version(),
        "numpy": np.__version__, "scipy": scipy.__version__, "psutil": psutil.__version__,
        "commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "config_sha256": sha256_file(CONFIG), "surveys_sha256": sha256_file(args.surveys),
        "runner_sha256": sha256_file(__file__),
        "source_t4_sha256": {name: sha256_file(ARCHIVE / name)
                              for name in ("saidas.csv", "por-caverna.csv", "treinos-t4.csv")},
    })
    print(f"{len(cpu)} tentativas em CPU e {len(neural)} saídas históricas na T4: {output}")
    if any(row.get("error") for row in cpu) or not all(r["matches"] for r in repeats):
        raise SystemExit("Verifique as falhas e as repetições nos CSVs da coleta.")


def cpu_description():
    cpuinfo = Path("/proc/cpuinfo")
    if cpuinfo.is_file():
        for line in cpuinfo.read_text(encoding="utf-8").splitlines():
            name, _, value = line.partition(":")
            if name.strip() == "model name":
                return value.strip()
    return platform.processor() or platform.machine()


if __name__ == "__main__":
    main()
