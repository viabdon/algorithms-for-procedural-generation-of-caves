"""Reproduz as tabelas históricas de 30/11/2026, em Markdown e LaTeX."""

import argparse
import csv
from collections import defaultdict
from os.path import relpath
from pathlib import Path

import numpy as np

from cavegen.benchmark.final_cpu import ROOT

# "ca26" rotula as linhas da coleta de 30/11. O gerador foi removido do código.
NAMES = {"ca26": "CA26 histórico", "ca27": "CA27 sem guia", "rw_cena": "RW de cena",
         "rw_pontos": "RW de pontos (r=1,5)", "rw_pontos_r3": "RW de pontos (r=3)",
         "rw_sdf_ca_r15": "RW + SDF + CA (r=1,5)", "rw_sdf_ca_r3": "RW + SDF + CA (r=3)",
         "geodos_primeiro": "Geodos, primeiro CA", "geodos": "Geodos, fluxo completo",
         "flood_parede": "Flood fill, parede", "flood_fechado": "Flood fill, barreira fechada",
         "sdf_sinal": "Sinal do SDF", "sdf_ga": "CA + SDF, busca genética",
         "sdf_random": "CA + SDF, busca aleatória", "copia": "Cópia do treino",
         "solido": "Grade sólida"}
CAVES = {"archamps": "Archamps", "cascadedemotiers": "Cascade de Môtiers",
         "markovspodmol": "Markov Spodmol", "madeleine": "Madeleine",
         "rupt_du_puits": "Rupt du Puits", "vallorbe": "Vallorbe"}
HELD_OUT = ("madeleine", "rupt_du_puits", "vallorbe")


def label(key):
    if key.startswith("gan_"):
        _, representation, seed = key.split("_")
        return f"GAN {'ocupação' if representation == 'occupancy' else 'SDF'} ({seed})"
    return NAMES[key]


def fmt(value, digits=2, factor=1):
    if value in (None, ""):
        return "—"
    return f"{float(value)*factor:.{digits}f}".replace(".", ",")


def load(folder, name):
    with (folder / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def build(folder):
    methods = load(folder, "metodos.csv")
    refs = load(folder, "referencias.csv")
    caves = {(r["method"], r["cave"]): r for r in load(folder, "por-caverna.csv")}
    runs = load(folder, "treinos-t4.csv")
    # Ordem editorial estável, com controles junto aos braços de mesma entrada.
    ids = list(NAMES)[:9] + [r["method"] for r in methods if r["method"].startswith("gan_")]
    ids += ["copia", "solido", "flood_parede", "flood_fechado", "sdf_sinal", "sdf_ga", "sdf_random"]
    by_id = {r["method"]: r for r in methods}
    if set(ids) != set(by_id) or len(ids) != len(methods):
        raise ValueError("Cobertura incompleta de métodos na tabela do artigo")
    methods = [by_id[i] for i in ids]
    data, by_ref = [], defaultdict(list)
    for r in refs:
        by_ref[r["cave"]].append(r)
    for key, name in CAVES.items():
        rows = by_ref[key]
        def ref_range(col, factor):
            q = np.quantile([float(r[col])*factor for r in rows], [.05, .5, .95])
            return f"{fmt(q[1])} [{fmt(q[0])}–{fmt(q[2])}]"
        part = {"train":"Treino", "validation":"Validação", "test":"Teste"}[rows[0]["split"]]
        data.append([name, part, str(len(rows)), ref_range("open_ratio", 100), ref_range("dt_max", .16)])
    yield ("amostra", "Referências por caverna e partição",
           ["Caverna", "Partição", "n", "Ar (%)", "EDT máxima (m)"], data,
           "Mediana [P05–P95] entre recortes. Cada referência representa ar inferido na grade de 16 cm. A distância é entre centros de voxels.")
    game = [[label(r["method"]), r["n"], r["raw_ok"], r["clean_ok"],
             fmt(r["remove_p50"], 2, 100), r["games"]] for r in methods]
    yield ("moldes", "Rendimento de moldes estruturais antes e depois da limpeza",
           ["Método", "n", "Brutos úteis", "Limpos úteis", "Ar removido (%)", "Jogos"], game,
           "A limpeza conserva o maior componente por faces. Ar removido é a mediana entre saídas com ar. Um molde útil tem ar e sólido, um componente, pelo menos 64 voxels nesse componente e EDT máxima de dois voxels ou mais. Os números entre parênteses nas GANs indicam a semente de treino.")
    output = []
    for r in methods:
        if r["gen_p50"] == "":
            continue
        delay = f"{fmt(r['gen_p50'], 1, 1000)} [{fmt(r['gen_p05'], 1, 1000)}–{fmt(r['gen_p95'], 1, 1000)}]"
        output.append([label(r["method"]), "T4" if r["method"].startswith("gan_") else "CPU",
                       delay, fmt(r["volume_s"], 1), fmt(r["clean_p50"], 1, 1000)])
    yield ("custo", "Custo de geração e de limpeza por volume de 64³ voxels",
           ["Método", "Plataforma", "Geração (ms)", "Volumes/s", "Limpeza (ms)"], output,
           "Geração em mediana [P05–P95], com preparação do SDF quando o CA usa a parede observada. A inferência T4 inclui a transferência do campo ao host. A limpeza foi cronometrada na CPU local em todos os braços. Vazão é serial e exclui limpeza, avaliação e gravação.")
    data = []
    for r in methods:
        scores = [fmt(caves[r["method"], c].get("score"), 3) for c in HELD_OUT]
        data.append([label(r["method"]), *scores, fmt(r["score_macro"], 3), r["karst"]])
    yield ("carste", "Proximidade distribucional com as cavernas reservadas",
           ["Método", "Madeleine", "Rupt du Puits", "Vallorbe", "Média", "Carste"], data,
           "Escore adimensional, menor indica maior proximidade. Média simples entre as três cavernas (4, 3 e 8 recortes). A classificação usa o controle cíclico de cópia com o mesmo tamanho de lote por braço e caverna. Os dois flood fills, o sinal do SDF e os dois CAs ajustados conhecem a parede do recorte de teste. O escore avalia distribuições de forma. A fidelidade de reconstrução requer uma referência espacial independente.")
    conditioned = [by_id[k] for k in ("flood_parede", "flood_fechado", "sdf_sinal", "sdf_ga", "sdf_random")]
    data = [[label(r["method"]), r["n"], r["degenerate"], fmt(r["wall_p50"], 2, 100),
             f"{fmt(r['wall_p05'], 2, 100)}–{fmt(r['wall_p95'], 2, 100)}"] for r in conditioned]
    yield ("parede", "Consistência dos métodos condicionados com a parede de entrada",
           ["Método", "n", "Degeneradas", "Parede como ar (%)", "P05–P95 (%)"], data,
           "O denominador de cada saída é o número de voxels da parede medida na janela. A tabela apresenta a mediana e a faixa entre os percentis 5 e 95. Os controles determinísticos usam 15 recortes. Os dois CAs usam cinco sementes em cada um desses recortes.")
    data = [[label(r["method"]), fmt(r["unique_rate"], 1, 100), r["train_copies"],
             fmt(r["mean_pairwise_hamming"], 3, 100), fmt(r["nearest_p50"], 3, 100)]
            for r in methods if r["method"] not in ("flood_parede", "flood_fechado", "sdf_sinal", "sdf_ga", "sdf_random")]
    yield ("diversidade", "Diversidade e proximidade ao treino nos braços sem entrada do recorte",
           ["Método", "Únicas (%)", "Cópias", "Entre pares (%)", "Treino próximo (%)"], data,
           "Lote de 64 saídas. Cópias são identidades exatas de máscara. As duas distâncias medem a porcentagem da grade com valores diferentes. Entre pares é a média dos 2.016 pares e treino próximo é a mediana da menor distância aos 29 recortes de treino.")
    data = [[label(f"gan_{r['variant']}_{r['train_seed']}"), r["best_step"], fmt(r["validation_score"], 3),
             fmt(r["train_s"], 1), fmt(r["peak_cuda_bytes"], 1, 1/2**20)] for r in runs]
    yield ("treino", "Treinos verificados das redes na GPU T4",
           ["Modelo (semente)", "Passo escolhido", "Validação", "Treino (s)", "Pico (MiB)"], data,
           f"{len(runs)} de 6 treinos verificados. Cada treino completo tem 5.000 passos. A seleção usa Markov Spodmol. O tempo inclui validação e o pico corresponde à alocação do PyTorch registrada durante o treino.")
    variation = {(r["variant"], r["metric"]): r for r in load(folder, "entre-treinos.csv")}
    data = []
    for metric, title, digits, factor in (
        ("raw_rate", "Moldes brutos úteis (%)", 1, 100),
        ("clean_rate", "Moldes limpos úteis (%)", 1, 100),
        ("unique_rate", "Máscaras distintas (%)", 1, 100),
        ("gen_p50", "Inferência mediana (ms)", 1, 1000),
        ("score_macro", "Escore médio entre cavernas", 3, 1),
    ):
        row = [title]
        for variant in ("occupancy", "sdf"):
            record = variation[variant, metric]
            value = fmt(record["median"], digits, factor)
            if record["min"] != "":
                value += f" [{fmt(record['min'], digits, factor)}–{fmt(record['max'], digits, factor)}]"
            row.append(value)
        data.append(row)
    yield ("entre-treinos", "Variação entre os treinos das GANs",
           ["Medida", "Ocupação", "SDF"], data,
           "Mediana [mínimo–máximo] entre os treinos verificados de cada representação. Cada checkpoint tem o mesmo peso e usa as mesmas 64 sementes de geração. A faixa descreve a variação observada. Para o escore, valores menores indicam maior proximidade.")


def tex(text):
    return (str(text).replace("%", r"\%").replace("&", r"\&").replace("_", r"\_")
            .replace("³", r"\textsuperscript{3}").replace("—", "---").replace("–", "--"))



def markdown_link(title, target, output):
    try:
        href = Path(relpath(target, output)).as_posix()
    except ValueError:  # Unidades diferentes no Windows.
        href = target.resolve().as_uri()
    return f"[{title}](<{href}>)"


def main(argv=None):
    archive = ROOT / "docs/relatorios/historico"
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, default=ROOT / "docs/auditoria/benchmark-final")
    parser.add_argument("--output", type=Path, default=archive)
    args = parser.parse_args(argv)
    args.output.mkdir(parents=True, exist_ok=True)
    current = markdown_link("Auditoria da avaliação de 02/12",
                            ROOT / "docs/auditoria/benchmark-reconstrucao/README.md", args.output)
    sources = (
        ("Dados por saída", args.csv / "saidas.csv"),
        ("Protocolo", archive / "benchmark-final-protocolo.md"),
        ("Complemento dos híbridos", archive / "benchmark-final-complemento-rw.md"),
    )
    links = " · ".join(markdown_link(title, path, args.output) for title, path in sources)
    md = ["# Tabelas comparativas do benchmark final", "",
          f"> **Coleta histórica de 30/11/2026.** {current}.", "",
          f"Resultados históricos do fold `holdout_carste`. {links}", ""]
    latex = [r"% Coleta histórica de 30/11/2026. Requer booktabs e tabularx. Usar com \input.", ""]
    for key, title, headers, rows, note in build(args.csv):
        md.extend(["## " + title, "", "| " + " | ".join(headers) + " |",
                   "| " + " | ".join("---" for _ in headers) + " |"])
        md.extend("| " + " | ".join(row) + " |" for row in rows)
        md.extend(["", note, ""])
        latex.extend([r"\begin{table*}[tbp]", r"\centering", r"\small",
                      r"\caption{" + tex(title) + "}", r"\label{tab:cavernas-" + key + "}",
                      r"\begin{tabularx}{\linewidth}{@{}X" + "r" * (len(headers)-1) + "@{}}",
                      r"\toprule", " & ".join(map(tex, headers)) + r" \\", r"\midrule"])
        latex.extend(" & ".join(map(tex, row)) + r" \\" for row in rows)
        latex.extend([r"\bottomrule", r"\end{tabularx}", r"\par\smallskip",
                      r"\begin{minipage}{\linewidth}\footnotesize " + tex(note) + r"\end{minipage}",
                      r"\end{table*}", ""])
    for ext, lines in (("md", md), ("tex", latex)):
        (args.output / ("benchmark-final-tabelas." + ext)).write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
