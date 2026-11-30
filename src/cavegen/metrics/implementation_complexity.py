from __future__ import annotations

from pathlib import Path


def count_logical_lines(path: str | Path) -> int:
    """Conta linhas Python com código como uma medida simples do tamanho da implementação."""
    total = 0
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if stripped and not stripped.startswith("#"):
            total += 1
    return total
