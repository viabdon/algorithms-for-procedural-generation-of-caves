"""Testes adversariais do revisor para a tool ca_geodes e para o ler_grade do sdf.py.

    uv run --locked --extra test poe test-um tests/test_ca_geodes_revisor.py
"""
import os
import tempfile
import unittest
from pathlib import Path

import numpy as np

from cavegen.generators.random_walk.voxelizacao import classificar
from cavegen.tools.ca_geodes.generator import (
    encontrar_geodos,
    escavar_tunel,
    gerar_caverna,
)
from cavegen.tools.ca_geodes.results import achatar, desachatar
from cavegen.tools.random_walk_points.results import load_result as load_rw
from cavegen.tools.random_walk_points.results import run_and_save as run_rw
from cavegen.tools.sdf.sdf import gravar_campo, sdf_da_classificacao

LADO_TESTE = 32
# Na grade de 32 a proporção padrão (0,22) dá geodos de menos; 0,25 dá uma dúzia.
PROPORCAO_TESTE = 0.25
PEQUENA = {"lado": LADO_TESTE, "proporcao": PROPORCAO_TESTE}

def grade_com_caixas(shape: tuple, caixas: list) -> np.ndarray:
    """
        Grade booleana com caixas de vazio.
        caixas: lista de (inicio, fim), cada um com 3 índices [d, h, w].
    """
    vazio = np.zeros(shape, dtype=bool)
    for inicio, fim in caixas:
        vazio[tuple(slice(i, f) for i, f in zip(inicio, fim))] = True
    return vazio

def tunel_por_forca_bruta(shape: tuple, a, b, raio_a: float, raio_b: float) -> np.ndarray:
    """A regra do README aplicada voxel a voxel na grade inteira, sem recorte."""
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    voxels = np.stack(np.meshgrid(*[np.arange(n) for n in shape], indexing="ij"),
                      axis=-1).astype(float)
    direcao = b - a
    comprimento2 = float(direcao @ direcao)
    if comprimento2 == 0:
        t = np.zeros(shape)
    else:
        t = np.clip((voxels - a) @ direcao / comprimento2, 0.0, 1.0)
    distancia = np.linalg.norm(voxels - (a + t[..., None] * direcao), axis=-1)
    return distancia <= raio_a + (raio_b - raio_a) * t

class CentroRevisorTests(unittest.TestCase):
    def test_empate_exato_vai_para_o_menor_indice(self):
        # Geodo simétrico pela troca cíclica dos eixos: os três voxels de SDF máximo
        # (5, 5, 7), (5, 7, 5) e (7, 5, 5) estão à mesma distância exata do
        # centroide, que fica na diagonal. O README manda o de menor índice, o
        # (5, 5, 7); o arredondamento do np.linalg.norm escolhe outro.
        vazio = grade_com_caixas((14, 14, 14), [((3, 3, 5), (9, 7, 10)),
                                                ((2, 5, 2), (4, 8, 4))])
        vazio = vazio | vazio.transpose(1, 2, 0) | vazio.transpose(2, 0, 1)

        geodos = encontrar_geodos(vazio)

        self.assertEqual(len(geodos), 1)
        np.testing.assert_array_equal(geodos.centros[0], [5, 5, 7])

    def test_grade_nao_cubica_mantem_zyx(self):
        vazio = grade_com_caixas((8, 12, 20), [((2, 3, 10), (5, 6, 13)),
                                               ((2, 7, 2), (5, 10, 5))])

        geodos = encontrar_geodos(vazio)

        self.assertEqual(geodos.rotulos.shape, (8, 12, 20))
        np.testing.assert_array_equal(geodos.centros, [[3, 4, 11], [3, 8, 3]])
        np.testing.assert_array_equal(geodos.pontos, [[11, 4, 3], [3, 8, 3]])
        for i, centro in enumerate(geodos.centros):
            self.assertEqual(geodos.rotulos[tuple(centro)], i + 1)

class TunelRevisorTests(unittest.TestCase):
    def test_recorte_igual_a_forca_bruta_em_grade_nao_cubica(self):
        shape = (12, 17, 23)
        casos = [
            ((0.0, 0.0, 0.0), (11.0, 16.0, 22.0), 3.0, 1.0),
            ((-2.0, 8.0, 5.0), (6.0, 20.0, 25.0), 2.5, 4.0),
            ((5.0, 5.0, 5.0), (5.0, 5.0, 5.0), 2.2, 2.2),
            ((11.0, 0.0, 22.0), (0.0, 16.0, 0.0), 1.0, 1.0),
            ((3.0, 4.0, 1.0), (3.0, 4.0, 21.0), 0.5, 3.5),
        ]
        for a, b, ra, rb in casos:
            with self.subTest(a=a, b=b):
                grade = np.zeros(shape, dtype=bool)
                escavar_tunel(grade, np.array(a), np.array(b), ra, rb)
                np.testing.assert_array_equal(grade, tunel_por_forca_bruta(shape, a, b, ra, rb))

    def test_tunel_fora_da_grade_nao_escava_nada(self):
        grade = np.zeros((10, 10, 10), dtype=bool)

        escavar_tunel(grade, np.array([30.0, 30.0, 30.0]), np.array([40.0, 40.0, 40.0]), 2.0, 2.0)

        self.assertFalse(grade.any())

class ReprodutibilidadeRevisorTests(unittest.TestCase):
    def test_mesma_seed_igual_em_tudo_e_sem_rng_global(self):
        np.random.seed(123)
        uma = gerar_caverna(5, **PEQUENA)
        np.random.seed(999)
        np.random.random(1000)
        outra = gerar_caverna(5, **PEQUENA)

        for campo in ("inicial", "primeiro", "tuneis", "final", "raios", "historico"):
            np.testing.assert_array_equal(getattr(uma, campo), getattr(outra, campo))
        np.testing.assert_array_equal(uma.geodos.centros, outra.geodos.centros)
        self.assertEqual(uma.atravessados, outra.atravessados)
        self.assertEqual([(c.origem, c.destino, c.etapa) for c in uma.rede.caminhos],
                         [(c.origem, c.destino, c.etapa) for c in outra.rede.caminhos])

    def test_seed_diferente_muda_a_caverna(self):
        self.assertFalse(np.array_equal(gerar_caverna(5, **PEQUENA).final,
                                        gerar_caverna(6, **PEQUENA).final))

class AchatarRevisorTests(unittest.TestCase):
    def test_listas_vazias_voltam_iguais_pelo_npz(self):
        casos = [[], [[]], [[], []], [[], [3, 1], []], [[7], [], [2, 2, 5]]]
        with tempfile.TemporaryDirectory() as pasta:
            for listas in casos:
                with self.subTest(listas=listas):
                    arquivo = Path(pasta) / "a.npz"
                    valores, fins = achatar(listas)
                    np.savez_compressed(arquivo, valores=valores, fins=fins)
                    with np.load(arquivo) as a:
                        self.assertEqual(desachatar(a["valores"], a["fins"]), listas)

class LerGradeRevisorTests(unittest.TestCase):
    def test_grade_de_superficie_continua_como_antes(self):
        # O GA (genetico/campos.py) depende disto: nome = stem, metadata gravada,
        # e surface_voxels vence se o npz também tiver um matrix.
        cheio = np.zeros((12, 12, 12), dtype=bool)
        cheio[3:9, 3:9, 3:9] = True
        cheio[5:7, 5:7, 5:7] = False
        with tempfile.TemporaryDirectory() as pasta:
            pasta = Path(pasta)
            resultados = pasta / "uma_tool" / "results"
            resultados.mkdir(parents=True)
            entrada = resultados / "caixa_surface_64.npz"
            np.savez_compressed(entrada, surface_voxels=cheio.astype(np.uint8),
                                metadata=np.array("meta"), matrix=~cheio)

            campo = gravar_campo(entrada, escala_log=2.0, pasta=pasta / "npz")

            self.assertEqual(campo.name, "caixa_surface_64_sdf_log2.npz")
            with np.load(campo) as c:
                self.assertEqual(set(c.files), {"sdf", "borda", "interno", "convencao", "limiar",
                                                "entrada", "sha256_entrada", "versao",
                                                "escala_log", "metadata"})
                self.assertEqual(str(c["metadata"]), "meta")
                # Interno da casca da superfície: o oco e a parede longe da água.
                self.assertTrue(c["interno"][6, 6, 6])

    def test_caminho_relativo_tambem_leva_o_nome_da_ferramenta(self):
        # Rodando de dentro da pasta results da ferramenta, o nome perde a ferramenta:
        # sai "_result_001_sdf.npz", porque Path("result_001.npz").parent.name é "".
        vazio = np.zeros((8, 8, 8), dtype=bool)
        vazio[2:6, 2:6, 2:6] = True
        antes = Path.cwd()
        with tempfile.TemporaryDirectory() as pasta:
            resultados = Path(pasta) / "uma_tool" / "results"
            resultados.mkdir(parents=True)
            np.savez_compressed(resultados / "result_001.npz", matrix=vazio)
            try:
                os.chdir(resultados)
                campo = gravar_campo(Path("result_001.npz"), pasta=Path(pasta) / "npz")
            finally:
                os.chdir(antes)

        self.assertEqual(campo.name, "uma_tool_result_001_sdf.npz")

class ContratoSdfDoVolumeRevisorTests(unittest.TestCase):
    """
        docs/relatorios/historico/architecture.md: no SDF sintético de um volume gerado, positivo no
        vazio, negativo no sólido e zero no vazio que toca sólido por face. O
        caminho antigo (peso.py) seguia isso pelo classificar do RW; o novo
        (gravar_campo com "matrix") usa o flood fill da superfície.
    """
    def test_rocha_cercada_de_vazio_fica_negativa(self):
        vazio = np.zeros((12, 12, 12), dtype=bool)
        vazio[2:10, 2:10, 2:10] = True
        vazio[5:7, 5:7, 5:7] = False  # bloco de rocha solto dentro do vazio
        with tempfile.TemporaryDirectory() as pasta:
            resultados = Path(pasta) / "uma_tool" / "results"
            resultados.mkdir(parents=True)
            entrada = resultados / "result_001.npz"
            np.savez_compressed(entrada, matrix=vazio)

            campo = gravar_campo(entrada, pasta=Path(pasta) / "npz")
            with np.load(campo) as c:
                sdf = c["sdf"]

        self.assertTrue(np.all(sdf[~vazio] < 0), "rocha com SDF >= 0")
        self.assertEqual(float(sdf[4, 5, 5]), 0.0)  # vazio encostado no bloco de rocha
        np.testing.assert_array_equal(sdf, sdf_da_classificacao(classificar(vazio))[0])

    def test_random_walk_points_seed_7_igual_ao_caminho_antigo(self):
        # Na seed 7 os tubos fecham 2 voxels de rocha; o teste vizinho usa a seed 3,
        # que não fecha nenhum.
        with tempfile.TemporaryDirectory() as pasta:
            pasta = Path(pasta)
            resultados = pasta / "random_walk_points" / "results"
            destino = run_rw(7, directory=resultados)
            campo = gravar_campo(destino, pasta=pasta / "npz")
            dados = load_rw(1, resultados)
            with np.load(campo) as c:
                novo = c["sdf"]

        antigo, _, _ = sdf_da_classificacao(dados["classificacao"])
        self.assertEqual(int((novo != antigo).sum()), 0)

if __name__ == "__main__":
    unittest.main()
