"""Empacota o código e os voxels de referência para envio privado ao Colab."""

from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import zipfile

from cavegen.training.reference_data import sha256_file, verify_splits


def build_bundle(repository: str | Path, output: str | Path, *,
                 reference_root: str | Path = "data/processed/references",
                 splits_path: str | Path = "docs/auditoria/gan/splits.json",
                 fold: str | None = None) -> Path:
    repository, output = Path(repository).resolve(), Path(output).resolve()
    reference_root = (repository / reference_root).resolve()
    splits_path = (repository / splits_path).resolve()
    root_name = reference_root.relative_to(repository).as_posix()
    splits_name = splits_path.relative_to(repository).as_posix()
    splits = json.loads(splits_path.read_text(encoding="utf-8"))
    fold_ids = [entry["id"] for entry in splits["folds"]]
    if not fold_ids:
        raise ValueError("The partition manifest contains no folds")
    preferred_fold = "holdout_indian_tunnel"
    default_fold = fold or (preferred_fold if preferred_fold in fold_ids else fold_ids[0])
    audit_path = splits_path.with_name("reference_audit.json")
    audit_name = audit_path.relative_to(repository).as_posix() if audit_path.is_file() else None
    dataset = json.dumps({"reference_root": root_name, "splits": splits_name, "fold": default_fold,
                          "audit": audit_name}, indent=2).encode()

    selected = {repository / name for name in ("pyproject.toml", "README.md")}
    selected.add(splits_path)
    if audit_path.is_file():
        selected.add(audit_path)
    selected.update(p for p in (repository / "src").rglob("*.py") if p.is_file())
    for directory in ("configs/gan", "docs/auditoria/gan", "notebooks/colab"):
        selected.update(p for p in (repository / directory).rglob("*") if p.is_file()
                        and "__pycache__" not in p.parts and p.suffix not in (".pyc", ".zip"))
    for fold_id in ([fold] if fold is not None else fold_ids):
        for row in verify_splits(splits, reference_root, fold_id):
            path = reference_root / row["path"]
            selected.add(path)
            selected.update(path.with_name(name) for name in row.get("gallery_evidence", {}))
    if root_name == "data/processed/references" and splits_name == "docs/auditoria/gan/splits.json":
        selected.update(p for p in reference_root.rglob("*") if p.is_file() and p.suffix != ".zip")
    selected.update(repository / path for path in ("docs/relatorios/historico/plano-redes-neurais.md",
                                                   "docs/relatorios/complementares/plano-reconstrucao-secoes.md",
                                                   "docs/planejamento-recortes-voxelizacao.md",
                                                   "docs/relatorios/historico/resumo-gargalo-gan.md",
                                                   "docs/preparacao-volumes.md",
                                                   "data/processed/README.md",
                                                   "docs/auditoria/origem_nuvens.csv"))
    for name in ("docs/relatorios/escrita/inventario-gan-holdout-carste.md",
                 "docs/relatorios/historico/verificacao.md", "src/cavegen/tools/README.md"):
        path = repository / name
        if path.is_file():
            selected.add(path)
    if output in selected:
        raise ValueError("Bundle must not include itself")
    if output.exists():
        raise FileExistsError(output)
    manifest = {p.relative_to(repository).as_posix(): sha256_file(p) for p in sorted(selected)}
    manifest["bundle_dataset.json"] = sha256(dataset).hexdigest()
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(selected):
            archive.write(path, path.relative_to(repository).as_posix())
        archive.writestr("bundle_dataset.json", dataset)
        archive.writestr("bundle_manifest.json", json.dumps(manifest, indent=2) + "\n")
    return output


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", default=".")
    parser.add_argument("--output", default="data/processed/gan_colab_bundle.zip")
    parser.add_argument("--reference-root", default="data/processed/references")
    parser.add_argument("--splits", default="docs/auditoria/gan/splits.json")
    parser.add_argument("--fold", help="Package just this fold and select it in the notebook")
    args = parser.parse_args(argv)
    print(build_bundle(args.repository, args.output, reference_root=args.reference_root,
                       splits_path=args.splits, fold=args.fold))


if __name__ == "__main__":
    main()
