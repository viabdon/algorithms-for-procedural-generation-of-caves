"""Define registros imutáveis para o cabeçalho PLY usados pelos leitores ASCII e binário."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal


PlyFormat = Literal["ascii", "binary_little_endian", "binary_big_endian"]


@dataclass(frozen=True, slots=True)
class PlyProperty:
    """Representa o nome e o tipo de uma propriedade escalar de vértice PLY."""

    name: str
    type_name: str


@dataclass(frozen=True, slots=True)
class PlyHeader:
    """Representa o formato PLY, a contagem e as propriedades dos vértices e a posição dos dados após
    end_header.
    """

    format: PlyFormat
    vertex_count: int
    vertex_properties: tuple[PlyProperty, ...]
    data_offset: int
