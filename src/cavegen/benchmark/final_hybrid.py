"""Coleta os quatro controles e híbridos registrados no complemento do protocolo."""

import argparse
import json
from pathlib import Path
from time import perf_counter, process_time

import numpy as np
import psutil

from cavegen.benchmark.final_cpu import CONFIG, ROOT, save_json
from cavegen.generators.cellular_automata.generator import cellular_automata
from cavegen.generators.cellular_automata.seeds import generate_seed_matrix
from cavegen.sdf.manipulacao import comprimir_log
from cavegen.tools.random_walk_points.generator import gerar_rede, escavar_rede
from cavegen.tools.sdf.sdf import sdf_do_volume
from cavegen.training.reference_data import sha256_file, voxel_hash

SUPPLEMENT = ROOT / "docs/relatorios/historico/benchmark-final-complemento-rw.md"
METHODS = ("ca27", "rw_pontos_r3", "rw_sdf_ca_r15", "rw_sdf_ca_r3")


def generate(method, seed):
    if method not in METHODS:
        raise ValueError(method)
    costs = {}
    weights = None
    if method != "ca27":
        start = perf_counter()
        radius = 1.5 if method == "rw_sdf_ca_r15" else 3.
        guide = escavar_rede(gerar_rede(seed), 64, radius)[0]
        costs["rw_s"] = perf_counter() - start
        if method == "rw_pontos_r3":
            return guide, costs
        start = perf_counter()
        weights = comprimir_log(sdf_do_volume(guide)[0], 2.)
        costs["sdf_s"] = perf_counter() - start
    start = perf_counter()
    initial = generate_seed_matrix(64, 0.5, seed + 10000)
    air = cellular_automata(initial, 13, "zeros", 4, peso=weights)[0].astype(bool)
    costs["ca_s"] = perf_counter() - start
    return air, costs


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "results/benchmark_final/hibridos")
    out = parser.parse_args(argv).output
    out.mkdir(exist_ok=False, parents=True)
    masks = out / "mascaras"
    masks.mkdir()
    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    proc = psutil.Process()
    save_json(out / "ambiente.json", {"config_sha256": sha256_file(CONFIG),
                                      "protocol_sha256": sha256_file(SUPPLEMENT),
                                      "runner_sha256": sha256_file(__file__)})
    with (out / "coleta.jsonl").open("x", encoding="utf-8", buffering=1) as f:
        for method in METHODS:
            print(method, flush=True)
            for seed in range(cfg["free_seeds"][0], cfg["free_seeds"][1] + 1):
                reps = cfg["extra_measurements"] if seed == cfg["repeat_seed"] else 0
                for rep in range(reps + 1):
                    r = {"method": method, "seed": seed, "rep": rep, "crop": None, "cave": None}
                    cpu, start = process_time(), perf_counter()
                    try:
                        air, costs = generate(method, seed)
                        r.update(gen_s=perf_counter() - start, cpu_s=process_time()-cpu, **costs)
                        mem = proc.memory_info()
                        r.update(rss_end_bytes=mem.rss, process_peak_bytes=getattr(mem, "peak_wset", None))
                        if list(air.shape) != cfg["shape_zyx"] or air.dtype != bool:
                            raise ValueError("Saída fora do contrato de ar booleano")
                        r["hash"] = voxel_hash(air)
                        if not rep:
                            r["mask"] = f"{method}-{seed}.npz"
                            np.savez_compressed(masks / r["mask"], bits=np.packbits(air))
                    except Exception as exc:
                        r.update(error=f"{type(exc).__name__}: {exc}", gen_s=perf_counter() - start)
                    f.write(json.dumps(r, allow_nan=False) + "\n")
    save_json(out / "concluido.json", {"coleta_sha256": sha256_file(out / "coleta.jsonl")})


if __name__ == "__main__":
    main()
