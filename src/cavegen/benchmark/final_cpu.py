"""Coleta os braços clássicos do protocolo em docs/relatorios/historico/benchmark-final-protocolo.md."""

import argparse
import json
import math
import os
from pathlib import Path
import platform
import subprocess
from time import perf_counter, process_time

import numpy as np
import psutil
import scipy

from cavegen.core.seed import numpy_rng
from cavegen.generators.cellular_automata import generate_cellular_automata
from cavegen.generators.cellular_automata.generator import cellular_automata, iterate
from cavegen.generators.cellular_automata.genetico import algoritmo, ca
from cavegen.generators.cellular_automata.seeds import generate_seed_matrix
from cavegen.generators.random_walk import generate_random_walk
from cavegen.sdf.manipulacao import manipular_sdf
from cavegen.tools.ca_geodes import generator as geodos
from cavegen.tools.flood_fill import inundar
from cavegen.tools.random_walk_points.generator import escavar_rede, gerar_rede
from cavegen.tools.sdf.sdf import sdf_da_superficie
from cavegen.training.reference_data import (
    gallery_training_air, read_reference, sha256_file, verify_splits, voxel_hash,
)

ROOT = Path(__file__).resolve().parents[3]
CONFIG = ROOT / "configs/experiments/final_carste.json"
PROTOCOL = ROOT / "docs/relatorios/historico/benchmark-final-protocolo.md"
DEFAULT_OUTPUT = ROOT / "results/benchmark_final/cpu"


def read_json(path):
    return Path(path).read_text(encoding="utf-8")


def save_json(path, data):
    path = Path(path)
    temp = path.with_suffix(path.suffix + ".partial")
    temp.write_text(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
                    encoding="utf-8")
    temp.replace(path)


def references():
    cfg = json.loads(read_json(CONFIG))
    split = json.loads(read_json(ROOT / cfg["splits"]))
    if split["splits_id"] != cfg["splits_id"]:
        raise ValueError("Manifesto diferente do protocolo")
    return cfg, verify_splits(split, ROOT / cfg["reference_root"], cfg["fold"])


def window(data, row):
    """Aplica à parede a mesma translação inteira usada pelo manifesto para o ar."""
    info = row.get("air_window")
    if info is None:
        if data.shape != (64, 64, 64):
            raise ValueError("Forma sem janela")
        return data
    if list(data.shape) != info["native_shape_zyx"]:
        raise ValueError("A entrada não corresponde à janela cadastrada")
    target = np.zeros((info["resolution"],) * 3, dtype=data.dtype)
    source_slices, target_slices = [], []
    for a, b, c in zip(info["source_start_zyx"], info["source_stop_zyx"], info["target_start_zyx"]):
        source_slices.append(slice(a, b))
        target_slices.append(slice(c, c + b - a))
    target[tuple(target_slices)] = data[tuple(source_slices)]
    return target


def evidence(cfg, row):
    folder = (ROOT / cfg["reference_root"] / row["path"]).parent
    surface, _, _ = read_reference(folder / "surface.npz")
    with np.load(folder / "masks.npz") as masks:
        barrier = surface | masks["caps"].any(axis=0) | masks["repair"]
        if "auxiliary_caps" in masks:
            barrier |= masks["auxiliary_caps"]
    return window(surface, row), window(barrier, row)


def field(barrier):
    return manipular_sdf(sdf_da_superficie(barrier)[0], escala_log=2)


def search(cfg, rows, out):
    settings = cfg["search"]
    train = sorted((r for r in rows if r["split"] == "train"), key=lambda r: r["path"])
    selected = []
    for group in sorted({r["group"] for r in train}):
        selected.extend([r for r in train if r["group"] == group][:settings["train_per_cave"]])
    validation = [r for r in rows if r["split"] == "validation"]
    start = perf_counter()

    def caves(items):
        return [ca.Caverna(r["path"], field(evidence(cfg, r)[1]), ca.ACRESCIMO_ALVO) for r in items]

    fit = ca.AvaliadorCA(caves(selected), tuple(settings["train_seeds"]), settings["max_steps"])
    valid = ca.AvaliadorCA(caves(validation), tuple(settings["validation_seeds"]), settings["max_steps"])
    record = {"train": [r["path"] for r in selected], "validation": [r["path"] for r in validation],
              "prepare_s": perf_counter() - start, "strategies": {}}
    for name in ("ga", "random"):
        start = perf_counter()
        if name == "ga":
            conf = algoritmo.ConfiguracaoGA(tamanho_populacao=settings["population"],
                                             orcamento=settings["budget"])
            result = algoritmo.evoluir(ca.GENES_CA, fit, conf, settings["seed"])
        else:
            result = algoritmo.busca_aleatoria(ca.GENES_CA, fit, settings["budget"], settings["seed"])
        fit_s = perf_counter() - start
        start = perf_counter()
        candidates = [{"order": item.ordem, "generation": item.geracao, "genes": item.genes,
                       "score": item.nota if math.isfinite(item.nota) else None,
                       "steps": item.detalhes["iteracoes"]} for item in result.avaliacoes]
        finalists = []
        for item in result.melhores(settings["finalists"]):
            steps = item.detalhes["iteracoes"]
            scores = valid.nota_com_iteracoes(item.genes, steps, tuple(settings["validation_seeds"]))
            score = float(np.mean(list(scores.values())))
            finalists.append({**candidates[item.ordem], "validation": score if math.isfinite(score) else None})
        eligible = [v for v in finalists if v["validation"] is not None]
        best = max(eligible, key=lambda x: (x["validation"], -x["order"]), default=None)
        record["strategies"][name] = {"fit_s": fit_s, "validation_s": perf_counter() - start,
                                      "cached": result.reaproveitadas, "requests": candidates,
                                      "finalists": finalists, "winner": best}
        print(name, best, flush=True)
    save_json(out / "ajuste.json", record)
    return record


def weighted(weights, best, seed):
    genes = best["genes"]
    matrix = generate_seed_matrix(weights.shape[0], genes["chance_inicial"], seed=seed)
    for _ in range(best["steps"]):
        matrix = iterate(matrix, genes["sensibilidade"], ca.BORDA, weights, ca.MODO_PESO)
    return matrix.astype(bool)


def first_geodes(seed):
    initial = geodos.sortear_inicial(64, geodos.PROPORCAO_PADRAO, numpy_rng(seed))
    matrix, *_ = cellular_automata(initial, geodos.SENSIBILIDADE_PADRAO,
                                    geodos.BORDA_PRIMEIRO, geodos.ITERACOES_PADRAO)
    return matrix.astype(bool)


def collect(cfg, rows, out, fit):
    proc = psutil.Process()
    masks = out / "mascaras"
    masks.mkdir()
    log = (out / "coleta.jsonl").open("x", encoding="utf-8", buffering=1)

    def measure(method, seed, fn, *, row=None, index=None, pre_s=0, repeats=0):
        for rep in range(1 + repeats):
            record = {"method": method, "seed": seed, "rep": rep, "pre_s": pre_s,
                      "crop": row["path"] if row else None, "cave": row["group"] if row else None}
            start_cpu, start = process_time(), perf_counter()
            try:
                volume = fn()
                record.update(gen_s=perf_counter() - start, cpu_s=process_time() - start_cpu)
                mem = proc.memory_info()
                record.update(rss_end_bytes=mem.rss, process_peak_bytes=getattr(mem, "peak_wset", None))
                if volume.dtype != bool or tuple(volume.shape) != tuple(cfg["shape_zyx"]):
                    raise ValueError("Saída fora do contrato de ar booleano ZYX")
                record["hash"] = voxel_hash(volume)
                if rep == 0:
                    key = f"{method}-{index}-{seed}.npz"
                    np.savez_compressed(masks / key, bits=np.packbits(volume))
                    record["mask"] = key
            except Exception as exc:
                record.update(error=f"{type(exc).__name__}: {exc}", gen_s=perf_counter() - start)
            log.write(json.dumps(record, allow_nan=False) + "\n")

    generators = {
        "ca26": lambda s: generate_cellular_automata(seed=s, **cfg["ca26"]).data,
        "rw_cena": lambda s: generate_random_walk(seed=s, **cfg["rw_scene"]).data,
        "rw_pontos": lambda s: escavar_rede(gerar_rede(s), 64, 1.5)[0],
        "geodos_primeiro": first_geodes,
        "geodos": lambda s: geodos.gerar_caverna(s).final,
    }
    first, last = cfg["free_seeds"]
    try:
        for method, fn in generators.items():
            print(method, flush=True)
            for seed in range(first, last + 1):
                measure(method, seed, lambda: fn(seed),
                        repeats=cfg["extra_measurements"] if seed == cfg["repeat_seed"] else 0)
        for idx, row in enumerate(r for r in rows if r["split"] == "test"):
            print(row["path"], flush=True)
            surface, barrier = evidence(cfg, row)
            repeats = cfg["extra_measurements"] if idx == 0 else 0
            for name, wall in (("flood_parede", surface), ("flood_fechado", barrier)):
                measure(name, None, lambda: inundar(wall)[1], row=row, index=idx, repeats=repeats)
            measure("sdf_sinal", None, lambda: field(barrier) > 0, row=row, index=idx, repeats=repeats)
            start = perf_counter()
            weights = field(barrier)
            pre_s = perf_counter() - start
            for name, strategy in fit["strategies"].items():
                best = strategy["winner"]
                for seed in cfg["conditioned_seeds"]:
                    def generate():
                        if best is None:
                            raise ValueError("Busca sem finalista viável na validação")
                        return weighted(weights, best, seed)
                    measure("sdf_" + name, seed, generate, row=row, index=idx, pre_s=pre_s,
                            repeats=repeats if seed == cfg["repeat_seed"] else 0)
    finally:
        log.close()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args(argv)
    out = args.output
    out.mkdir(parents=True, exist_ok=False)
    cfg, rows = references()
    env = {"platform": platform.platform(), "cpu": platform.processor(),
           "logical_cpus": os.cpu_count(), "physical_cpus": psutil.cpu_count(logical=False),
           "ram_bytes": psutil.virtual_memory().total, "python": platform.python_version(),
           "numpy": np.__version__, "scipy": scipy.__version__, "psutil": psutil.__version__,
           "commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
           "protocol_sha256": sha256_file(PROTOCOL), "config_sha256": sha256_file(CONFIG),
           "runner_sha256": sha256_file(__file__), "splits_id": cfg["splits_id"]}
    save_json(out / "ambiente.json", env)
    fit = search(cfg, rows, out)
    collect(cfg, rows, out, fit)
    save_json(out / "concluido.json", {"coleta_sha256": sha256_file(out / "coleta.jsonl")})


if __name__ == "__main__":
    main()
