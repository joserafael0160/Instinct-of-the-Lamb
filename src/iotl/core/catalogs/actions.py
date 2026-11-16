"""Catálogo de acciones del lenguaje Instinct.

En la base, se pobla en la Fase 5 con las 7 acciones (wait, move, attack,
consume, reproduce, roar, say). Las extensiones añaden las suyas.
"""

from __future__ import annotations


class ActionCatalog:
    """Registro de acciones con su aridad."""

    def __init__(self) -> None:
        self._arity: dict[str, int] = {}

    def register(self, name: str, arity: int) -> None:
        if name in self._arity:
            raise ValueError(f"Acción duplicada: {name}")
        self._arity[name] = arity

    def __contains__(self, name: str) -> bool:
        return name in self._arity

    def arity(self, name: str) -> int:
        return self._arity[name]

    def names(self) -> frozenset[str]:
        return frozenset(self._arity)
