"""Verifica alinhamento, aproveitamento e comparabilidade das métricas do benchmark."""

import csv
import ast
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np
import pytest

from cavegen.benchmark.final_cpu import window, first_geodes, weighted
from cavegen.benchmark.final_hybrid import generate
from cavegen.benchmark.final_report import distribution, structure, usable
from cavegen.benchmark.final_tables import build, fmt, label
from cavegen.generators.cellular_automata.genetico.ca import Caverna, rodar_ca
from cavegen.metrics.connectivity import largest_component
from cavegen.tools.ca_geodes.generator import gerar_caverna
from cavegen.training.gan_evaluation import (
    FEATURES, SCALE_FLOORS, compare_distributions, pattern_histogram,
)
from cavegen.training.reference_data import fit_gallery_air


def test_janela_da_parede_preserva_o_registro_do_ar():
    air = np.zeros((66, 64, 62), bool)
    air[30:33, 30:33, 30:33] = True
    fitted, w = fit_gallery_air(air, 64)
    assert np.array_equal(window(air, {"air_window": w}), fitted)
    with pytest.raises(ValueError):
        window(air[:, :, :-1], {"air_window": w})


def test_molde_conectado_mas_sem_espessura_falha_e_limpeza_recupera_bolsao():
    game = {"min_component_size": 64, "min_radius_voxels": 2}
    air = np.zeros((10, 10, 10), bool)
    air[1, 1:9, 1:9] = True
    assert not usable(structure(air), game)
    air[2:5, 1:5, 1:5] = True
    air[-1, -1, -1] = True
    assert not usable(structure(air), game)
    assert usable(structure(largest_component(air)), game)
    assert not usable(structure(np.ones_like(air)), game)


def test_escore_por_caverna_reproduz_o_escore_do_piloto():
    train = [np.random.default_rng(s).random((7, 7, 7)) < 0.25 for s in (1, 2, 3)]
    generated = [np.zeros_like(train[0]), train[1]]
    target = train[:1]
    def rows(items):
        return [{**structure(a), "_histogram": pattern_histogram(a)} for a in items]
    scale = np.maximum(np.std([[r[k] for k in FEATURES] for r in rows(train)], axis=0), SCALE_FLOORS)
    result = distribution(rows(generated), rows(target), scale)
    assert result["score"] == pytest.approx(compare_distributions(
        generated, target, train)["selection_score"])


def test_ablacao_de_geodos_reproduz_primeira_etapa():
    assert np.array_equal(first_geodes(0), gerar_caverna(0).primeiro)


def test_geracao_com_genes_fixos_reproduz_o_ca_usado_no_ajuste():
    field = np.ones((8, 8, 8), dtype=np.float32)
    genes = {"chance_inicial": 0.3, "sensibilidade": 9}
    expected = rodar_ca(genes, Caverna("controle", field, 1.5), 12, 3).final
    assert np.array_equal(weighted(field, {"genes": genes, "steps": 3}, 12), expected)


def test_hibrido_conserva_a_grade_e_mede_cada_etapa():
    first, times = generate("rw_sdf_ca_r3", 17)
    again, _ = generate("rw_sdf_ca_r3", 17)
    assert first.shape == (64, 64, 64) and first.dtype == bool
    assert np.array_equal(first, again)
    assert set(times) == {"rw_s", "sdf_s", "ca_s"}
    assert min(times.values()) > 0
    with pytest.raises(ValueError):
        generate("desconhecido", 17)


def test_tabelas_do_artigo_conservam_denominadores_e_classificacao_por_saida():
    folder = Path(__file__).resolve().parents[1] / "docs/auditoria/benchmark-final"
    with (folder / "saidas.csv").open(encoding="utf-8", newline="") as stream:
        samples = list(csv.DictReader(stream))
    tables = {key: data for key, _, _, data, _ in build(folder)}
    expected = {}
    for r in samples:
        counts = expected.setdefault(label(r["method"]), [0, 0, 0])
        counts[0] += 1
        counts[1] += r["raw_ok"] == "True"
        counts[2] += r["clean_ok"] == "True"
    assert {r[0]: [int(x) for x in r[1:4]] for r in tables["moldes"]} == expected
    assert fmt(None) == "—" and fmt(0, 1) == "0,0"


def test_tabela_entre_treinos_resume_checkpoints_com_pesos_iguais():
    folder = Path(__file__).resolve().parents[1] / "docs/auditoria/benchmark-final"
    with (folder / "metodos.csv").open(encoding="utf-8", newline="") as stream:
        methods = list(csv.DictReader(stream))
    table = next(rows for key, _, _, rows, _ in build(folder) if key == "entre-treinos")
    for column, variant in enumerate(("occupancy", "sdf"), start=1):
        scores = [float(r["score_macro"]) for r in methods
                  if r["method"].startswith(f"gan_{variant}_")]
        assert len(scores) == 3
        expected = f"{fmt(np.median(scores), 3)} [{fmt(min(scores), 3)}–{fmt(max(scores), 3)}]"
        assert table[-1][column] == expected


def notebook_cell(index):
    path = Path(__file__).resolve().parents[1] / "notebooks/colab/benchmark-final-t4.ipynb"
    payload = json.loads(path.read_text(encoding="utf-8"))
    return ast.parse("".join(payload["cells"][index]["source"]))


def test_pacote_pre_enviado_dispensa_widget_e_rejeita_hash_incorreto(tmp_path):
    cell = notebook_cell(1)
    checks = [node for node in cell.body if isinstance(node, ast.If)
              and ("archive" in ast.unparse(node.test))]
    assert len(checks) == 2
    program = compile(ast.Module(body=checks, type_ignores=[]), "<preparo-colab>", "exec")
    upload = Mock(side_effect=AssertionError("Widget solicitado na extensão"))
    archive = tmp_path / "pacote.zip"
    content = b"pacote enviado pela extensao"
    scope = {"archive": archive, "BROWSER_TRANSFERS": False, "sha256": hashlib.sha256,
             "bundle_hash": hashlib.sha256(content).hexdigest(),
             "files": SimpleNamespace(upload=upload)}
    with pytest.raises(FileNotFoundError, match="Upload to Colab"):
        exec(program, scope)
    archive.write_bytes(content)
    exec(program, scope)
    archive.write_bytes(b"outro pacote")
    with pytest.raises(ValueError, match="outro hash"):
        exec(program, scope)
    upload.assert_not_called()


def test_zip_existente_na_extensao_dispensa_download_web(tmp_path):
    cell = notebook_cell(2)
    download = Mock(side_effect=AssertionError("Download web solicitado na extensão"))
    scope = {"Path": Path, "RESULTS_DIR": str(tmp_path), "BROWSER_TRANSFERS": False,
             "files": SimpleNamespace(download=download)}
    exec(compile(cell, "<execucao-colab>", "exec"), scope)
    archive = tmp_path / "tcc-occupancy-29.zip"
    archive.write_bytes(b"resultado ja disponivel")
    scope["executar"]("occupancy", 29)
    assert archive.read_bytes() == b"resultado ja disponivel"
    download.assert_not_called()
