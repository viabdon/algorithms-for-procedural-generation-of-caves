"""
    Figuras do experimento, no estilo dos plots da random_walk_points.

    progressao: uma figura só, com um controle deslizante que passa pelas etapas.
        A câmera fica onde você deixou, então dá para girar e ir avançando.
        1. geodos: a casca de cada geodo do primeiro CA e o centro dele.
        2. sources e targets: a divisão e as ligações iniciais.
        3. veio central: a linha do topo até o fundo, com o resto apagado.
        4. tudo conectado: os veios soltos ligados ao veio central.
        5. túneis: geodos e túneis escavados, o volume que vira o peso.
        6. segundo CA: a caverna final.
    final: a caverna final, borda translúcida e interno opaco.

    Os volumes aparecem só pela casca (os voxels de borda), para a figura não
    ficar pesada nem esconder as linhas.

    Eixos como nos outros plots: x é o x, y é o z e z é o y (a altura), para o
    que está em cima no algoritmo aparecer em cima na figura.

    uv run python -m cavegen.tools.ca_geodes.plot <resultado> [progressao|final]
"""
import sys
from pathlib import Path

import numpy as np
import plotly.graph_objects as go

from cavegen.generators.random_walk.plot import figura_classificacao
from cavegen.generators.random_walk.voxelizacao import BORDA, INTERNO, classificar
from cavegen.metrics.connectivity import connected_components
from cavegen.tools.ca_geodes.generator import Caverna
from cavegen.tools.ca_geodes.results import RESULTS_DIR, load_result
from cavegen.tools.plot_volumes import (
    caixa_wireframe,
    camera_isometrica,
    cena_plotly,
    dados_da_matriz,
    gizmo_eixos,
    tamanho_do_ponto,
)
from cavegen.tools.random_walk_points.generator import INICIAL, LIGACAO
from cavegen.tools.random_walk_points.plot import (
    COR_APAGADO,
    COR_CENTRAL,
    COR_INICIAL,
    COR_LIGACAO,
    COR_SOURCE,
    COR_TARGET,
    COR_TEXTO,
    trace_linha,
    trace_nos,
    trace_ordem_central,
)

PASTA_FIGURAS = Path(__file__).resolve().parent / "plots"
MODOS = ("progressao", "final")

ETAPAS = ("1 geodos", "2 sources e targets", "3 veio central", "4 tudo conectado",
          "5 tuneis", "6 segundo CA")

# Cores dos volumes; as das linhas e dos nós são as da random_walk_points.
COR_GEODO = "#8a8a82"
COR_TUNEL = COR_CENTRAL
COR_FINAL = "#3987e5"
COR_CENTRO = "white"

def casca(vazio: np.ndarray) -> np.ndarray:
    """
        Só os voxels de borda de um volume, para desenhar.
        vazio: matriz booleana (depth, height, width).
    """
    return classificar(np.asarray(vazio, dtype=bool)) == BORDA

def trace_volume(vazio: np.ndarray, nome: str, cor: str, opacidade: float, tamanho: float):
    """
        A casca de um volume como nuvem de pontos de uma cor só.
        vazio: matriz booleana (depth, height, width).
        nome: texto da legenda.
        cor, opacidade, tamanho: aparência dos pontos.
    """
    x, y, z = dados_da_matriz(casca(vazio))
    return go.Scatter3d(
        x=x, y=y, z=z, mode="markers", name=nome, hoverinfo="skip",
        marker=dict(size=tamanho, color=cor, opacity=opacidade),
    )

def trace_centros(caverna: Caverna):
    """
        O centro de cada geodo, com o SDF, o raio e o tamanho no hover.
        caverna: saída de gerar_caverna ou de load_result.
    """
    geodos = caverna.geodos
    pontos = geodos.pontos
    textos = [f"geodo {i}<br>SDF máximo = {s:.2f}<br>raio do túnel = {r:.2f}<br>{t} voxels"
              for i, (s, r, t) in enumerate(zip(geodos.sdf_max, caverna.raios, geodos.tamanhos))]
    return go.Scatter3d(
        x=pontos[:, 0], y=pontos[:, 2], z=pontos[:, 1],
        mode="markers", name="centro do geodo", text=textos,
        hovertemplate="%{text}<extra></extra>",
        marker=dict(size=4, color=COR_CENTRO, symbol="circle"),
    )

def pedacos(vazio: np.ndarray) -> int:
    """
        Componentes do vazio com vizinhança de 6.
        vazio: matriz booleana.
    """
    return connected_components(np.asarray(vazio, dtype=bool), connectivity=6)[1]

def titulos_das_etapas(caverna: Caverna) -> list:
    """
        Título de cada etapa, com as contagens dela.
        caverna: saída de gerar_caverna ou de load_result.
    """
    rede = caverna.rede
    sem_interno = int((caverna.geodos.sdf_max <= 0).sum())
    ligacoes = sum(c.etapa == LIGACAO for c in rede.caminhos)
    atravessam = sum(bool(a) for a in caverna.atravessados)
    tuneis_novos = int((caverna.tuneis & ~caverna.primeiro).sum())
    return [
        f"Etapa 1: {len(caverna.geodos)} geodos ({sem_interno} sem interno)",
        f"Etapa 2: {len(rede.sources)} sources e {len(rede.targets)} targets, "
        f"{len(rede.nos)} nós em {len(set(rede.veio_de.values()))} veios, "
        f"{len(rede.excluidos)} targets isolados",
        f"Etapa 3: veio central com {len(rede.central_nos)} nós, "
        f"{len(rede.soltos)} veios soltos",
        f"Etapa 4: {ligacoes} ligações, {len(rede.caminhos)} túneis no total",
        f"Etapa 5: {tuneis_novos} voxels de túnel, {atravessam} túneis cruzam outro geodo, "
        f"{pedacos(caverna.primeiro | caverna.tuneis)} pedaços",
        f"Etapa 6: {int(caverna.final.sum())} vazios em {pedacos(caverna.final)} pedaços",
    ]

def figura_progressao(caverna: Caverna, cabecalho: str) -> go.Figure:
    """
        Uma figura com um controle deslizante pelas seis etapas.
        caverna: saída de gerar_caverna ou de load_result.
        cabecalho: texto antes do título de cada etapa.
    """
    rede = caverna.rede
    lado = caverna.final.shape[0]
    tamanho = tamanho_do_ponto(lado, 0.6)
    excluidos = set(rede.excluidos.tolist())
    usados = [t for t in rede.targets if t not in excluidos]
    centrais = set(rede.central_caminhos)
    iniciais = [c for c in rede.caminhos if c.etapa == INICIAL]
    resto = [c for i, c in enumerate(rede.caminhos) if c.etapa == INICIAL and i not in centrais]
    central = [rede.caminhos[i] for i in rede.central_caminhos]
    ligacoes = [c for c in rede.caminhos if c.etapa == LIGACAO]
    so_tuneis = caverna.tuneis & ~caverna.primeiro

    # Cada trace com as etapas em que aparece.
    traces = [
        (trace_volume(caverna.primeiro, "geodos", COR_GEODO, 0.12, tamanho), {0, 1, 2, 3, 4}),
        (trace_volume(so_tuneis, "túneis", COR_TUNEL, 0.15, tamanho), {4}),
        (trace_volume(caverna.final, "caverna final", COR_FINAL, 0.25, tamanho), {5}),
        (trace_linha(iniciais, "ligações iniciais", COR_INICIAL, 3), {1}),
        (trace_linha(resto, "outros veios (apagados)", COR_APAGADO, 2), {2}),
        (trace_linha(resto, "ligações iniciais", COR_INICIAL, 3), {3}),
        (trace_linha(ligacoes, "ligações dos soltos", COR_LIGACAO, 4, tracejado=True), {3}),
        (trace_linha(central, "veio central", COR_CENTRAL, 8), {2, 3}),
        (trace_centros(caverna), {0}),
        (trace_nos(rede, rede.sources, "source", COR_SOURCE, "circle"), {1, 2, 3}),
        (trace_nos(rede, usados, "target", COR_TARGET, "diamond"), {1, 2, 3}),
        (trace_nos(rede, rede.excluidos, "target isolado", COR_APAGADO, "x", 4), {1, 2, 3}),
        (trace_ordem_central(rede), {2, 3}),
    ]

    minimos = np.full(3, -0.5)
    maximos = np.full(3, lado - 0.5)
    olho = camera_isometrica()
    fixos = caixa_wireframe(minimos, maximos, olho) + gizmo_eixos(minimos, maximos)

    fig = go.Figure()
    for trace, etapas in traces:
        trace.visible = 0 in etapas
        fig.add_trace(trace)
    for trace in fixos:
        fig.add_trace(trace)

    titulos = [f"{cabecalho}<br>{titulo}" for titulo in titulos_das_etapas(caverna)]
    passos = []
    for etapa, rotulo in enumerate(ETAPAS):
        visiveis = [etapa in etapas for _, etapas in traces] + [True] * len(fixos)
        passos.append(dict(
            label=rotulo, method="update",
            args=[{"visible": visiveis}, {"title.text": titulos[etapa]}],
        ))

    fig.update_layout(
        title=dict(text=titulos[0], font=dict(color=COR_TEXTO, size=14), x=0.5),
        paper_bgcolor="black",
        plot_bgcolor="black",
        width=1050, height=880,
        margin=dict(l=10, r=10, t=70, b=10),
        legend=dict(font=dict(color=COR_TEXTO, size=12), bgcolor="rgba(0,0,0,0)",
                    x=0.01, y=0.97, itemsizing="constant"),
        # uirevision fixo: mudar de etapa não mexe na câmera que você girou.
        uirevision="etapas",
        scene=dict(cena_plotly(olho), uirevision="etapas"),
        sliders=[dict(
            active=0, steps=passos, pad=dict(t=10, b=10), len=0.9, x=0.05,
            font=dict(color=COR_TEXTO, size=12),
            currentvalue=dict(visible=False),
            bgcolor="#2a2a27", activebgcolor=COR_CENTRAL, bordercolor="#55554f",
            tickcolor="#55554f",
        )],
    )
    return fig

def caminho_da_figura(result_id: int, modo: str, directory: Path = PASTA_FIGURAS) -> Path:
    """
        Arquivo HTML da figura de um resultado.
        result_id: número de identificação do resultado.
        modo: um dos MODOS.
        directory: pasta onde os HTML são gravados.
    """
    return Path(directory) / f"result_{result_id:03d}_{modo}.html"

def plotar_resultado(result_id: int, modo: str = "progressao", directory: Path = RESULTS_DIR,
                     figuras: Path = PASTA_FIGURAS) -> Path:
    """
        Grava o HTML da figura e devolve o caminho do arquivo.
        result_id: número de identificação do resultado.
        modo: um dos MODOS.
        directory: pasta onde os resultados são gravados.
        figuras: pasta onde os HTML são gravados.
    """
    if modo not in MODOS:
        raise ValueError(f"modo precisa ser um de {MODOS}, recebeu {modo!r}.")

    dados = load_result(result_id, directory)
    caverna = dados["caverna"]
    cabecalho = (f"Resultado {result_id:03d} (seed {dados['seed']}, proporção "
                 f"{dados['proporcao']:g}, {dados['size']}^3)")
    if modo == "progressao":
        figura = figura_progressao(caverna, cabecalho)
    else:
        classificacao = classificar(caverna.final)
        titulo = (f"{cabecalho} - caverna final: "
                  f"{int((classificacao == BORDA).sum())} borda, "
                  f"{int((classificacao == INTERNO).sum())} interno, "
                  f"{pedacos(caverna.final)} pedaços")
        figura = figura_classificacao(classificacao, titulo)

    destino = caminho_da_figura(result_id, modo, figuras)
    destino.parent.mkdir(parents=True, exist_ok=True)
    figura.write_html(destino, include_plotlyjs="cdn")
    return destino

def main():
    if len(sys.argv) < 2:
        raise SystemExit("informe o resultado, ex: "
                         "python -m cavegen.tools.ca_geodes.plot 1 progressao")

    modo = sys.argv[2] if len(sys.argv) > 2 else "progressao"
    print("figura salva em:", plotar_resultado(int(sys.argv[1]), modo))

if __name__ == "__main__":
    main()
