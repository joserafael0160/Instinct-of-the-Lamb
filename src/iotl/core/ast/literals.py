"""Expresiones literales: Number y Text."""

from __future__ import annotations

from dataclasses import dataclass

from iotl.core.ast.base import EvaluationContext, Expression


@dataclass(frozen=True)
class Number(Expression):
    """Literal entero, e.g. 42."""

    value: int
    line: int
    column: int

    def evaluate(self, context: EvaluationContext) -> int:
        return self.value


@dataclass(frozen=True)
class Text(Expression):
    """Literal de texto, e.g. "hello"."""

    value: str
    line: int
    column: int

    def evaluate(self, context: EvaluationContext) -> str:
        return self.value
