"""
    Seeds e resultados do experimento, numerados como os do CA, em
    cavegen/tools/ca_geodes/seeds/ e cavegen/tools/ca_geodes/results/.

    Cada seed_000.npz guarda a matriz inicial sorteada. Cada result_000.npz guarda
    o volume final e todas as etapas (geodos, rede e túneis), para dar para
    plotar a progressão depois sem gerar de novo. O SDF não é gravado: é
    recalculado da saída do primeiro CA na leitura (ver o README).

    O run não passa pelo track_resources de propósito: a planilha de recursos é
    a da comparação do TCC, e este experimento não entra nela.
"""
from pathlib import Path

import numpy as np

from cavegen.generators.cellular_automata.storage import build_path, next_id, used_ids
from cavegen.tools.ca_geodes.generator import (
    ACRESCIMO_RAIO_PADRAO,
    BORDA_PRIMEIRO,
    BORDA_SEGUNDO,
    ESCALA_RAIO_PADRAO,
    INICIAL_SEGUNDO,
    INICIAL_SEGUNDO_ANTIGO,
    ITERACOES_PADRAO,
    ITERACOES_SEGUNDO_PADRAO,
    LADO_PADRAO,
    MODO_PESO_SEGUNDO,
    PROPORCAO_PADRAO,
    SENSIBILIDADE_PADRAO,
    SENSIBILIDADE_SEGUNDO_PADRAO,
    Caverna,
    Geodos,
    gerar_caverna,
)
from cavegen.tools.random_walk_points.generator import PESO_ANGULO_PADRAO, Caminho, Rede
from cavegen.tools.sdf.sdf import sdf_da_superficie

PASTA = Path(__file__).resolve().parent
SEEDS_DIR = PASTA / "seeds"
RESULTS_DIR = PASTA / "results"
SEED_PREFIX = "seed"
RESULT_PREFIX = "result"

# Parâmetros gravados em todo resultado, com o tipo em que voltam na leitura.
CAMPOS_INFO = {
    "result_id": int,
    "seed_id": int,
    "seed": int,
    "proporcao": float,
    "size": int,
    "sensibilidade": int,
    "iteracoes": int,
    "sensibilidade_segundo": int,
    "iteracoes_segundo": int,
    "escala_raio": float,
    "acrescimo_raio": float,
    "peso_angulo": float,
    "borda_primeiro": str,
    "borda_segundo": str,
    "modo_peso": str,
    "inicial_segundo": str,
}

# Campos que resultados antigos não têm, com o valor que equivale ao que eles rodaram.
CAMPOS_ANTIGOS = {"inicial_segundo": INICIAL_SEGUNDO_ANTIGO}

def seed_path(seed_id: int, directory: Path = SEEDS_DIR) -> Path:
    """
        Caminho do arquivo de uma seed, no formato seed_000.npz.
        seed_id: número de identificação da seed.
        directory: pasta onde as seeds são gravadas.
    """
    return build_path(directory, SEED_PREFIX, seed_id)

def result_path(result_id: int, directory: Path = RESULTS_DIR) -> Path:
    """
        Caminho do arquivo de um resultado, no formato result_000.npz.
        result_id: número de identificação do resultado.
        directory: pasta onde os resultados são gravados.
    """
    return build_path(directory, RESULT_PREFIX, result_id)

def used_result_ids(directory: Path = RESULTS_DIR) -> set:
    """
        Números de 3 dígitos já ocupados por resultados na pasta.
        directory: pasta onde os resultados são gravados.
    """
    return used_ids(directory, RESULT_PREFIX)

def gravar_seed(inicial: np.ndarray, seed: int, proporcao: float,
                directory: Path = SEEDS_DIR) -> int:
    """
        Grava a matriz inicial e devolve o número da seed. Se a mesma seed, com a
        mesma proporção e o mesmo lado, já foi gravada, devolve o número dela.
        inicial: matriz sorteada (int 0/1).
        seed: seed do numpy_rng que sorteou a matriz.
        proporcao: chance de cada célula nascer 1.
        directory: pasta onde as seeds são gravadas.
    """
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    for seed_id in sorted(used_ids(directory, SEED_PREFIX)):
        with np.load(seed_path(seed_id, directory)) as a:
            if (int(a["seed"]) == seed and float(a["proporcao"]) == proporcao
                    and int(a["size"]) == inicial.shape[0]):
                return seed_id

    seed_id = next_id(directory, SEED_PREFIX)
    np.savez_compressed(
        seed_path(seed_id, directory),
        matrix=inicial.astype(np.uint8),
        seed_id=seed_id,
        seed=int(seed),
        proporcao=float(proporcao),
        size=inicial.shape[0],
    )
    return seed_id

def load_seed_matrix(seed_id: int, directory: Path = SEEDS_DIR) -> np.ndarray:
    """
        Lê de volta a matriz inicial de uma seed (int 0/1).
        seed_id: número de identificação da seed.
        directory: pasta onde as seeds são gravadas.
    """
    with np.load(seed_path(seed_id, directory)) as a:
        return a["matrix"].astype(int)

def achatar(listas: list) -> tuple[np.ndarray, np.ndarray]:
    """
        Lista de listas em (valores, fim de cada lista), para caber no npz.
        listas: lista de listas de inteiros.
    """
    valores = np.array([v for lista in listas for v in lista], dtype=int)
    return valores, np.cumsum([len(lista) for lista in listas], dtype=int)

def desachatar(valores: np.ndarray, fins: np.ndarray) -> list:
    """
        O inverso de achatar.
        valores, fins: os dois arrays de achatar.
    """
    inicios = np.concatenate([[0], fins[:-1]]).astype(int)
    return [valores[i:f].tolist() for i, f in zip(inicios, fins)]

def run_and_save(seed: int, proporcao: float = PROPORCAO_PADRAO, lado: int = LADO_PADRAO,
                 sensibilidade: int = SENSIBILIDADE_PADRAO, iteracoes: int = ITERACOES_PADRAO,
                 sensibilidade_segundo: int = SENSIBILIDADE_SEGUNDO_PADRAO,
                 iteracoes_segundo: int = ITERACOES_SEGUNDO_PADRAO,
                 escala_raio: float = ESCALA_RAIO_PADRAO,
                 acrescimo_raio: float = ACRESCIMO_RAIO_PADRAO,
                 peso_angulo: float = PESO_ANGULO_PADRAO,
                 directory: Path = RESULTS_DIR, seeds: Path = SEEDS_DIR,
                 tuneis_na_inicial: bool = True) -> Path:
    """
        Gera a caverna, grava a seed e o resultado, e devolve o caminho do resultado.
        Os parâmetros são os de gerar_caverna.
        directory: pasta onde os resultados são gravados.
        seeds: pasta onde as seeds são gravadas.
    """
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)

    caverna = gerar_caverna(seed, proporcao, lado, sensibilidade, iteracoes,
                            sensibilidade_segundo, iteracoes_segundo,
                            escala_raio, acrescimo_raio, peso_angulo, tuneis_na_inicial)
    seed_id = gravar_seed(caverna.inicial, seed, proporcao, seeds)

    rede, geodos = caverna.rede, caverna.geodos
    inicios = np.cumsum([0] + [len(c.pontos) for c in rede.caminhos])
    nos = rede.nos
    soltos, fim_dos_soltos = achatar(rede.soltos)
    atravessados, fim_dos_atravessados = achatar(caverna.atravessados)

    result_id = next_id(directory, RESULT_PREFIX)
    np.savez_compressed(
        result_path(result_id, directory),
        matrix=caverna.final,
        primeiro=caverna.primeiro,
        tuneis=caverna.tuneis,
        historico=caverna.historico,
        rotulos=geodos.rotulos,
        centros=geodos.centros,
        sdf_max=geodos.sdf_max,
        tamanhos=geodos.tamanhos,
        raios=caverna.raios,
        atravessados=atravessados,
        fim_dos_atravessados=fim_dos_atravessados,
        pontos=rede.pontos,
        sources=rede.sources,
        targets=rede.targets,
        excluidos=rede.excluidos,
        caminho_pontos=np.concatenate([c.pontos for c in rede.caminhos]),
        caminho_inicios=inicios,
        caminho_origem=[c.origem for c in rede.caminhos],
        caminho_destino=[c.destino for c in rede.caminhos],
        caminho_etapa=[c.etapa for c in rede.caminhos],
        nos=np.array(nos, dtype=int),
        veios=np.array([rede.veio_de[no] for no in nos], dtype=int),
        central_nos=rede.central_nos,
        central_caminhos=rede.central_caminhos,
        soltos=soltos,
        fim_dos_soltos=fim_dos_soltos,
        result_id=result_id,
        seed_id=seed_id,
        seed=int(seed),
        proporcao=proporcao,
        size=lado,
        sensibilidade=sensibilidade,
        iteracoes=iteracoes,
        sensibilidade_segundo=sensibilidade_segundo,
        iteracoes_segundo=iteracoes_segundo,
        escala_raio=escala_raio,
        acrescimo_raio=acrescimo_raio,
        peso_angulo=peso_angulo,
        borda_primeiro=BORDA_PRIMEIRO.value,
        borda_segundo=BORDA_SEGUNDO.value,
        modo_peso=MODO_PESO_SEGUNDO.value,
        inicial_segundo=INICIAL_SEGUNDO if tuneis_na_inicial else INICIAL_SEGUNDO_ANTIGO,
    )
    return result_path(result_id, directory)

def load_result_info(result_id: int, directory: Path = RESULTS_DIR) -> dict:
    """
        Lê só os parâmetros gravados no resultado. Resultado antigo, sem algum
        campo de CAMPOS_ANTIGOS, volta com o valor equivalente ao que ele rodou.
        result_id: número de identificação do resultado.
        directory: pasta onde os resultados são gravados.
    """
    with np.load(result_path(result_id, directory)) as a:
        return {campo: tipo(a[campo]) if campo in a.files else CAMPOS_ANTIGOS[campo]
                for campo, tipo in CAMPOS_INFO.items()}

def load_result(result_id: int, directory: Path = RESULTS_DIR,
                seeds: Path = SEEDS_DIR) -> dict:
    """
        Lê de volta o resultado: os parâmetros e, em "caverna", a Caverna inteira.
        O SDF dos geodos é recalculado da saída do primeiro CA. A matriz inicial
        vem da seed gravada, ou None se o arquivo da seed não existir mais.
        result_id: número de identificação do resultado.
        directory: pasta onde os resultados são gravados.
        seeds: pasta onde as seeds são gravadas.
    """
    dados = load_result_info(result_id, directory)
    with np.load(result_path(result_id, directory)) as a:
        primeiro = a["primeiro"]
        inicios = a["caminho_inicios"]
        caminhos = [
            Caminho(int(origem), int(destino), a["caminho_pontos"][inicios[i]:inicios[i + 1]],
                    int(etapa))
            for i, (origem, destino, etapa) in enumerate(
                zip(a["caminho_origem"], a["caminho_destino"], a["caminho_etapa"]))
        ]
        rede = Rede(
            pontos=a["pontos"],
            sources=a["sources"],
            targets=a["targets"],
            excluidos=a["excluidos"],
            caminhos=caminhos,
            veio_de=dict(zip(a["nos"].tolist(), a["veios"].tolist())),
            central_nos=a["central_nos"].tolist(),
            central_caminhos=a["central_caminhos"].tolist(),
            soltos=desachatar(a["soltos"], a["fim_dos_soltos"]),
        )
        geodos = Geodos(
            rotulos=a["rotulos"],
            sdf=sdf_da_superficie(primeiro)[0].astype(np.float32),
            centros=a["centros"],
            sdf_max=a["sdf_max"],
            tamanhos=a["tamanhos"],
        )
        caverna = Caverna(
            inicial=None,
            primeiro=primeiro,
            geodos=geodos,
            rede=rede,
            raios=a["raios"],
            tuneis=a["tuneis"],
            atravessados=desachatar(a["atravessados"], a["fim_dos_atravessados"]),
            final=a["matrix"],
            historico=a["historico"],
        )

    if seed_path(dados["seed_id"], seeds).exists():
        caverna.inicial = load_seed_matrix(dados["seed_id"], seeds)
    dados["caverna"] = caverna
    dados["matrix"] = caverna.final
    return dados
