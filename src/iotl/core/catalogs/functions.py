"""Catálogo de funciones reservadas del lenguaje Instinct."""

from __future__ import annotations


class FunctionCatalog:
    """Registro de funciones reservadas (see, name, ...) con su aridad."""

    def __init__(self) -> None:
        self._arity: dict[str, int] = {}

    def register(self, name: str, arity: int) -> None:
        if name in self._arity:
            raise ValueError(f"Función duplicada: {name}")
        self._arity[name] = arity

    def __contains__(self, name: str) -> bool:
        return name in self._arity

    def arity(self, name: str) -> int:
        return self._arity[name]

    def names(self) -> frozenset[str]:
        return frozenset(self._arity)
