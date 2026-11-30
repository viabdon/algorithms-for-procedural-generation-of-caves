"""Desloca o zero e comprime um SDF antes de usá-lo como peso ou alvo.

As duas operações preservam a ordem dos voxels. Veja o README de src/cavegen/tools/sdf.
"""
import numpy as np


def deslocar_zero(sdf: np.ndarray, limiar: float) -> np.ndarray:
    """
        Passa o zero do campo para d = limiar: campo = d - limiar. Com limiar
        negativo o zero vai para fora da borda e tudo de dentro ganha |limiar|;
        com limiar positivo o zero entra na caverna. 0 devolve o mesmo campo.
        sdf: campo com sinal, em voxels.
        limiar: valor do SDF onde o zero passa a ficar, finito.
    """
    # NaN ou infinito passariam pela conta e estragariam o campo inteiro sem erro.
    if not np.isfinite(limiar):
        raise ValueError(f"O limiar precisa ser finito, veio {limiar}.")

    return (sdf - np.float32(limiar)).astype(np.float32)

def manipular_sdf(sdf: np.ndarray, limiar: float = 0.0,
                  escala_log: float | None = None) -> np.ndarray:
    """
        Aplica o limiar e depois o logaritmo, nesta ordem fixa. Deslocar antes
        mantém o zero exatamente no limiar, porque o log leva 0 em 0.
        sdf: campo com sinal, em voxels (o SDF base).
        limiar: valor do SDF onde o zero passa a ficar; 0 não desloca.
        escala_log: escala do comprimir_log; None não comprime.
    """
    campo = deslocar_zero(sdf, limiar)
    if escala_log is not None:
        campo = comprimir_log(campo, escala_log)
    return campo

def comprimir_log(sdf: np.ndarray, escala: float) -> np.ndarray:
    """Comprime o SDF com escala × sinal(d) × ln(1 + abs(d)).

    A fórmula preserva o sinal e o zero e reduz o peso de grandes distâncias. A escala deve ser
    finita e positiva.
    """
    # NaN passaria por um "escala <= 0" e zeraria o volume do CA sem nenhum erro.
    if not np.isfinite(escala) or escala <= 0:
        raise ValueError(f"A escala do logaritmo precisa ser finita e maior que 0, veio {escala}.")

    return (escala * np.sign(sdf) * np.log1p(np.abs(sdf))).astype(np.float32)
