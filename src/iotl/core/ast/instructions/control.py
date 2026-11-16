"""Instrucciones de control de flujo: Label, Goto, IfGoto."""

from __future__ import annotations

from dataclasses import dataclass

from iotl.core.ast.base import Expression
from iotl.core.ast.instructions.base import ExecutionContext, Instruction


def _truthy(value: int | str) -> bool:
    """0 y "" son falsos; todo lo demás es verdadero."""
    if isinstance(value, int):
        return value != 0
    return value != ""


@dataclass(frozen=True)
class Label(Instruction):
    """Etiqueta. No hace nada en ejecución; el parser la indexa."""

    name: str
    line: int
    column: int

    def execute(self, context: ExecutionContext) -> int | None:
        return None


@dataclass(frozen=True)
class Goto(Instruction):
    """Salto incondicional a una etiqueta."""

    target_name: str
    line: int
    column: int

    def execute(self, context: ExecutionContext) -> int | None:
        return context.resolve_label(self.target_name)


@dataclass(frozen=True)
class IfGoto(Instruction):
    """Salto condicional: si la expresión es verdadera, salta a la etiqueta."""

    condition: Expression
    target_name: str
    line: int
    column: int

    def execute(self, context: ExecutionContext) -> int | None:
        if _truthy(self.condition.evaluate(context)):
            return context.resolve_label(self.target_name)
        return None
