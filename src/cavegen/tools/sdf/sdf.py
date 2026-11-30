"""
    Calcula o SDF de uma grade de superfície, com o sinal vindo da inundação, e
    o manipula de forma reprodutível (limiar e logaritmo).

    Etapas do SDF base, na ordem:
    1. Lê a grade de superfície e chama o flood fill (cavegen/tools/flood_fill), que
       classifica 0 vazio, 1 borda e 2 interno pelo que a água alcança.
    2. Tira os voxels 2 e binariza: só a borda fica 1. O interno vira 0 junto
       com o lado de fora, mas a máscara dele é guardada para o passo 4.
    3. Mede a distância euclidiana de cada voxel até o voxel de borda mais
       próximo, em unidades de voxel. A borda fica com 0.
    4. Volta com o sinal pela máscara guardada: interno positivo, externo
       negativo.

    A superfície é o próprio voxel de borda, então o zero cai no centro dele e
    não precisa de correção de meio voxel.

    A distância vem do distance_transform_edt do scipy, que é exato (algoritmo
    de Maurer et al., 2003). Qualquer EDT exata dá o mesmo resultado, então a
    implementação do artigo pode entrar no lugar de distancia_ate_borda() sem
    mudar o resto.

    O sinal segue o combinado neste experimento (interno positivo). O
    docs/architecture.md usa o inverso (SDF < 0 no VOID), por isso o sinal
    fica em SINAL_INTERNO, para inverter fácil.

    Manipulação (manipular_sdf, de cavegen.sdf.manipulacao, onde o CA e o GA
    também a usam), sempre nesta ordem, sem recalcular a distância:
    1. Limiar: o zero passa para d = limiar. Com limiar -4, o voxel a 4 voxels
       do lado de fora vira 0 (neutro), a borda vira +4 e o interno sobe junto;
       além dos 4 voxels o campo continua negativo. É só somar uma constante,
       porque a distância até a borda não muda. Do lado de fora, o campo
       deslocado é a distância até a superfície empurrada 4 voxels para fora.
    2. Logaritmo: comprimir_log (escala * sinal * ln(1 + |x|)), aplicado
       ao campo já deslocado, para o zero continuar no limiar.
    O limiar e a escala ficam gravados no npz. Sem os dois, o campo é o SDF base.

    Plot: paleta Tropic do plotly, do verde-azulado (mais negativo) ao rosa
    (mais positivo), esticada do corte até o máximo. A opacidade sobe em linha
    reta do corte (transparente) até o valor mais positivo (opaco). Abaixo do
    corte o voxel nem entra no plot. O corte fica a CORTE_NEGATIVO voxels da
    borda e passa pela mesma manipulação do campo, então os voxels mostrados são
    os mesmos com e sem limiar ou log.

    Sem superfície, usa a grade do Elaphes 64³. A entrada também pode ser o
    resultado de um gerador ou de uma ferramenta, com o volume em "matrix" (True =
    vazio): os geradores gravam só o volume, e o SDF dele sai daqui. Nesse caso
    borda e interno não vêm do flood fill, e sim da erosão (classificar, do RW):
    borda é o vazio que encosta em rocha por face, como pede o
    docs/architecture.md. Com o flood fill, a rocha cercada de vazio viraria
    interno e ficaria positiva.

    uv run --locked poe sdf [superficie.npz] [--limiar -4] [--log 2]
    uv run --locked poe sdf <tool>/results/result_001.npz --log 2
"""
import argparse
import hashlib
from pathlib import Path

import numpy as np
import plotly.graph_objects as go
from scipy.ndimage import distance_transform_edt

from cavegen.generators.cellular_automata.pesos import caminho_legivel
from cavegen.generators.random_walk.voxelizacao import classificar
from cavegen.tools.plot_volumes import (
    caixa_wireframe,
    dados_da_matriz,
    trace_da_nuvem,
    camera_isometrica,
    cena_plotly,
    gizmo_eixos,
)
from cavegen.sdf.manipulacao import manipular_sdf
from cavegen.tools.sdf import CORTE_NEGATIVO, corte_do_campo, opacidade
from cavegen.tools.flood_fill.inundacao import (
    BORDA,
    INTERNO,
    SUPERFICIE_ELAPHES,
    classificar_por_inundacao,
    inundar,
)

PASTA = Path(__file__).resolve().parent
PASTA_NPZ = PASTA / "npz"
PASTA_PLOTS = PASTA / "plots"

# 1: interno positivo e externo negativo. -1 inverte para a convenção do projeto.
SINAL_INTERNO = 1
CONVENCAO = "interno positivo, externo negativo, borda 0; distância em voxels"
# Versão do cálculo (inundação, distância, sinal e as manipulações de
# cavegen.sdf.manipulacao), gravada em todo npz. Suba quando qualquer um mudar:
# o pipeline do GA refaz os campos de versão antiga, e só por ela sabe da mudança.
VERSAO_SDF = 1

PALETA = "Tropic"

def binarizar_borda(classificacao: np.ndarray) -> np.ndarray:
    """
        Tira os voxels internos (2) e deixa a matriz binária: True só na borda (1).
        classificacao: matriz com 0, 1 e 2 da inundação.
    """
    return classificacao == BORDA

def distancia_ate_borda(borda: np.ndarray) -> np.ndarray:
    """
        Distância euclidiana de cada voxel até o voxel de borda mais próximo.
        O distance_transform_edt mede de cada True até o False mais próximo,
        então a borda entra invertida: ela é o False que todo voxel procura.
        borda: matriz booleana com True só na borda.
    """
    return distance_transform_edt(~borda)

def aplicar_sinal(distancia: np.ndarray, interno: np.ndarray) -> np.ndarray:
    """
        Volta com o interno que foi tirado na binarização: positivo dentro,
        negativo fora. A borda fica com 0.
        distancia: distância até a borda, sem sinal.
        interno: máscara dos voxels que eram 2 na inundação.
    """
    sdf = np.where(interno, SINAL_INTERNO, -SINAL_INTERNO) * distancia
    # A borda não é interno, então sem isso sairia -0.0 (distância 0 vezes o sinal de fora).
    sdf[distancia == 0] = 0
    return sdf.astype(np.float32)

def convencao_do_campo(limiar: float = 0.0, escala_log: float | None = None) -> str:
    """
        Texto da convenção gravado no npz, com as manipulações na ordem aplicada.
        limiar, escala_log: os de manipular_sdf.
    """
    partes = [CONVENCAO]
    if limiar != 0:
        partes.append(f"zero deslocado para d = {limiar:g} (campo = d - ({limiar:g}))")
    if escala_log is not None:
        partes.append(f"depois comprimido com {escala_log:g} * sinal(x) * ln(1 + |x|)")
    return "; ".join(partes)

def nome_do_campo(stem: str, limiar: float = 0.0, escala_log: float | None = None) -> str:
    """
        Nome do arquivo, sem extensão: o SDF base é <stem>_sdf e cada manipulação
        entra no nome, como elaphes_surface_64_sdf_limiar-4_log2.
        stem: nome da grade de superfície.
        limiar, escala_log: os de manipular_sdf.
    """
    nome = f"{stem}_sdf"
    if limiar != 0:
        nome += f"_limiar{limiar:g}"
    if escala_log is not None:
        nome += f"_log{escala_log:g}"
    return nome

def sdf_da_superficie(cheio: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
        Etapas 1 a 4: devolve (sdf, borda, interno) de uma grade de superfície.
        cheio: matriz booleana (depth, height, width), True na superfície.
    """
    # O sinal vem do flood fill: o que a água alcança é fora.
    agua, _ = inundar(cheio)
    classificacao = classificar_por_inundacao(cheio, agua)

    return sdf_da_classificacao(classificacao)


def sdf_da_classificacao(classificacao: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Devolve SDF, borda e interior da grade já classificada em 0, 1 e 2."""
    borda = binarizar_borda(classificacao)
    interno = classificacao == INTERNO
    return aplicar_sinal(distancia_ate_borda(borda), interno), borda, interno

def ler_grade(entrada: Path) -> tuple[np.ndarray, str, np.ndarray | None, bool]:
    """
        Lê a grade de um npz e devolve (cheio, nome, metadata, volume).
        A grade de superfície vem em "surface_voxels", com "metadata". O resultado
        de um gerador ou ferramenta vem em "matrix", sem metadata obrigatória; o
        nome dele leva a pasta da ferramenta, porque os resultados de todas se
        chamam result_000 e os SDF iriam para o mesmo arquivo.
        volume: True quando a grade veio de "matrix" (o vazio de um gerador).
        entrada: caminho do npz.
    """
    entrada = Path(entrada)
    with np.load(entrada) as dados:
        if "surface_voxels" in dados.files:
            return (dados["surface_voxels"].astype(bool), entrada.stem, dados["metadata"],
                    False)
        if "matrix" not in dados.files:
            raise ValueError(f"{entrada} não tem 'surface_voxels' nem 'matrix'.")
        cheio = dados["matrix"].astype(bool)
        metadata = dados["metadata"] if "metadata" in dados.files else None

    # resolve(): rodando de dentro de results/, o caminho relativo não tem a pasta acima.
    pasta = entrada.resolve().parent
    ferramenta = pasta.parent.name if pasta.name == "results" else pasta.name
    return cheio, f"{ferramenta}_{entrada.stem}", metadata, True

def sdf_do_volume(vazio: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
        Devolve (sdf, borda, interno) do vazio de um gerador.
        Borda é o vazio que encosta em rocha por face (erosão, como o classificar
        do RW), e não o que encosta na água do flood fill: assim a rocha cercada
        de vazio continua negativa, como pede o docs/architecture.md. É o mesmo
        cálculo do antigo peso.py da random_walk_points.
        vazio: matriz booleana (depth, height, width), True no vazio.
    """
    return sdf_da_classificacao(classificar(np.asarray(vazio, dtype=bool)))

def gravar_campo(entrada: Path, limiar: float = 0.0, escala_log: float | None = None,
                 pasta: Path = PASTA_NPZ) -> Path:
    """
        Calcula o SDF base da superfície, manipula e grava; devolve o caminho.
        O campo vai no campo "sdf", que é o que o importar_sdf do CA lê. Junto
        vão a grade de origem (entrada e sha256_entrada) e a versao do cálculo,
        para saber depois de onde e de que versão o campo veio.
        entrada: npz com "surface_voxels" e "metadata", ou com o volume em "matrix"
                 (ver ler_grade).
        limiar, escala_log: os de manipular_sdf.
        pasta: onde o npz é gravado.
    """
    entrada = Path(entrada)
    # Valida antes da EDT, para um parâmetro errado não custar o cálculo inteiro.
    manipular_sdf(np.zeros(1, dtype=np.float32), limiar, escala_log)

    cheio, nome, metadata, volume = ler_grade(entrada)
    sha256_entrada = hashlib.sha256(entrada.read_bytes()).hexdigest()

    sdf, borda, interno = sdf_do_volume(cheio) if volume else sdf_da_superficie(cheio)
    extras = {} if escala_log is None else {"escala_log": float(escala_log)}
    if metadata is not None:
        extras["metadata"] = metadata

    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    destino = pasta / f"{nome_do_campo(nome, limiar, escala_log)}.npz"
    np.savez_compressed(
        destino,
        sdf=manipular_sdf(sdf, limiar, escala_log),
        borda=borda.astype(np.uint8),
        interno=interno.astype(np.uint8),
        convencao=convencao_do_campo(limiar, escala_log),
        limiar=float(limiar),
        entrada=caminho_legivel(entrada),
        sha256_entrada=sha256_entrada,
        versao=VERSAO_SDF,
        **extras,
    )
    return destino

def regiao(valor: float, valor_da_borda: float = 0.0) -> str:
    """
        Nome da região de um nível do campo, para o hover.
        valor: nível do campo.
        valor_da_borda: quanto vale a borda no campo (0 no SDF base, |limiar|
            com limiar para fora).
    """
    if valor > valor_da_borda:
        return "interno"
    return "borda" if valor == valor_da_borda else "externo"

def trace_do_nivel(sdf: np.ndarray, valor: float, maximo: float, com_escala: bool,
                   corte: float = CORTE_NEGATIVO,
                   valor_da_borda: float = 0.0) -> go.Scatter3d:
    """
        Um Scatter3d por nível: o plotly só aceita uma opacidade por trace.
        Numa grade de voxels as distâncias são raízes de inteiros, então os
        níveis se repetem muito e viram poucas dezenas de traces.
        Mesma troca de eixos dos outros plots: x é a largura, y é a
        profundidade e z é a altura da grade (depth, height, width).
        sdf: campo com sinal.
        valor: nível plotado nesse trace.
        maximo: maior valor do campo, topo da escala de cor e da opacidade.
        com_escala: desenha a barra de cores (só um dos traces precisa).
        corte: base da escala de cor e da opacidade.
        valor_da_borda: quanto vale a borda no campo, para o hover.
    """
    x, y, z = dados_da_matriz(sdf == valor)
    trace = trace_da_nuvem(
        x, y, z, np.full(x.size, valor), 4, PALETA, (corte, maximo),
        opacidade(valor, maximo, corte), "SDF (voxels)", com_escala,
    )
    if com_escala:
        trace.marker.colorbar.tickvals = list(range(int(np.ceil(corte)), int(np.floor(maximo)) + 1))
    nome = regiao(valor, valor_da_borda)
    trace.hovertemplate = f"(%{{x}}, %{{y}}, %{{z}})<br>{nome}: {valor:.2f}<extra></extra>"
    return trace


def figura(sdf: np.ndarray, titulo: str, corte: float = CORTE_NEGATIVO,
           valor_da_borda: float = 0.0) -> go.Figure:
    """
        Monta a figura com um trace por nível acima do corte, caixa e gizmo,
        no estilo dos plots do CA.
        sdf: campo com sinal.
        titulo: texto do topo da figura.
        corte: o que estiver abaixo não é plotado (corte_do_campo, se manipulado).
        valor_da_borda: quanto vale a borda no campo, para o hover.
    """
    profundidade, altura, largura = sdf.shape
    minimos = [-0.5, -0.5, -0.5]
    maximos = [largura - 0.5, profundidade - 0.5, altura - 0.5]
    olho = camera_isometrica()
    maximo = float(sdf.max())

    fig = go.Figure()
    # Do mais negativo ao mais positivo: o interno, opaco, é desenhado por último.
    niveis = np.unique(sdf[sdf > corte]).tolist()
    for valor in niveis:
        fig.add_trace(trace_do_nivel(sdf, valor, maximo, com_escala=valor == niveis[-1],
                                     corte=corte, valor_da_borda=valor_da_borda))
    for trace in caixa_wireframe(minimos, maximos, olho) + gizmo_eixos(minimos, maximos):
        fig.add_trace(trace)

    fig.update_layout(
        title=dict(text=titulo, font=dict(color="white", size=14), x=0.5),
        paper_bgcolor="black",
        plot_bgcolor="black",
        width=950, height=800,
        margin=dict(l=110, r=10, t=50, b=10),
        scene=cena_plotly(olho),
    )
    return fig

def main():
    parser = argparse.ArgumentParser(description="SDF de uma grade de superfície, manipulável.")
    parser.add_argument("superficie", nargs="?", type=Path, default=SUPERFICIE_ELAPHES,
                        help="NPZ de superfície ou volume em matrix, relativo à raiz ou absoluto "
                             "(padrão: Elaphes 64³)")
    parser.add_argument("--limiar", type=float, default=0.0,
                        help="valor do SDF onde o zero passa a ficar; -4 empurra 4 voxels "
                             "para fora (padrão: 0, sem deslocar)")
    parser.add_argument("--log", dest="escala_log", type=float, default=None,
                        help="escala do logaritmo, aplicado depois do limiar (padrão: sem log)")
    args = parser.parse_args()
    if not args.superficie.is_file():
        parser.error(f"NPZ ausente: {args.superficie}. Gere a grade ou informe o caminho do arquivo.")

    destino = gravar_campo(args.superficie, args.limiar, args.escala_log)
    with np.load(destino) as dados:
        campo, borda, interno = dados["sdf"], dados["borda"], dados["interno"]

    corte = corte_do_campo(args.limiar, args.escala_log)
    valor_da_borda = float(manipular_sdf(np.zeros(1, dtype=np.float32), args.limiar,
                                         args.escala_log)[0])
    plotados = int((campo > corte).sum())
    titulo = (f"{destino.stem} (interno +, externo -): {plotados} voxels a até "
              f"{-CORTE_NEGATIVO:g} da borda")
    saida_plot = PASTA_PLOTS / f"{destino.stem}.html"
    PASTA_PLOTS.mkdir(exist_ok=True)
    figura(campo, titulo, corte, valor_da_borda).write_html(saida_plot, include_plotlyjs="cdn")

    print(f"borda: {int(borda.sum())}, interno: {int(interno.sum())}")
    print(f"campo de {campo.min():.2f} (externo) a {campo.max():.2f} (interno), "
          f"borda em {valor_da_borda:g}")
    print(f"plotados {plotados} voxels a até {-CORTE_NEGATIVO:g} da borda")
    print(f"npz salvo em {destino}")
    print(f"figura salva em {saida_plot}")

if __name__ == "__main__":
    main()
