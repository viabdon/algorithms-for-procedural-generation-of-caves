"""Confere as regras da caverna montada a partir dos geodos do CA (cavegen/tools/ca_geodes).

    uv run --locked --extra test poe test-um tests/test_ca_geodes.py
"""
import tempfile
import unittest
from collections import Counter
from pathlib import Path

import numpy as np

from cavegen.core.seed import numpy_rng
from cavegen.generators.cellular_automata.seeds import generate_seed_matrix
from cavegen.metrics.connectivity import connected_components
from cavegen.tools.ca_geodes.generator import (
    Geodos,
    encontrar_geodos,
    escavar_tuneis,
    escavar_tunel,
    gerar_caverna,
    gerar_rede,
    raios_dos_geodos,
    segundo_ca,
    sortear_inicial,
)
from cavegen.tools.ca_geodes.plot import ETAPAS, figura_progressao
from cavegen.tools.ca_geodes.results import load_result, load_result_info, run_and_save
from cavegen.tools.random_walk_points.generator import (
    INICIAL,
    Caminho,
    Rede,
    montar_vizinhos,
    separar_componentes,
    target_mais_proximo,
)
from cavegen.tools.sdf.sdf import sdf_da_superficie

# Grade pequena para os testes rodarem rápido.
LADO_TESTE = 32
# Na grade de 32 a proporção padrão (0,22) dá geodos de menos; 0,25 dá uma dúzia.
PROPORCAO_TESTE = 0.25
PEQUENA = {"lado": LADO_TESTE, "proporcao": PROPORCAO_TESTE}

def grade_com_cubos(lado: int, cubos: list) -> np.ndarray:
    """
        Grade booleana com cubos de vazio.
        lado: lado da grade.
        cubos: lista de (inicio, fim) por eixo, como ((d0, d1), (h0, h1), (w0, w1)).
    """
    vazio = np.zeros((lado, lado, lado), dtype=bool)
    for cubo in cubos:
        vazio[tuple(slice(i, f) for i, f in cubo)] = True
    return vazio

class GeodosTests(unittest.TestCase):
    def test_centro_e_o_voxel_de_maior_sdf(self):
        vazio = grade_com_cubos(16, [((4, 9), (4, 9), (4, 9))])

        geodos = encontrar_geodos(vazio)

        self.assertEqual(len(geodos), 1)
        np.testing.assert_array_equal(geodos.centros[0], [6, 6, 6])
        self.assertEqual(geodos.sdf_max[0], 2.0)
        self.assertEqual(geodos.tamanhos[0], 125)

    def test_empate_vai_para_o_mais_perto_do_centroide(self):
        # Barra 3x3x7: o miolo (5, 5, 5) a (5, 5, 9) empata em SDF 1. Na ordem da
        # grade venceria o (5, 5, 5); o centroide fica em w = 7.
        vazio = grade_com_cubos(16, [((4, 7), (4, 7), (4, 11))])

        geodos = encontrar_geodos(vazio)

        np.testing.assert_array_equal(geodos.centros[0], [5, 5, 7])

    def test_empate_total_vai_para_o_primeiro_na_ordem_da_grade(self):
        # Cubo 4x4x4: os 8 voxels do miolo empatam no SDF e na distância ao centroide.
        vazio = grade_com_cubos(16, [((4, 8), (4, 8), (4, 8))])

        geodos = encontrar_geodos(vazio)

        np.testing.assert_array_equal(geodos.centros[0], [5, 5, 5])

    def test_buraco_fechado_entra_no_geodo(self):
        # Casca de vazio com rocha dentro: o flood fill junta tudo num geodo só, e o
        # centro cai na rocha do meio, longe da borda.
        vazio = grade_com_cubos(16, [((3, 10), (3, 10), (3, 10))])
        vazio[5:8, 5:8, 5:8] = False

        geodos = encontrar_geodos(vazio)

        self.assertEqual(len(geodos), 1)
        self.assertEqual(geodos.tamanhos[0], 7 ** 3)
        np.testing.assert_array_equal(geodos.centros[0], [6, 6, 6])
        self.assertFalse(vazio[6, 6, 6])

    def test_geodos_so_se_juntam_por_face(self):
        vazio = np.zeros((8, 8, 8), dtype=bool)
        vazio[2, 2, 2] = vazio[3, 3, 2] = True

        self.assertEqual(len(encontrar_geodos(vazio)), 2)

    def test_sdf_e_um_campo_so_da_grade_inteira(self):
        vazio = grade_com_cubos(16, [((2, 5), (2, 5), (2, 5)), ((9, 13), (9, 13), (9, 13))])

        geodos = encontrar_geodos(vazio)

        np.testing.assert_array_equal(geodos.sdf, sdf_da_superficie(vazio)[0])
        self.assertEqual(set(np.unique(geodos.rotulos).tolist()), {0, 1, 2})

    def test_pontos_trocam_os_eixos_para_x_y_z(self):
        geodos = Geodos(np.zeros((1, 1, 1)), np.zeros((1, 1, 1)), np.array([[1, 2, 3]]),
                        np.zeros(1), np.ones(1))

        np.testing.assert_array_equal(geodos.pontos, [[3.0, 2.0, 1.0]])

class RedeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cavernas = [gerar_caverna(seed, **PEQUENA) for seed in range(4)]

    def test_inicial_igual_a_seed_do_ca(self):
        inicial = sortear_inicial(LADO_TESTE, 0.25, numpy_rng(7))

        np.testing.assert_array_equal(inicial, generate_seed_matrix(LADO_TESTE, 0.25, 7))

    def test_mesma_seed_da_a_mesma_caverna(self):
        de_novo = gerar_caverna(0, **PEQUENA)

        np.testing.assert_array_equal(de_novo.final, self.cavernas[0].final)
        self.assertEqual(de_novo.rede.central_nos, self.cavernas[0].rede.central_nos)

    def test_menos_de_2_geodos_e_erro(self):
        with self.assertRaises(ValueError):
            gerar_rede(np.zeros((1, 3)), numpy_rng(0))
        with self.assertRaises(ValueError):
            gerar_caverna(0, proporcao=0.05, lado=LADO_TESTE)

    def test_source_vai_ao_target_de_centro_mais_proximo(self):
        for caverna in self.cavernas:
            rede = caverna.rede
            for caminho in rede.caminhos:
                if caminho.etapa == INICIAL:
                    esperado = target_mais_proximo(rede.pontos[caminho.origem], rede.pontos,
                                                   rede.targets)
                    self.assertEqual(caminho.destino, esperado)

    def test_ligacoes_sao_segmentos_retos_entre_centros(self):
        for caverna in self.cavernas:
            pontos = caverna.geodos.pontos
            for caminho in caverna.rede.caminhos:
                np.testing.assert_array_equal(
                    caminho.pontos, pontos[[caminho.origem, caminho.destino]])

    def test_rede_termina_toda_conectada(self):
        for caverna in self.cavernas:
            componentes = separar_componentes(montar_vizinhos(caverna.rede.caminhos))
            self.assertEqual(len(componentes), 1)
            self.assertEqual(componentes[0], caverna.rede.nos)

    def test_target_isolado_fica_no_volume_e_fora_da_rede(self):
        isolados = 0
        for caverna in self.cavernas:
            rotulos = caverna.geodos.rotulos
            pontas = {no for c in caverna.rede.caminhos for no in (c.origem, c.destino)}
            for target in caverna.rede.excluidos.tolist():
                isolados += 1
                self.assertNotIn(target, caverna.rede.nos)
                self.assertNotIn(target, pontas)
                self.assertTrue(caverna.primeiro[rotulos == target + 1].all())
        self.assertGreater(isolados, 0, "nenhuma caverna de teste teve target isolado")

class TunelTests(unittest.TestCase):
    def test_raio_vem_do_sdf_do_geodo(self):
        np.testing.assert_allclose(raios_dos_geodos(np.array([0.0, 1.5]), 2.0, 2.0), [2.0, 5.0])
        with self.assertRaises(ValueError):
            raios_dos_geodos(np.array([0.0]), 1.0, 0.0)

    def test_tunel_afina_em_linha_reta_de_uma_ponta_a_outra(self):
        grade = np.zeros((40, 40, 40), dtype=bool)

        escavar_tunel(grade, np.array([20.0, 20.0, 5.0]), np.array([20.0, 20.0, 35.0]), 4.0, 1.0)

        # Na ponta a o raio é 4, na b é 1 e no meio é 2,5.
        self.assertTrue(grade[20, 24, 5])
        self.assertFalse(grade[20, 25, 5])
        self.assertTrue(grade[20, 21, 35])
        self.assertFalse(grade[20, 22, 35])
        self.assertTrue(grade[20, 22, 20])
        self.assertFalse(grade[20, 23, 20])
        # A ponta é arredondada e não passa do raio dela.
        self.assertTrue(grade[20, 20, 1])
        self.assertFalse(grade[20, 20, 0])

    def test_tunel_perto_da_parede_nao_sai_da_grade(self):
        grade = np.zeros((10, 10, 10), dtype=bool)

        escavar_tunel(grade, np.array([0.0, 0.0, 0.0]), np.array([9.0, 9.0, 9.0]), 3.0, 3.0)

        self.assertTrue(grade[0, 0, 0] and grade[9, 9, 9])

    def test_tunel_que_cruza_um_terceiro_geodo_fica_registrado(self):
        cubos = [((14, 17), (14, 17), (w, w + 3)) for w in (4, 14, 24)]
        geodos = encontrar_geodos(grade_com_cubos(32, cubos))
        pontos = geodos.pontos
        rede = Rede(pontos, np.array([0]), np.array([2]),
                    caminhos=[Caminho(0, 2, pontos[[0, 2]], INICIAL)])

        tuneis, atravessados = escavar_tuneis(rede, geodos, np.ones(3))

        self.assertEqual(atravessados, [[1]])
        self.assertTrue(tuneis[15, 15, 10])

class SegundoCATests(unittest.TestCase):
    def test_peso_do_tunel_liga_dois_geodos(self):
        cubos = [((13, 18), (13, 18), (w, w + 5)) for w in (4, 22)]
        primeiro = grade_com_cubos(32, cubos)
        tuneis = np.zeros_like(primeiro)
        escavar_tunel(tuneis, np.array([15.0, 15.0, 6.0]), np.array([15.0, 15.0, 24.0]), 4.0, 4.0)
        peso = sdf_da_superficie(primeiro | tuneis)[0]

        final, historico = segundo_ca(primeiro, peso, 10, 40)

        self.assertEqual(connected_components(final, 6)[1], 1)
        self.assertTrue(final[15, 15, 15])
        self.assertEqual(len(historico), 41)

    def test_tunel_fino_so_abre_se_entrar_escavado(self):
        # Por que a etapa 13 mudou em 28/11/2026: com raio 2,5, o túnel que entra só
        # pelo peso não abre; escavado na matriz inicial, ele segura os dois geodos.
        cubos = [((13, 18), (13, 18), (w, w + 5)) for w in (4, 22)]
        primeiro = grade_com_cubos(32, cubos)
        tuneis = np.zeros_like(primeiro)
        escavar_tunel(tuneis, np.array([15.0, 15.0, 6.0]), np.array([15.0, 15.0, 24.0]), 2.5, 2.5)
        peso = sdf_da_superficie(primeiro | tuneis)[0]

        so_peso, _ = segundo_ca(primeiro, peso, 10, 12)
        escavado, _ = segundo_ca(primeiro | tuneis, peso, 10, 12)

        self.assertEqual(connected_components(so_peso, 6)[1], 2)
        self.assertEqual(connected_components(escavado, 6)[1], 1)

    def test_caverna_parte_dos_geodos_com_os_tuneis_escavados(self):
        caverna = gerar_caverna(0, **PEQUENA)
        escavado = caverna.primeiro | caverna.tuneis

        esperado, _ = segundo_ca(escavado, sdf_da_superficie(escavado)[0])

        np.testing.assert_array_equal(caverna.final, esperado)

    def test_regra_antiga_parte_so_dos_geodos(self):
        caverna = gerar_caverna(0, tuneis_na_inicial=False, **PEQUENA)
        peso = sdf_da_superficie(caverna.primeiro | caverna.tuneis)[0]

        esperado, _ = segundo_ca(caverna.primeiro, peso)

        np.testing.assert_array_equal(caverna.final, esperado)

    def test_regra_antiga_fica_gravada(self):
        with tempfile.TemporaryDirectory() as pasta:
            resultados, seeds = Path(pasta) / "results", Path(pasta) / "seeds"
            antiga = run_and_save(0, directory=resultados, seeds=seeds,
                                  tuneis_na_inicial=False, **PEQUENA)
            atual = run_and_save(0, directory=resultados, seeds=seeds, **PEQUENA)

            self.assertEqual(load_result_info(int(antiga.stem[-3:]), resultados)
                             ["inicial_segundo"], "geodos")
            self.assertEqual(load_result_info(int(atual.stem[-3:]), resultados)
                             ["inicial_segundo"], "geodos+tuneis")

    def test_caverna_padrao_junta_a_rede_num_pedaco(self):
        caverna = gerar_caverna(0)
        rotulos, _ = connected_components(caverna.final, 6)
        pedaco_de = [rotulos[tuple(caverna.geodos.centros[no])] for no in caverna.rede.nos]
        maior = Counter(r for r in pedaco_de if r).most_common(1)[0][1]

        self.assertGreaterEqual(maior / len(caverna.rede.nos), 0.9)

class GravacaoEFiguraTests(unittest.TestCase):
    def test_resultado_gravado_volta_igual(self):
        with tempfile.TemporaryDirectory() as pasta:
            resultados, seeds = Path(pasta) / "results", Path(pasta) / "seeds"
            caverna = gerar_caverna(2, **PEQUENA)

            destino = run_and_save(2, **PEQUENA, directory=resultados, seeds=seeds)
            dados = load_result(int(destino.stem[-3:]), resultados, seeds)
            lida = dados["caverna"]

            np.testing.assert_array_equal(lida.final, caverna.final)
            np.testing.assert_array_equal(lida.inicial, caverna.inicial)
            np.testing.assert_array_equal(lida.tuneis, caverna.tuneis)
            np.testing.assert_array_equal(lida.geodos.sdf, caverna.geodos.sdf)
            np.testing.assert_array_equal(lida.geodos.centros, caverna.geodos.centros)
            self.assertEqual(lida.atravessados, caverna.atravessados)
            self.assertEqual(lida.rede.central_nos, caverna.rede.central_nos)
            self.assertEqual(lida.rede.soltos, caverna.rede.soltos)
            self.assertEqual([(c.origem, c.destino, c.etapa) for c in lida.rede.caminhos],
                             [(c.origem, c.destino, c.etapa) for c in caverna.rede.caminhos])
            self.assertEqual(dados["borda_segundo"], "nearest")

    def test_seed_repetida_reaproveita_o_arquivo(self):
        with tempfile.TemporaryDirectory() as pasta:
            resultados, seeds = Path(pasta) / "results", Path(pasta) / "seeds"

            ids = [load_result(int(run_and_save(seed, **PEQUENA, directory=resultados,
                                                seeds=seeds).stem[-3:]),
                               resultados, seeds)["seed_id"] for seed in (1, 1, 3)]

            self.assertEqual(ids, [1, 1, 2])
            self.assertEqual(len(list(seeds.glob("seed_*.npz"))), 2)

    def test_slider_tem_as_seis_etapas(self):
        figura = figura_progressao(gerar_caverna(1, **PEQUENA), "teste")

        passos = figura.layout.sliders[0].steps
        self.assertEqual([p.label for p in passos], list(ETAPAS))
        # A caverna final só aparece na última etapa.
        nomes = [t.name for t in figura.data]
        final = nomes.index("caverna final")
        self.assertEqual([p.args[0]["visible"][final] for p in passos], [False] * 5 + [True])

if __name__ == "__main__":
    unittest.main()
