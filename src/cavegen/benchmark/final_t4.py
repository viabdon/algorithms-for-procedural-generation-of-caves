"""Confere saídas da T4 sem carregar modelos ou executar redes nesta máquina."""

import hashlib
import io
import json
from pathlib import Path
import zipfile

import numpy as np

from cavegen.benchmark.final_cpu import ROOT
from cavegen.training.reference_data import canonical_hash, voxel_hash


def require(condition, what):
    if not condition:
        raise ValueError(f"Coleta incompatível com o protocolo: {what}")


def read_run(folder, cfg, variant, seed, published):
    def load(name):
        return json.loads((folder / name).read_text(encoding="utf-8"))

    def lines(name):
        return [json.loads(line) for line in (folder / name).read_text(encoding="utf-8").splitlines()]

    config = json.loads((ROOT / f"configs/gan/{variant}64.json").read_text(encoding="utf-8"))
    config["seed"] = seed
    run, state = load("run.json"), load("status.json")
    prov = run["provenance"]
    require(run["config"] == config and prov["fold"] == cfg["fold"] and
            prov["splits_id"] == cfg["splits_id"] and
            run["splits"] == json.loads((ROOT / cfg["splits"]).read_text(encoding="utf-8"))
            and prov["code_sha256"] == cfg["archived_code_sha256"], "configuração e fold")
    require(prov["environment"]["device"] == "cuda" and "T4" in prov["environment"]["gpu"]
            and prov["voxel_size"] == cfg["voxel_size_m"], "plataforma e escala")
    require(state["status"] == "step_budget" and state["step"] == config["steps"] and
            state["failure"] is None, "treino incompleto")
    losses, validation = lines("losses.jsonl"), lines("validation.jsonl")
    require([x["step"] for x in losses] == list(range(1, config["steps"] + 1)) and
            all(np.isfinite([x["g_loss"], x["d_loss"]]).all() for x in losses), "perdas do treino")
    v_seeds = list(range(config["validation_seed_start"],
                         config["validation_seed_start"] + config["validation_count"]))
    require([x["step"] for x in validation] ==
            list(range(config["validation_interval"], config["steps"] + 1, config["validation_interval"]))
            and all(x["seeds"] == v_seeds and np.isfinite(x["selection_score"]) for x in validation),
            "seleção na validação")
    best = min(validation, key=lambda x: x["selection_score"])
    with (folder / "best.pt").open("rb") as stream:
        digest = hashlib.sha256()
        for block in iter(lambda: stream.read(1048576), b""):
            digest.update(block)
    checkpoint = digest.hexdigest()
    evaluation = folder / ("test_a39d10cd6732" if seed == 17 else "teste")
    raw = (evaluation / "evaluation.json").read_bytes()
    e = json.loads(raw)
    seeds = list(range(cfg["free_seeds"][0], cfg["free_seeds"][1] + 1))
    if seed == 17:
        require(published["checkpoint_sha256"] == checkpoint and
                hashlib.sha256(raw).hexdigest() == published["evaluation_sha256"], "arquivos do piloto")
    require(e["provenance"] == prov and e["backend"] == "cuda" and e["threshold"] == config["threshold"]
            and e["training_step"] == best["step"] and state["best_score"] == best["selection_score"]
            and e["checkpoint_sha256"] == checkpoint and not e["validation_seed_overlap"]
            and e["seeds_id"] == canonical_hash(e["seeds"]), "checkpoint, avaliação ou sementes")
    require(e["seeds"] == (list(range(256)) + [65535, 2**32-1, 2**63-1] if seed == 17 else seeds)
            and len(e["inference_seconds_per_seed"]) == len(e["seeds"]), "ordem das inferências")
    rows = []
    for s in seeds:
        with np.load(io.BytesIO((evaluation / f"seed_{s}.npz").read_bytes())) as f:
            data, meta = f["data"], json.loads(str(f["metadata"]))
        with np.load(io.BytesIO((evaluation / f"seed_{s}.field.npz").read_bytes())) as f:
            field, field_meta = f["field"], json.loads(str(f["metadata"]))
        require(field_meta == {**meta, "semantic": "continuous_generated_field"} and
                meta["semantic"] == "true_means_cave_air" and meta["seed"] == s and
                meta["provenance"] == prov and meta["checkpoint_sha256"] == checkpoint and
                meta["training_step"] == best["step"] and meta["backend"] == "cuda" and
                meta["model_config"] == config["model"] and meta["threshold"] == config["threshold"]
                and meta["axis_order"] == "ZYX" and meta["voxel_size"] == cfg["voxel_size_m"],
                f"metadados da semente {s}")
        air = field >= config["threshold"] if variant == "occupancy" else field > 0
        require(list(data.shape) == cfg["shape_zyx"] and np.isfinite(field).all()
                and np.array_equal(air, data), f"campo e máscara da semente {s}")
        duration = e["inference_seconds_per_seed"][e["seeds"].index(s)]
        require(np.isfinite(duration) and duration > 0, "tempo de inferência")
        rows.append(({"method": f"gan_{variant}_{seed}", "seed": s, "gen_s": duration,
                      "hash": voxel_hash(air), "rep": 0}, air))
    repetitions = []
    if seed != 17:
        extra = load("repeticoes.json")
        require(extra["bundle_sha256"] == cfg["archived_bundle_sha256"] and extra["seed"] == 0
                and extra["first_hash"] == rows[0][0]["hash"] and len(extra["repetitions"]) == 2,
                "repetições T4")
        repetitions = [{"method": rows[0][0]["method"], "seed": 0, "rep": i,
                        "hash": r["hash"], "gen_s": r["seconds"],
                        "matches": r["hash"] == extra["first_hash"]}
                       for i, r in enumerate(extra["repetitions"], start=1)]
    return rows, {"variant": variant, "train_seed": seed, "experiment": prov["experiment_id"],
                  "environment": prov["environment"], "checkpoint": checkpoint,
                  "evaluation_sha256": hashlib.sha256(raw).hexdigest(), "best_step": best["step"],
                  "validation_score": best["selection_score"], "train_s": state["elapsed_seconds"],
                  "peak_cuda_bytes": max(r["peak_cuda_bytes"] for r in losses)}, repetitions


def collect_t4(cfg, base, *, allow_missing_pilot=False):
    results, info, repetitions, missing = [], [], [], []
    published = json.loads((ROOT / "docs/auditoria/gan/holdout_carste/piloto-semente-17.json"
                            ).read_text(encoding="utf-8"))["models"]
    for variant in ("occupancy", "sdf"):
        for seed in cfg["train_seeds_gan"]:
            relative = f"gan_{variant}_64/{cfg['fold']}/train_seed_{seed}"
            if seed == 17:
                paths = list(Path(base).glob(f"*/gan_runs/{relative}/run.json"))
                if allow_missing_pilot and not paths:
                    missing.append(f"piloto/{relative}")
                    continue
                require(len(paths) == 1, f"origem do piloto {variant}")
                data = read_run(paths[0].parent, cfg, variant, seed, published[variant])
            else:
                path = Path(base) / f"tcc-{variant}-{seed}.zip"
                if not path.exists():
                    missing.append(path.name)
                    continue
                with zipfile.ZipFile(path) as z:
                    data = read_run(zipfile.Path(z, relative + "/"), cfg, variant, seed, None)
            rows, run, reps = data
            results.extend(rows)
            info.append(run)
            repetitions.extend(reps)
    return results, info, repetitions, missing
