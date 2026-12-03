"""Verifica máscaras e calcula as tabelas do protocolo final sem executar modelos."""

import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import shutil
from time import perf_counter

import numpy as np
from scipy.spatial.distance import jensenshannon
from scipy.stats import wasserstein_distance

from cavegen.benchmark.final_cpu import (
    CONFIG, DEFAULT_OUTPUT, PROTOCOL, ROOT, evidence, references, save_json,
)
from cavegen.benchmark.final_t4 import collect_t4, require
from cavegen.benchmark.final_hybrid import METHODS as HYBRIDS, SUPPLEMENT
from cavegen.metrics.connectivity import largest_component
from cavegen.training.gan_evaluation import FEATURES, SCALE_FLOORS, describe_volume, pattern_histogram
from cavegen.training.reference_data import gallery_training_air, read_reference, sha256_file, voxel_hash

# "ca26" só nomeia as linhas já gravadas na coleta de 30/11. O gerador foi removido.
FREE = ("ca26", "rw_cena", "rw_pontos", "geodos_primeiro", "geodos")
DETERMINISTIC = ("flood_parede", "flood_fechado", "sdf_sinal")
WEIGHTED = ("sdf_ga", "sdf_random")


def cpu_data(folder, cfg, references, *, supplement=False):
    env = json.loads((folder / "ambiente.json").read_text())
    done = json.loads((folder / "concluido.json").read_text())
    require(done["coleta_sha256"] == sha256_file(folder / "coleta.jsonl") and
            env["config_sha256"] == sha256_file(CONFIG) and
            env["protocol_sha256"] == sha256_file(SUPPLEMENT if supplement else PROTOCOL),
            "integridade da coleta CPU")
    dataset = [json.loads(line) for line in (folder / "coleta.jsonl").read_text().splitlines()]
    expected = []
    test = [r["path"] for r in references if r["split"] == "test"]
    start, end = cfg["free_seeds"]
    for name in (HYBRIDS if supplement else FREE):
        expected.extend((name, None, s) for s in range(start, end + 1))
    for name in (() if supplement else DETERMINISTIC + WEIGHTED):
        seeds = cfg["conditioned_seeds"] if name in WEIGHTED else [None]
        expected.extend((name, path, s) for path in test for s in seeds)
    keys = [(m, p, s, 0) for m, p, s in expected]
    for m, p, s in expected:
        if p in (None, test[0]) and s in (None, cfg["repeat_seed"]):
            keys.extend((m, p, s, rep) for rep in range(1, cfg["extra_measurements"] + 1))
    require(Counter(keys) == Counter((r["method"], r["crop"], r["seed"], r["rep"]) for r in dataset),
            "cobertura de braços, recortes, sementes e repetições")
    hashes = {(r["method"], r["crop"], r["seed"]): r.get("hash") for r in dataset if r["rep"] == 0}
    samples, reps = [], []
    for r in dataset:
        if r["rep"]:
            r["matches"] = bool(r.get("hash")) and r["hash"] == hashes[r["method"], r["crop"], r["seed"]]
            reps.append(r)
            continue
        air = None
        if "error" not in r:
            with np.load(folder / "mascaras" / r["mask"]) as archive:
                air = np.unpackbits(archive["bits"]).reshape(cfg["shape_zyx"]).astype(bool)
            require(voxel_hash(air) == r["hash"], r["mask"])
        samples.append((r, air))
    return samples, reps


def usable(record, game):
    return (not record["is_degenerate"] and record["component_count"] == 1 and
            record["largest_component_voxels"] >= game["min_component_size"] and
            record["dt_max"] >= game["min_radius_voxels"])


def structure(air):
    metrics = describe_volume(air)
    return {k: metrics[k] for k in (*FEATURES, "open_voxels", "largest_component_voxels",
                                    "is_degenerate", "dt_median")}


def quantiles(values):
    if not values:
        return [None] * 3
    return [float(v) for v in np.quantile(values, [0.05, 0.5, 0.95])]


def distribution(rows, target, scale):
    """Mesmo escore do piloto a partir de estruturas e histogramas já calculados."""
    def matrix(items):
        return np.array([[r[k] or 0 for k in FEATURES] for r in items])

    a, b = matrix(rows), matrix(target)
    w = [float(wasserstein_distance(x, y) / s) for x, y, s in zip(a.T, b.T, scale)]
    def normalized(items):
        counts = np.sum([r["_histogram"] for r in items], axis=0)
        prob = counts / counts.sum() + 1e-6
        return prob / prob.sum()
    js = float(jensenshannon(normalized(rows), normalized(target), base=np.e) ** 2)
    return {"score": float(np.mean(w) + js + np.mean([r["is_degenerate"] for r in rows])),
            "js": js, **{f"w_{k}": v for k, v in zip(FEATURES, w)}}


def write_csv(path, rows):
    columns = dict.fromkeys(k for r in rows for k in r if not k.startswith("_"))
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(columns), extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def game_class(out, cfg, conditioned):
    g = cfg["game"]
    if out["gen_p50"] is None or out["type"] == "controle":
        return "controle" if out["type"] == "controle" else "indeterminado"
    no_copy = conditioned or out["train_copies"] == 0
    if (no_copy and out["raw_rate"] >= g["good_yield"] and out["gen_p50"] <= g["good_seconds"]
            and (conditioned or out["unique_rate"] >= g["good_unique"])):
        return "bom"
    if (no_copy and out["clean_rate"] >= g["acceptable_yield"]
            and out["end_clean_p50"] <= g["acceptable_seconds"]
            and (conditioned or out["unique_rate"] >= g["acceptable_unique"])):
        return "aceitável"
    return "insatisfatório"


def describe_batch(cfg, raw, rows, train, walls):
    train_bits = np.stack([np.packbits(a) for a in train])
    train_hashes = {voxel_hash(v) for v in train}
    bit_count = np.unpackbits(np.arange(256, dtype=np.uint8)[:, None], axis=1).sum(axis=1)
    for rec, air in raw:
        r = dict(rec)
        r["platform"] = "Colab T4" if r["method"].startswith("gan_") else "CPU local"
        if air is not None:
            metrics = structure(air)
            start = perf_counter()
            clean = largest_component(air)
            clean_s = perf_counter() - start
            clean_metrics = metrics if metrics["component_count"] <= 1 else structure(clean)
            bits = np.packbits(air)
            h = voxel_hash(air)
            r.update(metrics, hash=h, raw_ok=usable(metrics, cfg["game"]), clean_ok=usable(clean_metrics, cfg["game"]),
                     clean_s=clean_s, removed_air=(1 - clean.sum() / metrics["open_voxels"]
                                                    if metrics["open_voxels"] else None),
                     copied=h in train_hashes, nearest_train_hamming=float(
                         bit_count[np.bitwise_xor(train_bits, bits)].sum(axis=1).min() / air.size),
                     _histogram=pattern_histogram(air), _bits=bits)
            if r.get("crop") is not None:
                wall = walls[r["crop"]]
                r["wall_as_air"] = float(np.count_nonzero(wall & air) / np.count_nonzero(wall))
            if r.get("gen_s") is not None:
                r["total_s"] = r["gen_s"] + r.get("pre_s", 0)
                r["total_clean_s"] = r["total_s"] + clean_s
        rows.append(r)
    return bit_count


def summarize(cfg, method, group, train, reference, bits):
    good = [r for r in group if not r.get("error")]
    conditioned = method in WEIGHTED + DETERMINISTIC
    control = method in ("copia", "solido") or method in DETERMINISTIC
    kind = "controle" if control else ("condicionado" if conditioned else "gerador")
    count = len(group)
    agg = {"method": method, "type": kind, "n": count, "errors": count-len(good),
           "raw_ok": sum(r["raw_ok"] for r in good), "clean_ok": sum(r["clean_ok"] for r in good),
           "raw_rate": sum(r["raw_ok"] for r in good)/count,
           "clean_rate": sum(r["clean_ok"] for r in good)/count,
           "degenerate": sum(r["is_degenerate"] for r in good),
           "unique_rate": len({r["hash"] for r in good})/count,
           "train_copies": sum(r["copied"] for r in good)}
    for key, col in (("gen","total_s"),("end_clean","total_clean_s"),("remove","removed_air"),
                     ("clean","clean_s"),("wall","wall_as_air"),("nearest","nearest_train_hamming"),
                     ("rss","rss_end_bytes"),("cpu","cpu_s"), *((k,k) for k in FEATURES)):
        vals = [r[col] for r in good if r.get(col) is not None]
        agg.update(zip((key+"_p05", key+"_p50", key+"_p95"), quantiles(vals)))
    elapsed = sum(r.get("total_s", r.get("gen_s", 0)) or 0 for r in group)
    agg["volume_s"] = len(good)/elapsed if elapsed else None
    games = game_class(agg, cfg, conditioned)
    agg["games"] = games
    pairs = []
    subset = good if conditioned else good[:64]
    for i, r in enumerate(subset):
        for other in subset[:i]:
            if conditioned and r["crop"] != other["crop"]:
                continue
            pairs.append(float(bits[r["_bits"] ^ other["_bits"]].sum() / np.prod(cfg["shape_zyx"])))
    agg["mean_pairwise_hamming"] = float(np.mean(pairs)) if pairs else None
    if conditioned:
        by_input = defaultdict(list)
        for r in good:
            by_input[r["crop"]].append(r["hash"])
        agg["unique_within_crop_mean"] = (float(np.mean([len(set(h))/len(h) for h in by_input.values()]))
                                          if by_input else None)
    train_matrix = np.array([[r[k] or 0 for k in FEATURES] for r in train])
    scale = np.maximum(train_matrix.std(axis=0), SCALE_FLOORS)
    caves = []
    for name in sorted({r["cave"] for r in reference if r["split"] == "test"}):
        target = [r for r in reference if r["split"] == "test" and r["cave"] == name]
        planned = [r for r in group if not conditioned or r["cave"] == name]
        rows = [r for r in planned if not r.get("error")]
        local = {"method": method, "cave": name, "n_ref": len(target), "n": len(planned),
                 "errors": len(planned)-len(rows), "raw_ok": sum(r["raw_ok"] for r in rows),
                 "clean_ok": sum(r["clean_ok"] for r in rows)}
        if rows:
            copy = [train[i % len(train)] for i in range(len(planned))]
            base = distribution(copy, target, scale)["score"]
            local.update(distribution(rows, target, scale), copy_score=base)
            # Um controle com escore zero só admite igualdade para um método equivalente.
            local["score_ratio"] = local["score"]/base if base else (0 if local["score"] == 0 else None)
        caves.append(local)
    valid_scores = [r["score"] for r in caves if "score" in r]
    agg["score_macro"] = float(np.mean(valid_scores)) if len(valid_scores) == len(caves) else None
    failures = (agg["errors"] + agg["degenerate"]) / count
    k = cfg["karst"]
    ratios = [r["score_ratio"] for r in caves if r.get("score_ratio") is not None]
    no_copy = conditioned or agg["train_copies"] == 0
    karst = "insatisfatório"
    if (no_copy and failures == 0 and len(ratios) == len(caves)
            and max(ratios) <= k["good_copy_score_ratio"]):
        karst = "bom"
    elif (no_copy and failures <= k["acceptable_failure_rate"] and
          sum(v <= k["acceptable_copy_score_ratio"] for v in ratios) >= 2):
        karst = "aceitável"
    agg["karst"] = "controle" if control else karst
    return agg, caves


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cpu", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--hibridos", type=Path, default=ROOT / "results/benchmark_final/hibridos")
    parser.add_argument("--gans", type=Path, default=ROOT / "results/gans")
    parser.add_argument("--output", type=Path, default=ROOT / "docs/auditoria/benchmark-final")
    args = parser.parse_args(argv)
    cfg, manifest = references()
    raw, reps = cpu_data(args.cpu, cfg, manifest)
    hybrid, hybrid_reps = cpu_data(args.hibridos, cfg, manifest, supplement=True)
    raw.extend(hybrid)
    reps.extend(hybrid_reps)
    neural, runs, repeated_gans, missing = collect_t4(cfg, args.gans)
    reference, train, walls = [], [], {}
    for item in manifest:
        source = ROOT / cfg["reference_root"] / item["path"]
        native, _, _ = read_reference(source)
        air = gallery_training_air(native, item)
        reference.append({"crop": item["path"], "cave": item["group"], "split": item["split"],
                          "hash": voxel_hash(air), **structure(air), "_histogram": pattern_histogram(air)})
        if item["split"] == "train":
            train.append(air)
        elif item["split"] == "test":
            walls[item["path"]] = evidence(cfg, item)[0]
    controls = []
    start, end = cfg["free_seeds"]
    for i, s in enumerate(range(start, end+1)):
        controls.extend([({"method": "copia", "seed": s}, train[i % len(train)]),
                         ({"method": "solido", "seed": s}, np.zeros_like(train[0]))])
    rows = []
    bit_counts = describe_batch(cfg, raw + neural + controls, rows, train, walls)
    aggs, by_cave = [], []
    for method in dict.fromkeys(r["method"] for r in rows):
        agg, caves = summarize(cfg, method, [r for r in rows if r["method"] == method],
                               [r for r in reference if r["split"] == "train"], reference, bit_counts)
        aggs.append(agg)
        by_cave.extend(caves)
    out = args.output
    out.mkdir(exist_ok=True, parents=True)
    for file, table in (("saidas.csv", rows), ("referencias.csv", reference), ("metodos.csv", aggs),
                        ("por-caverna.csv", by_cave), ("repeticoes.csv", reps + repeated_gans)):
        write_csv(out / file, table)
    for name in ("ajuste.json", "ambiente.json", "concluido.json"):
        shutil.copyfile(args.cpu / name, out / name)
    for name in ("ambiente.json", "concluido.json"):
        shutil.copyfile(args.hibridos / name, out / ("hibridos-" + name))
    # Cada checkpoint contribui com uma medida por representação, independentemente do lote.
    between = []
    for variant in ("occupancy", "sdf"):
        models = [a for a in aggs if a["method"].startswith("gan_" + variant + "_")]
        for metric in ("raw_rate", "clean_rate", "score_macro", "gen_p50", "unique_rate"):
            values = [a[metric] for a in models]
            between.append({"variant": variant, "metric": metric, "n_train": len(values),
                            "expected": len(cfg["train_seeds_gan"]), "median": float(np.median(values)),
                            "min": min(values) if len(values) > 1 else None,
                            "max": max(values) if len(values) > 1 else None})
    write_csv(out / "entre-treinos.csv", between)
    save_json(out / "treinos-t4.json", {"verified": runs, "missing": missing})
    write_csv(out / "treinos-t4.csv", [{**{k: v for k, v in r.items() if k != "environment"},
                                         **r["environment"]} for r in runs])
    print(f"{len(rows)} saídas e controles, {len(reference)} referências, {len(runs)} treinos T4 verificados")
    if missing:
        print("Aguardando:", ", ".join(missing))


if __name__ == "__main__":
    main()
