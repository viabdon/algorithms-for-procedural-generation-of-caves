"""Inventário reproduzível dos símbolos que geram cada máscara do benchmark."""

import ast
from pathlib import Path
import sys

CA = "generators/cellular_automata/"
RW = "generators/random_walk/"
GAN_SCOPE = {
    "generators/gan_3d.py": "GAN3DGenerator.generate_field GAN3DGenerator.generate",
    "training/gan_models.py": "ModelConfig Generator3D initialize latent_for_seed",
    "training/gan_data.py": "decode_volume",
}
# Os imports gerais do pacote, ferramentas de inspeção, o treino e o ajuste não entram no escopo.
SCOPES = {
    "sdf_ga": {
        "benchmark/final_cpu.py": "field weighted",
        CA + "seeds.py": "generate_seed_matrix",
        CA + "generator.py": ("KERNEL_VIZINHANCA BorderTreatment ModoPeso preparar_peso iterate "
                              "aplicar_peso neighbor_counts aplicar_moldura"),
        "tools/flood_fill/__init__.py": "inundar",
        "tools/flood_fill/inundacao.py": ("VAZIO BORDA INTERNO KERNEL_FACES "
                                          "classificar_por_inundacao"),
        "tools/sdf/sdf.py": ("SINAL_INTERNO binarizar_borda distancia_ate_borda aplicar_sinal "
                             "sdf_da_superficie sdf_da_classificacao"),
        "sdf/manipulacao.py": "deslocar_zero manipular_sdf comprimir_log",
    },
    "rw_linha_central": {
        RW + "recorte.py": ("SCENE_PARAMETERS SCENE_UNITS_PER_VOXEL WAYPOINT_SPACERS RADIUS_RULES "
                            "RADIUS_RULE SECTION_SECTORS SECTION_MIN_SECTORS "
                            "SECTION_HALF_WIDTH_VOXELS WALL_MARGIN_VOXELS CropFrame WaypointWalk "
                            "section_radii crop_radius prepare_waypoints"),
        RW + "cena.py": "Grafo",
        RW + "caminhada.py": ("TOLERANCIA_UNITY MAXIMO_DE_PASSOS movimentos_com_meio_passo "
                              "movimento_ponderado iguais cortar_lacos caminhar gerar_caminhos"),
        RW + "voxelizacao.py": "RAIO_MINIMO escavar_trecho escavar_caminhos",
        "datastream/centreline.py": "Passage passage_paths passages_from_graph",
        "datastream/centreline_walk.py": ("COMPLETE WalkSettings Walk _unit _cap _rotation_to "
                                         "reverse _Route _sector_share walk_route"),
    },
    "gan_occupancy": GAN_SCOPE,
    "gan_sdf": GAN_SCOPE,
}


def imports(nodes):
    """Mapeia nomes importados aos pacotes de primeiro nível."""
    result = {}
    for node in nodes:
        if isinstance(node, ast.Import):
            result.update((a.asname or a.name.split(".")[0], a.name.split(".")[0]) for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            result.update((a.asname or a.name, node.module.split(".")[0]) for a in node.names)
    return result


def symbol(scope, name):
    first, _, rest = name.partition(".")
    for node in scope.body:
        if getattr(node, "name", None) == first:
            return symbol(node, rest) if rest else node
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == first
                                                for t in node.targets):
            return node
    raise ValueError(f"Símbolo ausente no escopo de contagem: {name}")


def module_footprint(path: Path, symbols: str) -> tuple[int, set[str]]:
    source = path.read_text(encoding="utf-8")
    lines = source.splitlines()
    tree = ast.parse(source)
    public_imports = imports(tree.body)
    active, docstrings, dependencies = set(), set(), set()
    for name in symbols.split():
        root = symbol(tree, name)
        start = min([root.lineno, *(d.lineno for d in getattr(root, "decorator_list", ()))])
        active.update(range(start, root.end_lineno + 1))
        deps = public_imports | imports(ast.walk(root))
        for node in ast.walk(root):
            if isinstance(node, ast.Name) and node.id in deps:
                dependencies.add(deps[node.id])
            if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and ast.get_docstring(node):
                doc = node.body[0]
                docstrings.update(range(doc.lineno, doc.end_lineno + 1))
    code = [lines[i - 1].strip() for i in active - docstrings]
    return sum(bool(line) and not line.startswith("#") for line in code), (
        dependencies - sys.stdlib_module_names - {"cavegen", "__future__"}
    )


def generation_footprint(root: Path) -> list[dict]:
    rows = []
    for name, scope in SCOPES.items():
        counts, packages = {}, set()
        for file, symbols in scope.items():
            counts[file], used = module_footprint(root / "src/cavegen" / file, symbols)
            packages.update(used)
        rows.append({"method": name, "generator_source_lines": sum(counts.values()),
                     "direct_dependencies": len(packages), "packages": ", ".join(sorted(packages)),
                     "source_lines_by_file": "; ".join(f"{file}:{n}" for file, n in counts.items())})
    return rows
