from __future__ import annotations

from cavegen.core.volume import Volume3D


class PCGRL3DGenerator:
    """Reserva a interface de inferência do PCGRL.

    O ambiente de treino deve medir conectividade, proporção de ar e componentes isolados. Veja
    docs/relatorios/historico/plano-redes-neurais.md.
    """

    def __init__(self, checkpoint_path: str | None = None) -> None:
        self.checkpoint_path = checkpoint_path

    def generate(self, shape: tuple[int, int, int], seed: int | None = None) -> Volume3D:
        raise NotImplementedError("PCGRL3DGenerator will be implemented after the classical baseline pipeline is stable.")
