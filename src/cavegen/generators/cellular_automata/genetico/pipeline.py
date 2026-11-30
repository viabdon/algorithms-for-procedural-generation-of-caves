"""Executa as etapas de campos, busca e relatório do CA.

Use `uv run --locked poe ga --help`. Veja o README deste pacote.
"""
from __future__ import annotations

import argparse
from pathlib import Path

from cavegen.generators.cellular_automata.genetico import busca, campos, resultados
from cavegen.generators.cellular_automata.genetico.algoritmo import ConfiguracaoGA


def main(argv=None) -> Path:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--cavernas", nargs="+", metavar="CAVERNA",
                        help="nomes das cavernas da entrada (padrão: todas)")
    parser.add_argument("--forcar", action="store_true",
                        help="refaz todos os campos, mesmo os em dia")
    parser.add_argument("--metodo", choices=("genetico", "aleatoria"), default="genetico",
                        help="genetico: o algoritmo genético; aleatoria: a busca aleatória de "
                             "controle, que só sorteia (sem seleção nem cruzamento)")
    parser.add_argument("--orcamento", type=int, default=ConfiguracaoGA.orcamento)
    parser.add_argument("--populacao", type=int, default=ConfiguracaoGA.tamanho_populacao)
    parser.add_argument("--seed", type=int, default=0, help="semente da busca (não do CA)")
    parser.add_argument("--top", type=int, default=busca.TOP_PADRAO,
                        help="quantos melhores parâmetros listar no fim")
    parser.add_argument("--entrada", type=Path, default=campos.ENTRADA_DIR)
    parser.add_argument("--campos", type=Path, default=campos.CAMPOS_DIR)
    parser.add_argument("--saida", type=Path, default=busca.RESULTS_DIR,
                        help="pasta dos resultados")
    args = parser.parse_args(argv)

    print(f"\n== Etapa 2: campos (SDF com log x{campos.ESCALA_LOG:g}, sem limiar) ==")
    try:
        feitos = campos.preparar(args.cavernas, args.forcar, args.entrada, args.campos)
    except ValueError as erro:
        parser.error(str(erro))

    print("\n== Etapa 3: busca ==")
    destino = busca.main(["--cavernas", *feitos, "--metodo", args.metodo,
                          "--orcamento", str(args.orcamento), "--populacao", str(args.populacao),
                          "--seed", str(args.seed), "--top", str(args.top),
                          "--entrada", str(args.entrada), "--campos", str(args.campos),
                          "--saida", str(args.saida)])

    print("\n== Etapa 4: resultados ==")
    resultados.gerar(destino, imprimir=False)
    return destino

if __name__ == "__main__":
    main()
