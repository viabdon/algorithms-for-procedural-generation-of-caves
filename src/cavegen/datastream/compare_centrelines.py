"""Run the matched Racine and Random Walk gallery experiments for the GAN fold."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
import json
from pathlib import Path
from time import perf_counter
from uuid import uuid4

from cavegen.datastream.crop_planner import propose_crops
from cavegen.datastream.gallery_crop import CropGeometryError, prepare_crop, process_crop
from cavegen.datastream.gallery_reports import find_report, replay_checks
from cavegen.datastream.junction_fallback import OUTCOMES, attempt_failed_crops
from cavegen.training.gallery_reference_data import audit_gallery_references


CONFIG = Path("configs/experiments/holdout_carste_centreline.json")
OUTPUT = Path("data/processed/experiments/holdout_carste_linha_central")
METHODS = ("racine", "random_walk")


def _read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path, data):
    pending = path.with_suffix(".tmp")
    pending.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    pending.replace(path)


def _checks(destination):
    summary = find_report(destination)
    if summary is None:
        return {}
    with summary.with_name("checks.csv").open(encoding="utf-8", newline="") as stream:
        return {row["check"]: row["passed"] == "True" for row in csv.DictReader(stream)
                if row["passed"]}


def _voxelize(path, spec, repository):
    row = {"crop_id": spec["crop_id"], "two_contours": all(s["polygon_uv"] for s in spec["sections"])}
    try:
        crop = prepare_crop(path, repository=repository)
    except CropGeometryError as error:
        return {**row, "outcome": error.outcome, "message": str(error)}
    except ValueError as error:
        return {**row, "outcome": "invalid_crop", "message": str(error)}

    try:
        run = (
            _read_json(crop.destination / "run.json")
            if crop.destination.exists() else process_crop(crop)
        )
    except CropGeometryError as error:
        return {**row, "outcome": error.outcome, "message": str(error),
                "checks": _checks(crop.destination)}
    replay_checks(crop.destination)
    return {
        **row,
        "outcome": run["method"],
        "closed": True,
        "shape_zyx": list(crop.shape_zyx),
        "checks": _checks(crop.destination),
        "repair_voxels": run["repair_voxels"],
        "auxiliary_cap_voxels": run["auxiliary_cap_voxels"],
        "air_voxels": run["air_voxels"],
        "seed_relocated": bool(run.get("seed_search", {}).get("selected_xyz")),
    }


def _run_case(output, method, survey, protocol, fold):
    key = f"{survey['cave']}/{survey['survey']}"
    case = output / method / key
    case.mkdir(parents=True, exist_ok=True)
    result_path = case / "resultado.json"
    plan_path = case / "entrada.json"
    plan = {
        **survey,
        "source": str(Path(survey["source"]).resolve(strict=True)),
        "centreline": str(Path(survey["centreline"]).resolve(strict=True)),
        "centreline_mode": "existing" if method == "racine" else method,
        "fold": fold["id"],
        "units": "m",
        "plan_id": method,
        "voxel_size": protocol["voxel_size"],
        "section_search_radius_voxels": protocol["section_search_radius_voxels"],
        "batch_size": protocol["batch_size"],
    }
    if plan_path.exists() and _read_json(plan_path) != plan:
        raise ValueError(f"Plano alterado desde a última execução em {case}. Use outra saída.")
    if result_path.exists():
        return _read_json(result_path)

    def progress(message):
        print(f"[{method}/{key}] {message}", flush=True)

    started = perf_counter()
    _write_json(plan_path, plan)
    split_file = case / "docs/auditoria/gan/splits.json"
    split_file.parent.mkdir(parents=True, exist_ok=True)
    _write_json(split_file, {"folds": [{"id": fold["id"], "groups": fold["groups"]}]})
    crops = case / "recortes"
    manifest_file = crops / "plan.json"
    manifest = (
        _read_json(manifest_file) if manifest_file.exists()
        else propose_crops(plan_path, crops, progress=lambda phase, n: progress(f"{phase}: {n:,}"))
    )
    progress(f"{manifest['proposed']} recortes propostos")
    rows, failures = [], []
    partial = case / "recortes.json"
    prior_rows = {r["crop_id"]: r for r in _read_json(partial)} if partial.exists() else {}
    for item in manifest["crops"]:
        path = crops / item["crop_id"] / "crop.json"
        spec = _read_json(path)
        spec["auxiliary_cap_radius_voxels"] = protocol["repair_radius_voxels"]
        spec["seed_search_radius_voxels"] = protocol["repair_radius_voxels"]
        _write_json(path, spec)
        row = prior_rows.get(item["crop_id"])
        if row is None:
            row = _voxelize(path, spec, case)
            _write_json(partial, [*rows, row])
            progress(f"{row['crop_id']}: {row['outcome']}")
        rows.append(row)
        if row["outcome"] in OUTCOMES:
            failures.append((path, row["outcome"]))

    closed = [row for row in rows if row.get("closed")]
    if closed:
        root = case / "data/processed/reference_sections"
        audit = audit_gallery_references(
            root, [f"{key}/{fold['id']}/{method}"],
            resolution=64, voxel_size=plan["voxel_size"], fit_air_grid=True,
        )
        _write_json(case / "reference_audit.json", audit)
        by_id = {record["crop_id"]: record for record in audit["records"]}
        for row in closed:
            audit_row = by_id[row["crop_id"]]
            row.update(gan_eligible=audit_row["eligible_proxy"], gan_issues=audit_row["issues"])

    junction_output = None
    junctions = {}
    if failures:
        junction_output = case / "juncoes"
        if junction_output.exists():
            junction_output = case / f"juncoes-{uuid4().hex[:8]}"
        report = attempt_failed_crops(failures, junction_output, progress=progress, recenter_axes=True)
        junctions = report["juncoes"]
        for record in junctions.values():
            if "volume" in record:
                replay_checks(junction_output / record["volume"])

    result = {
        "method": method, "cave": survey["cave"], "survey": survey["survey"],
        "partition": fold["groups"][survey["cave"]], "requested": manifest["requested"],
        "proposed": manifest["proposed"], "crops": rows,
        "junction_report": junction_output.relative_to(case).as_posix() if junction_output else None,
        "junction_outcomes": [record["resultado"] for record in junctions.values()],
        "elapsed_seconds": perf_counter() - started,
    }
    _write_json(result_path, result)
    progress(f"concluído: {len(closed)}/{len(rows)} fechados, "
             f"{sum(row.get('gan_eligible', False) for row in rows)} elegíveis")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=CONFIG)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--method", choices=METHODS, action="append")
    parser.add_argument("--jobs", type=int, default=1)
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error("--jobs precisa ser positivo")

    protocol = _read_json(args.config)
    splits = _read_json(Path(protocol["splits"]))
    fold = next(fold for fold in splits["folds"] if fold["id"] == protocol["fold"])
    if set(fold["groups"]) != {survey["cave"] for survey in protocol["surveys"]}:
        raise ValueError("O lote deve cobrir todas as cavernas do fold.")
    keys = [(survey["cave"], survey["survey"]) for survey in protocol["surveys"]]
    if len(set(keys)) != len(keys):
        raise ValueError("Cada levantamento deve aparecer uma única vez.")
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    snapshot = output / "protocolo.json"
    study = {"config": protocol, "splits_id": splits["splits_id"]}
    if snapshot.exists():
        if _read_json(snapshot) != study:
            raise ValueError("O protocolo mudou desde a última execução. Use outra saída.")
    else:
        _write_json(snapshot, study)
    jobs = [(output, method, survey, protocol, fold)
            for method in dict.fromkeys(args.method or METHODS) for survey in protocol["surveys"]]
    with ProcessPoolExecutor(max_workers=args.jobs) as executor:
        results = [executor.submit(_run_case, *job) for job in jobs]
        for result in results:
            result.result()
    print(f"Resultados em {output}", flush=True)


if __name__ == "__main__":
    main()
