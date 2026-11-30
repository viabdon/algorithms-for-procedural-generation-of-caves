from __future__ import annotations

from contextlib import contextmanager
from typing import Callable, Iterator


@contextmanager
def gpu_sampler() -> Iterator[Callable[[], tuple[int, int] | None] | None]:
    """Inicializa o NVML uma vez e fornece uma leitura de utilização (%) e memória usada (bytes).

    Retorna None quando não há GPU monitorável. Encerra o NVML ao sair.
    """
    try:
        import pynvml
    except ImportError:
        yield None
        return

    try:
        pynvml.nvmlInit()
        handle = pynvml.nvmlDeviceGetHandleByIndex(0)
    except Exception:
        yield None
        return

    def read() -> tuple[int, int] | None:
        try:
            util = pynvml.nvmlDeviceGetUtilizationRates(handle)
            mem = pynvml.nvmlDeviceGetMemoryInfo(handle)
            return int(util.gpu), int(mem.used)
        except Exception:
            return None

    try:
        yield read
    finally:
        try:
            pynvml.nvmlShutdown()
        except Exception:
            pass
