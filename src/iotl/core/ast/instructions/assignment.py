"""Instrucción de asignación: name = expr."""

from __future__ import annotations

from dataclasses import dataclass

from iotl.core.ast.base import Expression
from iotl.core.ast.instructions.base import ExecutionContext, Instruction


@dataclass(frozen=True)
class Assign(Instruction):
    """Asigna el valor de una expresión a una variable propia."""

    name: str
    expression: Expression
    line: int
    column: int

    def execute(self, context: ExecutionContext) -> int | None:
        value = self.expression.evaluate(context)
        context.set_variable(self.name, value)
        return None
