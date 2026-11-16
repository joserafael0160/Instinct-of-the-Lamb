"""Catálogo de acciones del lenguaje Instinct.

Registra clases de Action. Añadir una acción nueva es registrar su clase;
el parser y el intérprete no cambian.
"""

from __future__ import annotations

from iotl.core.ast.base import Expression
from iotl.core.ast.instructions.actions import (
    Action,
    Attack,
    Consume,
    Move,
    Reproduce,
    Roar,
    Say,
    Wait,
)


class ActionCatalog:
    """Registro de acciones con su clase (que expone NAME, ARITY)."""

    def __init__(self) -> None:
        self._registry: dict[str, type[Action]] = {}

    def register(self, factory: type[Action]) -> None:
        name = factory.NAME
        if not name:
            raise ValueError(f"Acción sin NAME: {factory}")
        if name in self._registry:
            raise ValueError(f"Acción duplicada: {name}")
        self._registry[name] = factory

    def __contains__(self, name: str) -> bool:
        return name in self._registry

    def arity(self, name: str) -> int:
        return self._registry[name].ARITY

    def consumes_turn(self, name: str) -> bool:
        return self._registry[name].CONSUMES_TURN

    def create(
        self,
        name: str,
        args: tuple[Expression, ...],
        line: int,
        column: int,
    ) -> Action:
        factory = self._registry[name]
        return factory(args=args, line=line, column=column)

    def names(self) -> frozenset[str]:
        return frozenset(self._registry)


def register_base_actions(catalog: ActionCatalog) -> None:
    """Registra las 7 acciones base del lenguaje."""
    for cls in (Wait, Move, Attack, Consume, Reproduce, Roar, Say):
        catalog.register(cls)
