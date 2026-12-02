"""Exporta um PNG por máscara de reconstrução ou por realização do catálogo procedural."""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

import numpy as np

from cavegen.benchmark.final_cpu import CONFIG, ROOT, read_json, references, save_json
from cavegen.benchmark.final_report import write_csv
from cavegen.benchmark.reconstruction import DEFAULT_OUTPUT, read_csv
from cavegen.datastream.voxel_io import load_volume_npz
from cavegen.meshing.marching_cubes import volume_to_mesh
from cavegen.training.reference_data import gallery_training_air, read_reference, voxel_hash

RAW_COLOR = "#51c4de"
LABELS = {
    "rw_linha_central": "Random Walk por linha central", "sdf_ga": "CA guiado por SDF + GA",
    "gan_occupancy": "GAN de ocupação", "gan_sdf": "GAN SDF",
    "ca26": "CA com 26 vizinhos", "ca27": "CA com 27 células",
    "rw_pontos": "RW de pontos sorteados, raio 1,5", "rw_pontos_r3": "RW de pontos sorteados, raio 3",
    "rw_sdf_ca_r15": "RW + SDF + CA, raio 1,5", "rw_sdf_ca_r3": "RW + SDF + CA, raio 3",
    "geodos_primeiro": "Geodos antes das ligações", "geodos": "Geodos ligados com CA guiado",
}


def render(air: np.ndarray, path: Path, title: str, reference_air: np.ndarray | None = None):
    """Mostra a malha de ar e três planos na mesma grade da saída."""
    from matplotlib.colors import ListedColormap
    from matplotlib.figure import Figure

    fig = Figure(figsize=(10, 3.5), facecolor="#101923")
    fig.subplots_adjust(left=0.02, right=0.98, bottom=0.13, top=0.76, wspace=0.10)
    fig.text(0.035, 0.93, title, color="#f3f6fa", fontsize=14, weight="bold")
    legend = "Azul = ar gerado"
    if reference_air is not None:
        legend += "     Ocre = ar de referência     Claro = interseção"
    fig.text(0.035, 0.85, legend, color="#bcc9d6", fontsize=9)

    view = fig.add_subplot(1, 4, 1, projection="3d")
    view.set_facecolor(fig.get_facecolor())
    if air.any() and not air.all():
        vertices, faces, _, _ = volume_to_mesh(np.pad(air, 1))
        z, y, x = vertices.T - 1
        view.plot_trisurf(x, y, z, triangles=faces, color=RAW_COLOR,
                          linewidth=0, antialiased=False)
    else:
        view.text2D(0.1, 0.5, "Grade toda de ar" if air.any() else "Sem voxels de ar",
                    color="#bcc9d6", transform=view.transAxes)
    for axis, size in zip("xyz", air.shape[::-1]):
        getattr(view, f"set_{axis}lim")((-0.5, size - 0.5))
    view.set_box_aspect(air.shape[::-1])
    view.view_init(elev=25, azim=-57)
    view.set_axis_off()
    view.set_title("Volume gerado", color="#f3f6fa", fontsize=10)

    tiles = air.astype(np.uint8)
    occupied = air
    if reference_air is not None:
        tiles += 2 * reference_air.astype(np.uint8)
        occupied = air | reference_air
    palette = ListedColormap(["#192633", RAW_COLOR, "#d39c56", "#f2efd6"])
    for axis, name in enumerate("ZYX"):
        section = fig.add_subplot(1, 4, axis + 2)
        other_axes = tuple(i for i in range(3) if i != axis)
        area = occupied.sum(axis=other_axes)
        index = int(np.argmax(area)) if area.any() else air.shape[axis] // 2
        section.imshow(tiles.take(index, axis), cmap=palette,
                       interpolation="nearest", origin="lower", vmin=0, vmax=3)
        section.set_xlabel(["X", "X", "Y"][axis], color="#bcc9d6", fontsize=9)
        section.set_ylabel(["Y", "Z", "Z"][axis], color="#bcc9d6", fontsize=9)
        section.set_xticks([])
        section.set_yticks([])
        section.set_title(f"{name} = {index}", color="#f3f6fa", fontsize=10)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=120)


def reconstruction_images(results: Path, gans: Path, output: Path) -> None:
    from cavegen.benchmark.final_t4 import collect_t4

    cfg, manifest = references()
    targets = {r["path"]: r for r in manifest if r["split"] == "test"}
    targets = {p: gallery_training_air(read_reference(ROOT / cfg["reference_root"] / p)[0], r)
               for p, r in targets.items()}
    historic, _, _, missing = collect_t4(cfg, gans, allow_missing_pilot=True)
    historic = {(r["method"], str(r["seed"])): air for r, air in historic}
    indexed = []
    for row in read_csv(results / "saidas.csv"):
        method, seed = row["method"], row["seed"]
        item = {"method": method, "train_seed": row["train_seed"], "seed": seed,
                "crop": row["crop"], "hash": row["hash"]}
        if row["source"] == "cpu_recoleta":
            if row.get("error"):
                indexed.append({**item, "status": "falha_na_geracao"})
                continue
            mask = results / "mascaras" / row["mask"]
            if not mask.is_file():
                indexed.append({**item, "status": "mascara_ausente"})
                continue
            with np.load(mask, allow_pickle=False) as data:
                air = np.unpackbits(data["bits"], count=int(np.prod(cfg["shape_zyx"])))
                air = air.reshape(cfg["shape_zyx"]).astype(bool)
            relative = Path(method) / mask.with_suffix(".png").name
            title = f"{LABELS[method]} · {row['cave']} · {Path(row['crop']).parents[1].name} · semente {seed}"
            target = targets[row["crop"]]
        elif row["source"] == "t4_historico":
            checkpoint = f"{method}_{row['train_seed']}"
            air = historic.get((checkpoint, seed))
            if air is None:
                indexed.append({**item, "status": "mascara_ausente"})
                continue
            relative = Path(method) / f"treino-{row['train_seed']}" / f"semente-{int(seed):02}.png"
            title = f"{LABELS[method]} · treino {row['train_seed']} · semente {seed}"
            target = None
        else:
            raise ValueError(f"Origem desconhecida na coleta: {row['source']}")
        if voxel_hash(air) != row["hash"]:
            raise ValueError(f"A máscara de {relative} difere do hash da coleta.")
        render(air, output / relative, title, target)
        indexed.append({**item, "status": "png", "image": relative.as_posix()})

    write_csv(output / "indice.csv", indexed)
    summary = {"total": len(indexed), "status": dict(Counter(r["status"] for r in indexed)),
               "arquivos_t4_ausentes": missing}
    save_json(output / "cobertura.json", summary)
    print(summary)


def catalog_images(first: int, last: int, output: Path) -> None:
    import json

    from cavegen.benchmark.final_hybrid import generate
    from cavegen.generators.cellular_automata import generate_cellular_automata
    from cavegen.tools.ca_geodes.generator import gerar_caverna
    from cavegen.tools.random_walk_points.generator import escavar_rede, gerar_rede

    ca26 = json.loads(read_json(CONFIG))["ca26"]
    rows = []
    for seed in range(first, last + 1):
        geodes = gerar_caverna(seed)
        examples = {"ca26": generate_cellular_automata(seed=seed, **ca26).data,
                    "rw_pontos": escavar_rede(gerar_rede(seed), 64, 1.5)[0],
                    "geodos_primeiro": geodes.primeiro, "geodos": geodes.final}
        for name in ("ca27", "rw_pontos_r3", "rw_sdf_ca_r15", "rw_sdf_ca_r3"):
            examples[name] = generate(name, seed)[0]
        for name, air in examples.items():
            relative = Path(name) / f"semente-{seed:02}.png"
            render(air.astype(bool), output / relative, f"{LABELS[name]} · semente {seed}")
            rows.append({"experiment": name, "seed": seed, "image": relative.as_posix()})
    write_csv(output / "indice.csv", rows)
    print(f"{len(rows)} imagens procedurais em {output}")


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="front", required=True)
    science = commands.add_parser("reconstrucao", help="Exporta as máscaras do benchmark de carste")
    science.add_argument("--results", type=Path, default=DEFAULT_OUTPUT)
    science.add_argument("--gans", type=Path, default=ROOT / "results/gans")
    science.add_argument("--output", type=Path, required=True)
    catalog = commands.add_parser("procedurais", help="Exporta exemplos do catálogo para jogos")
    catalog.add_argument("--first-seed", type=int, default=0)
    catalog.add_argument("--last-seed", type=int, default=0)
    catalog.add_argument("--output", type=Path, required=True)
    single = commands.add_parser("volume", help="Exporta um Volume3D NPZ avulso")
    single.add_argument("--input", type=Path, required=True)
    single.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.front == "volume":
        volume = load_volume_npz(args.input)
        render(volume.data, args.output, args.input.stem)
        return
    if args.front == "procedurais" and not 0 <= args.first_seed <= args.last_seed:
        parser.error("O intervalo de sementes deve ser crescente e não negativo.")
    args.output.mkdir(parents=True, exist_ok=False)
    if args.front == "reconstrucao":
        reconstruction_images(args.results, args.gans, args.output)
    else:
        catalog_images(args.first_seed, args.last_seed, args.output)


if __name__ == "__main__":
    main()
