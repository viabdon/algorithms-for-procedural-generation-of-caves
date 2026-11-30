"""Lê nuvens F32 em lotes. Cada ponto tem sete float32: XYZ, refletância NIR e RGB.

O arquivo é mapeado em modo somente leitura. Os lotes retornam apenas XYZ da superfície
observada.
"""

from __future__ import annotations
from pathlib import Path
import numpy as np
from collections.abc import Iterator

# Estrutura de um arquivo .f32:
# O arquivo é um binário contendo uma sequência de números float32.
# Cada ponto da nuvem é descrito por 7 atributos, sempre nesta ordem:
#
#   [x_coord] [y_coord] [z_coord] [nir_reflectance] [red] [green] [blue]
#
#   Portanto, o arquivo inteiro é:
#
#   ponto_1: x y z nir r g b | ponto_2: x y z nir r g b | ...
#


ATTRIBUTES_PER_POINT = 7
BYTES_PER_POINT = ATTRIBUTES_PER_POINT*np.dtype(np.float32).itemsize
COL_X_INDEX = 0
COL_Y_INDEX = 1
COL_Z_INDEX = 2
COL_NIR_INDEX = 3  # refletância no infravermelho próximo (sempre descartada)
COL_R_INDEX = 4
COL_G_INDEX = 5
COL_B_INDEX = 6

XYZ_COLUMNS = [COL_X_INDEX, COL_Y_INDEX, COL_Z_INDEX]
RGB_COLUMNS = [COL_R_INDEX, COL_G_INDEX, COL_B_INDEX]

def count_f32_points(path: str | Path) -> int:
    """Valida o tamanho do F32 e retorna o número de pontos."""

    file_path: Path = Path(path)

    if not file_path.exists():
      raise FileNotFoundError(f"The .f32 file does not exist in the specified path: {file_path}")

    if not (file_path.is_file()):
        raise ValueError(f"The specified path is not of the .f32 format: {file_path}")

    file_byte_size: int = file_path.stat().st_size

    # O tamanho do arquivo deve ser múltiplo do tamanho de um registro.

    if (file_byte_size % BYTES_PER_POINT != 0):
        raise ValueError(f"The file found on the path: {file_path}, has a size of {file_byte_size} Bytes, which isn't a multiple of {BYTES_PER_POINT} as it is expected.")

    # A divisão inteira retorna a quantidade de registros.
    points_amount: int = file_byte_size // BYTES_PER_POINT
    return points_amount

def open_f32_records(path: str | Path) -> np.memmap:
    """Mapeia os registros validados em modo somente leitura, no formato (n_points, 7)."""

    # Valida o arquivo e obtém a quantidade de pontos.
    points_amount: int = count_f32_points(path)


    if points_amount == 0:
        raise ValueError(f"Cannot memory-map an empty .f32 file: {path}")

    # Mapeia os dados com np.memmap sem carregar a nuvem inteira.
    memmapped_data = np.memmap(path, dtype=np.float32, mode='r', shape=(points_amount,ATTRIBUTES_PER_POINT))

    return memmapped_data

def iter_f32_xyz(path: str | Path, batch_size: int) -> Iterator[np.ndarray]:
    """Gera lotes XYZ de float32 com até batch_size pontos."""

    if isinstance(batch_size, bool) or not isinstance(batch_size, (int, np.integer)):
        raise TypeError("batch_size must be an integer.")
    if batch_size <= 0:
        raise ValueError(f"The value of `batch_size` (currently: {batch_size}) must be a positive integer.")

    records = open_f32_records(path)
    points_amount: int = records.shape[0]

    for start in range(0, points_amount, batch_size):
        stop = min(start + batch_size, points_amount)
        xyz = records[start:stop, XYZ_COLUMNS]
        yield xyz
