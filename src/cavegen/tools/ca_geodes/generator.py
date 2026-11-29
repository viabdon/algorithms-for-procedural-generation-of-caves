"""
    Caverna montada a partir dos geodos do CA: cada geodo vira um nó, os nós são
    ligados pelas regras da random_walk_points com túneis retos, e um segundo CA,
    guiado pelo SDF de geodos e túneis, aglomera o resultado.

    Experimento fora da comparação do TCC. O CA, a random_walk_points e o SDF não
    mudam: daqui só saem as funções deles.

    Etapas, com os números do README:
    1. Sorteia a matriz inicial e roda o primeiro CA, que gera os geodos.
    2. SDF uma vez na grade inteira, a partir do vazio do CA.
    3. Cada geodo (componente do vazio, com os buracos fechados que o flood fill
       achar) vira um nó, no voxel de maior SDF dele.
    4 a 8. Regras da random_walk_points sobre os centros: divisão em source e
       target, source até o target mais próximo, veio central e ligação dos
       soltos. O target que ninguém alcançou fica no volume, só fora da rede.
    9 a 11. Cada ligação é um túnel reto entre os centros, com o raio indo do
       raio de um geodo ao do outro.
    12. SDF cru do volume com geodos e túneis.
    13. Segundo CA: parte dos geodos com os túneis já escavados, com esse SDF
        como peso.

    Eixos como na random_walk_points: y é a altura, e o índice [d, h, w] da grade
    vira o ponto (x, y, z) = (w, h, d).
"""
from dataclasses import dataclass

import numpy as np
from scipy import ndimage

from cavegen.core.seed import numpy_rng
from cavegen.generators.cellular_automata.generator import (
    BorderTreatment,
    ModoPeso,
    cellular_automata,
)
from cavegen.metrics.connectivity import connected_components
from cavegen.tools.random_walk_points.generator import (
    INICIAL,
    PESO_ANGULO_PADRAO,
    Caminho,
    Rede,
    construir_veio_central,
    dividir_pontos,
    ligar_soltos,
    montar_vizinhos,
    separar_componentes,
    target_mais_proximo,
)
from cavegen.tools.sdf.sdf import sdf_da_superficie

LADO_PADRAO = 64

# Primeiro CA: a configuração do resultado 17 do CA (seed_002), que gera geodos
# com qualquer seed. A proporção inicial é o que mais muda a quantidade deles:
# 0,22 dá uns 22 geodos, como o resultado 4 que o Felipe escolheu; com 0,25 (uns
# 110) os túneis ficam tão perto que a caverna vira um bloco só.
PROPORCAO_PADRAO = 0.22
SENSIBILIDADE_PADRAO = 10
ITERACOES_PADRAO = 12
# Com NEAREST, boa parte dos geodos sai cortada pela parede da grade (ver README).
BORDA_PRIMEIRO = BorderTreatment.ZEROS

# Segundo CA: mesma sensibilidade e iterações do primeiro (decisão do Felipe de
# 28/11/2026, para não ter duas sensibilidades diferentes). Borda e modo do peso
# também decididos por ele. Como os túneis já entram escavados na matriz inicial,
# 12 iterações bastam: com 40 o resultado é o mesmo, só um pouco mais largo.
SENSIBILIDADE_SEGUNDO_PADRAO = SENSIBILIDADE_PADRAO
ITERACOES_SEGUNDO_PADRAO = ITERACOES_PADRAO
BORDA_SEGUNDO = BorderTreatment.NEAREST
MODO_PESO_SEGUNDO = ModoPeso.COMPLETO
# O que entra na matriz inicial do segundo CA, gravado no resultado. Os resultados
# de antes de 28/11/2026 (001 a 005) partiam só dos geodos.
INICIAL_SEGUNDO = "geodos+tuneis"
INICIAL_SEGUNDO_ANTIGO = "geodos"

# raio = escala * SDF máximo do geodo + acréscimo. Com o SDF típico de 1, dá raio
# 2,5: mais grosso que o túnel "da largura do geodo" (1,5), que o Felipe achou fino
# demais, e mais fino que o 2 * SDF + 2 de antes (4), que engolia os geodos.
ESCALA_RAIO_PADRAO = 1.0
ACRESCIMO_RAIO_PADRAO = 1.5

# Faces só, como o flood fill e a métrica de componentes do projeto.
CONECTIVIDADE = 6

@dataclass
class Geodos:
    """
        Os geodos do primeiro CA, cada um reduzido a um nó.
        rotulos: grade (depth, height, width) com o número do geodo de cada voxel,
                 de 1 a n; 0 é rocha.
        sdf: SDF da grade inteira (interno +, borda 0, externo -), um campo só.
        centros: índice [d, h, w] do centro de cada geodo; o geodo i é o rótulo i + 1.
        sdf_max: SDF no centro de cada geodo.
        tamanhos: voxels de cada geodo.
    """
    rotulos: np.ndarray
    sdf: np.ndarray
    centros: np.ndarray
    sdf_max: np.ndarray
    tamanhos: np.ndarray

    @property
    def pontos(self) -> np.ndarray:
        """Centros como pontos (x, y, z) = (w, h, d), o formato da random_walk_points."""
        return indice_para_ponto(self.centros)

    def __len__(self) -> int:
        return len(self.centros)

@dataclass
class Caverna:
    """
        Tudo o que sai das etapas, guardado separado para plotar a progressão.
        inicial: matriz sorteada para o primeiro CA (int 0/1).
        primeiro: saída do primeiro CA (bool, True = vazio).
        geodos: saída de encontrar_geodos.
        rede: rede de veios sobre os centros, como a da random_walk_points.
        raios: raio do túnel na ponta de cada geodo.
        tuneis: voxels escavados pelos túneis (bool).
        atravessados: para cada caminho, os geodos que o túnel cruza além dos dois
                      que ele liga (índices de geodo).
        final: saída do segundo CA (bool).
        historico: células vivas em cada passo do segundo CA.
    """
    inicial: np.ndarray
    primeiro: np.ndarray
    geodos: Geodos
    rede: Rede
    raios: np.ndarray
    tuneis: np.ndarray
    atravessados: list
    final: np.ndarray
    historico: np.ndarray

def indice_para_ponto(indices: np.ndarray) -> np.ndarray:
    """
        [d, h, w] da grade para (x, y, z) = (w, h, d), com y na altura.
        indices: array (n, 3).
    """
    return np.asarray(indices, dtype=float)[:, ::-1].copy()

def ponto_para_indice(pontos: np.ndarray) -> np.ndarray:
    """
        (x, y, z) para [d, h, w], o inverso de indice_para_ponto.
        pontos: array (n, 3).
    """
    return np.asarray(pontos, dtype=float)[:, ::-1].copy()

def sortear_inicial(lado: int, proporcao: float, rng: np.random.Generator) -> np.ndarray:
    """
        Etapa 1: matriz inicial do primeiro CA, cada célula 1 com a chance pedida.
        Com um rng novo de numpy_rng(seed), sai igual a generate_seed_matrix do CA
        com a mesma seed; aqui o mesmo rng segue para a divisão da etapa 4.
        lado: lado da grade cúbica.
        proporcao: chance de cada célula nascer 1 (vazio).
        rng: gerador de numpy_rng.
    """
    return (rng.random((lado, lado, lado)) < proporcao).astype(int)

def centro_do_geodo(sdf: np.ndarray, mascara: np.ndarray, deslocamento: np.ndarray) -> np.ndarray:
    """
        Etapa 3: o voxel de maior SDF do geodo. No empate vence o mais perto do
        centroide e, se ainda empatar, o primeiro na ordem da grade.
        sdf: recorte do SDF em volta do geodo.
        mascara: recorte booleano do geodo, do mesmo formato.
        deslocamento: índice [d, h, w] do canto do recorte na grade.
    """
    voxels = np.argwhere(mascara).astype(np.int64)
    valores = sdf[mascara]
    empatados = voxels[valores == valores.max()]
    # Distância ao centroide em inteiros, multiplicada por n: |n·p - soma|² cresce
    # junto com |p - centroide|² e não tem arredondamento, então um empate exato
    # continua empate (com float, a norma podia diferir no último bit).
    n, soma = len(voxels), voxels.sum(axis=0)
    distancias = ((n * empatados - soma) ** 2).sum(axis=1)
    # argwhere devolve na ordem da grade e argmin pega o primeiro do mínimo.
    return empatados[int(np.argmin(distancias))] + deslocamento

def encontrar_geodos(vazio: np.ndarray) -> Geodos:
    """
        Etapas 2 e 3: SDF da grade inteira e um nó por geodo.
        O SDF vem da tool sdf, que separa borda e interno pelo flood fill: o vazio
        que a água não alcança (buraco fechado) entra no geodo que o envolve.
        vazio: saída do primeiro CA, booleana (True = vazio).
    """
    vazio = np.asarray(vazio, dtype=bool)
    sdf, borda, interno = sdf_da_superficie(vazio)
    rotulos, quantidade = connected_components(borda | interno, CONECTIVIDADE)

    centros, sdf_max, tamanhos = [], [], []
    for rotulo, fatia in enumerate(ndimage.find_objects(rotulos), start=1):
        mascara = rotulos[fatia] == rotulo
        deslocamento = np.array([s.start for s in fatia])
        centro = centro_do_geodo(sdf[fatia], mascara, deslocamento)
        centros.append(centro)
        sdf_max.append(sdf[tuple(centro)])
        tamanhos.append(int(mascara.sum()))

    return Geodos(
        rotulos=rotulos.astype(np.int32),
        sdf=sdf.astype(np.float32),
        centros=np.array(centros, dtype=int).reshape(quantidade, 3),
        sdf_max=np.array(sdf_max, dtype=np.float32),
        tamanhos=np.array(tamanhos, dtype=int),
    )

def segmento(pontos: np.ndarray):
    """
        Etapa 9: a "caminhada" de um túnel é o segmento reto entre os dois centros.
        Serve de caminhar_entre para as funções da random_walk_points.
        pontos: centros (x, y, z) de todos os geodos.
    """
    def caminhar_entre(origem: int, destino: int) -> np.ndarray:
        return np.array([pontos[origem], pontos[destino]])
    return caminhar_entre

def gerar_rede(pontos: np.ndarray, rng: np.random.Generator,
               peso_angulo: float = PESO_ANGULO_PADRAO) -> Rede:
    """
        Etapas 4 a 8: as regras da random_walk_points com os centros no lugar dos
        pontos sorteados e segmentos retos no lugar das caminhadas.
        pontos: centros (x, y, z) dos geodos; precisa de ao menos 2.
        rng: gerador de numpy_rng, para a divisão em source e target.
        peso_angulo: peso do ângulo na nota do veio central, de 0 a 1.
    """
    if len(pontos) < 2:
        raise ValueError(f"Precisa de ao menos 2 geodos para ligar, o CA gerou {len(pontos)}.")
    if not 0 <= peso_angulo <= 1:
        raise ValueError(f"peso_angulo precisa estar entre 0 e 1, recebeu {peso_angulo}.")

    sources, targets = dividir_pontos(len(pontos), rng)
    rede = Rede(pontos, sources, targets)
    caminhar_entre = segmento(pontos)

    for source in sources:
        target = target_mais_proximo(pontos[source], pontos, targets)
        rede.caminhos.append(Caminho(int(source), target, caminhar_entre(source, target), INICIAL))

    # Etapa 6: o target sem source fica fora da rede, mas o geodo dele continua no volume.
    vizinhos = montar_vizinhos(rede.caminhos)
    rede.excluidos = np.array([t for t in targets if t not in vizinhos], dtype=int)
    for veio, nos in enumerate(separar_componentes(vizinhos)):
        rede.veio_de.update({no: veio for no in nos})

    construir_veio_central(rede, caminhar_entre, peso_angulo)
    ligar_soltos(rede, caminhar_entre)
    return rede

def raios_dos_geodos(sdf_max: np.ndarray, escala: float = ESCALA_RAIO_PADRAO,
                     acrescimo: float = ACRESCIMO_RAIO_PADRAO) -> np.ndarray:
    """
        Etapa 10: raio do túnel na ponta de cada geodo.
        raio = escala * SDF máximo + acréscimo.
        sdf_max: SDF no centro de cada geodo.
        escala, acrescimo: os da conta acima.
    """
    raios = escala * np.asarray(sdf_max, dtype=float) + acrescimo
    if np.any(raios <= 0):
        raise ValueError("escala e acréscimo deram raio zero ou negativo em algum geodo.")
    return raios

def escavar_tunel(grade: np.ndarray, a: np.ndarray, b: np.ndarray,
                  raio_a: float, raio_b: float) -> None:
    """
        Etapa 11: escava, no lugar, o túnel reto de a até b, com o raio indo de
        raio_a a raio_b em linha reta ao longo do segmento. Um voxel entra quando a
        distância dele até o segmento é no máximo o raio no ponto mais próximo. As
        pontas saem arredondadas, como meias esferas.
        grade: matriz booleana (depth, height, width), alterada no lugar.
        a, b: pontas em índice [d, h, w] (float).
        raio_a, raio_b: raio em cada ponta, em voxels.
    """
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    folga = max(raio_a, raio_b)
    inicio = np.maximum(np.floor(np.minimum(a, b) - folga), 0).astype(int)
    fim = np.minimum(np.ceil(np.maximum(a, b) + folga) + 1, grade.shape).astype(int)
    if np.any(fim <= inicio):
        return

    eixos = [np.arange(i, f) for i, f in zip(inicio, fim)]
    voxels = np.stack(np.meshgrid(*eixos, indexing="ij"), axis=-1).astype(float)
    direcao = b - a
    comprimento2 = float(direcao @ direcao)
    if comprimento2 == 0:
        t = np.zeros(voxels.shape[:-1])
    else:
        t = np.clip((voxels - a) @ direcao / comprimento2, 0.0, 1.0)
    mais_perto = a + t[..., None] * direcao
    distancia = np.linalg.norm(voxels - mais_perto, axis=-1)
    raio = raio_a + (raio_b - raio_a) * t

    recorte = tuple(slice(i, f) for i, f in zip(inicio, fim))
    grade[recorte] |= distancia <= raio

def escavar_tuneis(rede: Rede, geodos: Geodos, raios: np.ndarray) -> tuple[np.ndarray, list]:
    """
        Etapas 9 a 11 para todos os caminhos. Devolve (tuneis, atravessados).
        tuneis: voxels escavados (bool). Inclui os que caem dentro dos geodos;
                o túnel só fora deles é tuneis & ~primeiro.
        atravessados: para cada caminho, os geodos que o túnel cruza além dos dois
                      que ele liga, contando a máscara inteira, com as pontas
                      arredondadas. Por enquanto isso não muda a rede, só fica
                      registrado (ver Ocorrências a decidir no README).
        rede: saída de gerar_rede.
        geodos: saída de encontrar_geodos.
        raios: saída de raios_dos_geodos.
    """
    tuneis = np.zeros(geodos.rotulos.shape, dtype=bool)
    atravessados = []
    for caminho in rede.caminhos:
        um_tunel = np.zeros_like(tuneis)
        escavar_tunel(um_tunel, geodos.centros[caminho.origem], geodos.centros[caminho.destino],
                      raios[caminho.origem], raios[caminho.destino])
        cruzados = set(np.unique(geodos.rotulos[um_tunel]).tolist()) - {0}
        cruzados -= {caminho.origem + 1, caminho.destino + 1}
        atravessados.append(sorted(rotulo - 1 for rotulo in cruzados))
        tuneis |= um_tunel
    return tuneis, atravessados

def segundo_ca(inicial: np.ndarray, peso: np.ndarray,
               sensibilidade: int = SENSIBILIDADE_SEGUNDO_PADRAO,
               iteracoes: int = ITERACOES_SEGUNDO_PADRAO) -> tuple[np.ndarray, np.ndarray]:
    """
        Etapa 13: roda o CA de novo, com o peso. Devolve (final, historico).
        inicial: matriz inicial; em gerar_caverna, os geodos com os túneis já
                 escavados. Até 28/11/2026 os túneis entravam só pelo peso, mas
                 um túnel mais fino que raio 4 não chegava a abrir (ver README).
        peso: SDF cru de geodos e túneis (etapa 12).
        sensibilidade, iteracoes: as do segundo CA.
    """
    final, historico, _, _ = cellular_automata(
        np.asarray(inicial, dtype=int), sensibilidade, BORDA_SEGUNDO, iteracoes,
        peso=peso, modo_peso=MODO_PESO_SEGUNDO)
    return final.astype(bool), historico

def gerar_caverna(seed: int, proporcao: float = PROPORCAO_PADRAO, lado: int = LADO_PADRAO,
                  sensibilidade: int = SENSIBILIDADE_PADRAO, iteracoes: int = ITERACOES_PADRAO,
                  sensibilidade_segundo: int = SENSIBILIDADE_SEGUNDO_PADRAO,
                  iteracoes_segundo: int = ITERACOES_SEGUNDO_PADRAO,
                  escala_raio: float = ESCALA_RAIO_PADRAO,
                  acrescimo_raio: float = ACRESCIMO_RAIO_PADRAO,
                  peso_angulo: float = PESO_ANGULO_PADRAO,
                  tuneis_na_inicial: bool = True) -> Caverna:
    """
        Roda as etapas 1 a 13 e devolve tudo guardado.
        seed: seed do numpy_rng (matriz inicial e divisão em source e target).
        proporcao: chance de cada célula da matriz inicial nascer 1.
        lado: lado da grade cúbica.
        sensibilidade, iteracoes: as do primeiro CA (borda zeros).
        sensibilidade_segundo, iteracoes_segundo: as do segundo CA (borda nearest).
        escala_raio, acrescimo_raio: a conta do raio dos túneis.
        peso_angulo: peso do ângulo na nota do veio central.
        tuneis_na_inicial: True (a regra atual) escava os túneis na matriz inicial
                           do segundo CA; False é a regra de antes de 28/11/2026,
                           com os túneis só no peso, a do resultado 004.
    """
    if not 0 < proporcao < 1:
        raise ValueError(f"proporcao precisa estar entre 0 e 1, recebeu {proporcao}.")

    rng = numpy_rng(seed)
    inicial = sortear_inicial(lado, proporcao, rng)
    primeiro, _, _, _ = cellular_automata(inicial, sensibilidade, BORDA_PRIMEIRO, iteracoes)
    primeiro = primeiro.astype(bool)

    geodos = encontrar_geodos(primeiro)
    rede = gerar_rede(geodos.pontos, rng, peso_angulo)
    raios = raios_dos_geodos(geodos.sdf_max, escala_raio, acrescimo_raio)
    tuneis, atravessados = escavar_tuneis(rede, geodos, raios)

    escavado = primeiro | tuneis
    peso, _, _ = sdf_da_superficie(escavado)
    partida = escavado if tuneis_na_inicial else primeiro
    final, historico = segundo_ca(partida, peso, sensibilidade_segundo, iteracoes_segundo)

    return Caverna(inicial, primeiro, geodos, rede, raios, tuneis, atravessados, final, historico)
