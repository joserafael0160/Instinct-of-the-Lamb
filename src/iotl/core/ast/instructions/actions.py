"""Jerarquía de acciones del lenguaje Instinct (las 7 de la base)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from iotl.core.ast.base import Expression
from iotl.core.ast.instructions.base import ExecutionContext, Instruction


@dataclass(frozen=True)
class Action(Instruction):
    """Base abstracta de acciones.

    Toda acción evalúa sus argumentos y delega el efecto al contexto
    a través de `execute_action`. Las subclases solo declaran NAME,
    ARITY y (opcionalmente) CONSUMES_TURN.

    Para añadir una acción nueva:
    1. Subclasear Action.
    2. Declarar NAME y ARITY.
    3. Registrarla en el ActionCatalog.
    """

    args: tuple[Expression, ...]
    line: int
    column: int

    NAME: ClassVar[str] = ""
    ARITY: ClassVar[int] = 0
    CONSUMES_TURN: ClassVar[bool] = True

    def execute(self, context: ExecutionContext) -> int | None:
        evaluated = tuple(arg.evaluate(context) for arg in self.args)
        context.execute_action(self.NAME, evaluated, self.line, self.column)
        return None


@dataclass(frozen=True)
class Wait(Action):
    """wait(n): no hace nada durante n turnos."""

    NAME: ClassVar[str] = "wait"
    ARITY: ClassVar[int] = 1


@dataclass(frozen=True)
class Move(Action):
    """move(dx, dy, speed): avanza hasta speed casillas."""

    NAME: ClassVar[str] = "move"
    ARITY: ClassVar[int] = 3


@dataclass(frozen=True)
class Attack(Action):
    """attack(dx, dy, damage): golpea lo adyacente."""

    NAME: ClassVar[str] = "attack"
    ARITY: ClassVar[int] = 3


@dataclass(frozen=True)
class Consume(Action):
    """consume(dx, dy, damage, heal): daña y cura."""

    NAME: ClassVar[str] = "consume"
    ARITY: ClassVar[int] = 4


@dataclass(frozen=True)
class Reproduce(Action):
    """reproduce(dx, dy, health): crea una cría."""

    NAME: ClassVar[str] = "reproduce"
    ARITY: ClassVar[int] = 3


@dataclass(frozen=True)
class Roar(Action):
    """roar(value): emite un rugido."""

    NAME: ClassVar[str] = "roar"
    ARITY: ClassVar[int] = 1


@dataclass(frozen=True)
class Say(Action):
    """say(value): muestra un texto. NO consume turno."""

    NAME: ClassVar[str] = "say"
    ARITY: ClassVar[int] = 1
    CONSUMES_TURN: ClassVar[bool] = False
