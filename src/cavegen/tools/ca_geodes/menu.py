"""Menu de terminal do experimento, como o do CA e o da random_walk_points.

Gera a caverna a partir dos geodos do CA e plota a progressão das etapas.
"enter = X" significa que apertar enter sem digitar nada aceita o valor X.

    uv run python -m cavegen.tools.ca_geodes.menu
"""
from cavegen.generators.cellular_automata.menu import explicar, perguntar
from cavegen.metrics.connectivity import connected_components
from cavegen.tools.ca_geodes.generator import (
    ACRESCIMO_RAIO_PADRAO,
    ESCALA_RAIO_PADRAO,
    ITERACOES_PADRAO,
    LADO_PADRAO,
    PROPORCAO_PADRAO,
    SENSIBILIDADE_PADRAO,
)
from cavegen.tools.ca_geodes.plot import MODOS, plotar_resultado
from cavegen.tools.ca_geodes.results import (
    load_result,
    load_result_info,
    run_and_save,
    used_result_ids,
)
from cavegen.tools.random_walk_points.generator import DESCIDA, PESO_ANGULO_PADRAO

SEED_PADRAO = 1
LADO_MINIMO = 16
LADO_MAXIMO = 256
FAIXA_PROPORCAO = (0.01, 0.99)
FAIXA_SENSIBILIDADE = (0, 27)
FAIXA_ITERACOES = (1, 200)
FAIXA_ESCALA = (0.0, 10.0)
FAIXA_ACRESCIMO = (0.0, 10.0)
FAIXA_PESO_ANGULO = (0.0, 1.0)

EXPLICACAO_MODOS = {
    "progressao": "as 6 etapas na mesma figura, com um controle deslizante",
    "final": "caverna final: borda translucida, interno opaco",
}

def gerar():
    """
        Pergunta os parâmetros, gera a caverna e grava o resultado.
    """
    print("\n--- Gerar uma caverna a partir dos geodos ---")

    explicar(
        "Seed",
        ("Semente de tudo: matriz inicial do CA e divisao em source e target.",
        "A mesma seed com os mesmos parametros da sempre a mesma caverna."),
        faixa="0 ou mais", tipico="1",
    )
    seed = perguntar("seed", SEED_PADRAO, int, minimo=0)

    explicar(
        "Proporcao inicial",
        ("Chance de cada celula da matriz inicial nascer vazia.",
        "E o que mais muda a quantidade de geodos: com s=10 e 12 iteracoes,",
        "0.20 da ~3 geodos, 0.22 da ~23 e 0.25 da ~109; com 0.18 o CA apaga tudo.",
        "Com muitos geodos os tuneis ficam perto demais e a caverna vira um bloco."),
        faixa=f"{FAIXA_PROPORCAO[0]:g} a {FAIXA_PROPORCAO[1]:g}", tipico="0.21 a 0.23",
    )
    proporcao = perguntar("proporcao", PROPORCAO_PADRAO, float, *FAIXA_PROPORCAO)

    explicar(
        "Tamanho do lado",
        ("Lado do cubo, em voxels.",),
        faixa=f"{LADO_MINIMO} a {LADO_MAXIMO}", tipico=f"{LADO_PADRAO}",
    )
    lado = perguntar("tamanho", LADO_PADRAO, int, minimo=LADO_MINIMO, maximo=LADO_MAXIMO)

    explicar(
        "Primeiro CA (borda zeros)",
        ("Sensibilidade e iteracoes do CA que gera os geodos.",
        "A configuracao padrao e a do resultado 17 do CA."),
        faixa=f"sensibilidade {FAIXA_SENSIBILIDADE[0]} a {FAIXA_SENSIBILIDADE[1]}",
        tipico="10 e 12",
    )
    sensibilidade = perguntar("sensibilidade", SENSIBILIDADE_PADRAO, int, *FAIXA_SENSIBILIDADE)
    iteracoes = perguntar("iteracoes", ITERACOES_PADRAO, int, *FAIXA_ITERACOES)

    explicar(
        "Raio dos tuneis",
        ("raio = escala * SDF maximo do geodo + acrescimo, em cada ponta do tunel.",
        "O tunel afina em linha reta do raio de um geodo ao do outro.",
        "O SDF maximo tipico e 1: o padrao da raio 2.5; 1.5 ja fica fino demais",
        "e 4 fica mais grosso que os proprios geodos."),
        faixa=f"escala {FAIXA_ESCALA[0]:g} a {FAIXA_ESCALA[1]:g}, "
              f"acrescimo {FAIXA_ACRESCIMO[0]:g} a {FAIXA_ACRESCIMO[1]:g}",
        tipico="1 e 1.5",
    )
    while True:
        escala_raio = perguntar("escala", ESCALA_RAIO_PADRAO, float, *FAIXA_ESCALA)
        acrescimo_raio = perguntar("acrescimo", ACRESCIMO_RAIO_PADRAO, float, *FAIXA_ACRESCIMO)
        if acrescimo_raio > 0:
            break
        print("    com acrescimo 0, um geodo sem interno daria tunel de raio 0.")

    explicar(
        "Peso do angulo no veio central",
        ("O veio central escolhe o proximo no pela menor nota:",
        "peso * angulo/90 + (1 - peso) * distancia/maior distancia."),
        faixa=f"{FAIXA_PESO_ANGULO[0]:g} a {FAIXA_PESO_ANGULO[1]:g}", tipico="0.5",
    )
    peso_angulo = perguntar("peso do angulo", PESO_ANGULO_PADRAO, float, *FAIXA_PESO_ANGULO)

    explicar(
        "Segundo CA (borda nearest, peso completo)",
        ("Parte dos geodos com os tuneis ja escavados, com o SDF cru deles como peso.",
        "Por padrao usa a mesma sensibilidade e as mesmas iteracoes do primeiro CA.",
        "Sensibilidade MENOR espalha vazio; MAIOR limpa, mas pode partir os tuneis."),
        faixa=f"sensibilidade {FAIXA_SENSIBILIDADE[0]} a {FAIXA_SENSIBILIDADE[1]}",
        tipico="as do primeiro CA",
    )
    sensibilidade_segundo = perguntar("sensibilidade", sensibilidade, int, *FAIXA_SENSIBILIDADE)
    iteracoes_segundo = perguntar("iteracoes", iteracoes, int, *FAIXA_ITERACOES)

    explicar(
        "Tuneis na matriz inicial do segundo CA",
        ("1 escava os tuneis antes do segundo CA (regra atual).",
        "0 deixa os tuneis so no peso (regra do resultado 004): o tunel precisa",
        "ser grosso (raio 2 * SDF + 2) e o segundo CA precisa de ~40 iteracoes."),
        faixa="0 ou 1", tipico="1",
    )
    tuneis_na_inicial = bool(perguntar("tuneis na inicial", 1, int, 0, 1))

    print("\n  gerando...")
    try:
        destino = run_and_save(seed, proporcao, lado, sensibilidade, iteracoes,
                               sensibilidade_segundo, iteracoes_segundo,
                               escala_raio, acrescimo_raio, peso_angulo,
                               tuneis_na_inicial=tuneis_na_inicial)
    except ValueError as erro:
        print(f"  nao deu para gerar: {erro}")
        return
    resumir_resultado(int(destino.stem[-3:]))

def resumir_resultado(result_id: int):
    """
        Mostra o que cada etapa produziu e o tamanho da caverna final.
        result_id: número do resultado gravado por run_and_save.
    """
    dados = load_result(result_id)
    caverna = dados["caverna"]
    rede, geodos = caverna.rede, caverna.geodos
    total = dados["size"] ** 3
    vazios = int(caverna.final.sum())
    _, pedacos_alvo = connected_components(caverna.primeiro | caverna.tuneis, connectivity=6)
    rotulos, pedacos = connected_components(caverna.final, connectivity=6)
    descidas = sum(c.etapa == DESCIDA for c in rede.caminhos)
    atravessam = sum(bool(a) for a in caverna.atravessados)
    no_mesmo = [rotulos[tuple(geodos.centros[no])] for no in rede.nos]
    maior_grupo = max((no_mesmo.count(r) for r in set(no_mesmo) if r), default=0)

    print(f"\n  resultado gravado: result_{result_id:03d}.npz (seed_{dados['seed_id']:03d}.npz)")
    print(f"  geodos: {len(geodos)} ({int((geodos.sdf_max <= 0).sum())} sem interno), "
          f"SDF maximo de {geodos.sdf_max.min():.2f} a {geodos.sdf_max.max():.2f}")
    print(f"  rede: {len(rede.nos)} nos em {len(set(rede.veio_de.values()))} veios, "
          f"{len(rede.excluidos)} targets isolados")
    print(f"  veio central: {len(rede.central_nos)} nos, {descidas} descidas novas; "
          f"{len(rede.soltos)} veios soltos ligados")
    print(f"  tuneis: {len(rede.caminhos)}, {atravessam} cruzam outro geodo; "
          f"geodos + tuneis em {pedacos_alvo} pedacos")
    print(f"  final: {vazios}/{total} vazios ({100 * vazios / total:.2f}%), {pedacos} pedacos; "
          f"{maior_grupo} de {len(rede.nos)} nos da rede no mesmo pedaco")

def escolher_resultado():
    """
        Lista os resultados gravados com seus parâmetros e devolve o escolhido, ou None.
    """
    disponiveis = used_result_ids()
    if not disponiveis:
        return None

    print("\n  Resultados gravados:")
    for numero in sorted(disponiveis):
        info = load_result_info(numero)
        print(f"    {numero:03d}  seed {info['seed']:<4d} p={info['proporcao']:g}  "
              f"{info['size']}^3  CA1 s={info['sensibilidade']} it={info['iteracoes']}  "
              f"CA2 s={info['sensibilidade_segundo']} it={info['iteracoes_segundo']}  "
              f"raio={info['escala_raio']:g}*sdf+{info['acrescimo_raio']:g}  "
              f"ang={info['peso_angulo']:g}  CA2 parte de {info['inicial_segundo']}")

    while True:
        escolha = perguntar("resultado", max(disponiveis), int)
        if escolha in disponiveis:
            return escolha

        print("    numero fora da lista acima.")

def escolher_modo() -> str:
    """
        Explica cada figura e devolve a escolhida.
    """
    explicar("Figura", ("Define o que a figura mostra.",))
    for numero, modo in enumerate(MODOS, start=1):
        print(f"    {numero}) {modo:11s} - {EXPLICACAO_MODOS[modo]}")

    escolha = perguntar("figura", 1, int, minimo=1, maximo=len(MODOS))
    return MODOS[escolha - 1]

def plotar():
    """
        Monta a figura de um resultado gravado e imprime o link do HTML.
    """
    print("\n--- Plotar um resultado ---")

    result_id = escolher_resultado()
    if result_id is None:
        print("  Nenhum resultado gravado ainda. Use a opcao 1 primeiro.")
        return

    modo = escolher_modo()
    print("\n  montando a figura...")
    destino = plotar_resultado(result_id, modo)
    print("  copie este caminho no navegador:")
    print(f"    {destino}")

OPCOES = {
    "1": ("Gerar uma caverna", gerar),
    "2": ("Plotar um resultado", plotar),
}

def mostrar_menu():
    """
        Imprime as opções disponíveis e o que já existe gravado.
    """
    print("\n=== CA com geodos (cavegen/tools/ca_geodes) ===")
    print(f"  {len(used_result_ids())} resultado(s) gravados")
    for numero, (rotulo, _) in OPCOES.items():
        print(f"  {numero}) {rotulo}")
    print("  0) Sair")

def main():
    """
        Repete o menu até o usuário escolher sair.
    """
    while True:
        mostrar_menu()

        try:
            escolha = input("opcao: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return

        if escolha == "0":
            return

        if escolha not in OPCOES:
            print("  opcao invalida, digite 0, 1 ou 2.")
            continue

        try:
            OPCOES[escolha][1]()
        except (EOFError, KeyboardInterrupt):
            print("\n  cancelado, voltando ao menu.")

if __name__ == "__main__":
    main()
