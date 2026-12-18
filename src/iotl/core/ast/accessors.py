"""Accesores: Variable, Perception, Constant, FunctionCall."""

from __future__ import annotations

from dataclasses import dataclass

from iotl.core.ast.base import EvaluationContext, Expression
from iotl.core.errors import InstinctRuntimeError


@dataclass(frozen=True)
class Variable(Expression):
    """Lectura de una variable propia. Error en runtime si no está asignada."""

    name: str
    line: int
    column: int

    def evaluate(self, context: EvaluationContext) -> int | str:
        try:
            return context.get_variable(self.name)
        except KeyError as e:
            raise InstinctRuntimeError(
                f"Variable '{self.name}' no asignada",
                self.line,
                self.column,
            ) from e


@dataclass(frozen=True)
class Perception(Expression):
    """Lectura de una percepción (el simulador la rellena al inicio del turno)."""

    name: str
    line: int
    column: int

    def evaluate(self, context: EvaluationContext) -> int | str:
        try:
            return context.get_perception(self.name)
        except KeyError as e:
            raise InstinctRuntimeError(
                f"Percepción '{self.name}' no disponible",
                self.line,
                self.column,
            ) from e
        except InstinctRuntimeError as e:
            if e.line == 0:
                raise InstinctRuntimeError(e.message, self.line, self.column) from e
            raise


@dataclass(frozen=True)
class Constant(Expression):
    """Lectura de una constante del lenguaje (NONE, GROUND, OBJECT, ALLY, ENEMY)."""

    name: str
    line: int
    column: int

    def evaluate(self, context: EvaluationContext) -> int:
        try:
            return context.get_constant(self.name)
        except KeyError as e:
            raise InstinctRuntimeError(
                f"Constante '{self.name}' no existe",
                self.line,
                self.column,
            ) from e


@dataclass(frozen=True)
class FunctionCall(Expression):
    """Llamada a función reservada: see(x, y), name(x, y)."""

    name: str
    args: tuple[Expression, ...]
    line: int
    column: int

    def evaluate(self, context: EvaluationContext) -> int | str:
        evaluated_args: list[int | str] = [arg.evaluate(context) for arg in self.args]
        try:
            return context.call_function(self.name, evaluated_args)
        except KeyError as e:
            raise InstinctRuntimeError(
                f"Función '{self.name}' no existe",
                self.line,
                self.column,
            ) from e
        except InstinctRuntimeError as e:
            if e.line == 0:
                raise InstinctRuntimeError(e.message, self.line, self.column) from e
            raise
