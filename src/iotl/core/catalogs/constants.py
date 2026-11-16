"""Catálogo de constantes del lenguaje Instinct."""

from __future__ import annotations


class ConstantCatalog:
    """Registro de constantes (NONE, GROUND, OBJECT, ALLY, ENEMY, ...)."""

    def __init__(self) -> None:
        self._values: dict[str, int] = {}

    def register(self, name: str, value: int) -> None:
        if name in self._values:
            raise ValueError(f"Constante duplicada: {name}")
        self._values[name] = value

    def __contains__(self, name: str) -> bool:
        return name in self._values

    def get(self, name: str) -> int:
        return self._values[name]

    def names(self) -> frozenset[str]:
        return frozenset(self._values)
