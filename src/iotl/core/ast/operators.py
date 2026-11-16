"""Operadores unarios y binarios con verificación de tipos en runtime.

Reglas del enunciado (sección 2.5):
- Los operadores aritméticos requieren enteros en ambos lados.
- Las comparaciones requieren el mismo tipo en ambos lados.
  - Texto solo admite == y !=.
  - <, <=, >, >= solo aceptan números.
- Los lógicos usan truthiness: 0 y "" son falsos, todo lo demás es verdadero.
- División y módulo por cero: error de ejecución.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from iotl.core.ast.base import EvaluationContext, Expression
from iotl.core.errors import InstinctRuntimeError


def _type_name(value: int | str) -> str:
    return "entero" if isinstance(value, int) else "texto"


def _truthy(value: int | str) -> bool:
    """0 y "" son falsos; todo lo demás es verdadero."""
    if isinstance(value, int):
        return value != 0
    return value != ""


def _require_int(value: int | str, op: str, line: int, column: int) -> int:
    if not isinstance(value, int):
        raise InstinctRuntimeError(
            f"El operador '{op}' requiere enteros, recibió {_type_name(value)}",
            line,
            column,
        )
    return value


def _require_same_type(left: int | str, right: int | str, op: str, line: int, column: int) -> None:
    if type(left) is not type(right):
        raise InstinctRuntimeError(
            f"El operador '{op}' requiere operandos del mismo tipo, "
            f"recibió {_type_name(left)} y {_type_name(right)}",
            line,
            column,
        )


# --- Unarios ---


@dataclass(frozen=True)
class UnaryExpression(Expression):
    """Base de operadores unarios. Abstracta: subclases implementan evaluate."""

    operand: Expression
    line: int
    column: int


@dataclass(frozen=True)
class Negate(UnaryExpression):
    """Negación aritmética: -expr."""

    def evaluate(self, context: EvaluationContext) -> int:
        value = _require_int(self.operand.evaluate(context), "-", self.line, self.column)
        return -value


@dataclass(frozen=True)
class Not(UnaryExpression):
    """Negación lógica: not expr. Devuelve 0 o 1."""

    def evaluate(self, context: EvaluationContext) -> int:
        value = self.operand.evaluate(context)
        return 0 if _truthy(value) else 1


# --- Binarios ---


@dataclass(frozen=True)
class BinaryExpression(Expression):
    """Base de operadores binarios. Abstracta: subclases implementan evaluate."""

    left: Expression
    right: Expression
    line: int
    column: int


# Aritméticos


@dataclass(frozen=True)
class Arithmetic(BinaryExpression):
    """Base de +, -, *, /, %."""


@dataclass(frozen=True)
class Add(Arithmetic):
    def evaluate(self, context: EvaluationContext) -> int:
        left = _require_int(self.left.evaluate(context), "+", self.line, self.column)
        right = _require_int(self.right.evaluate(context), "+", self.line, self.column)
        return left + right


@dataclass(frozen=True)
class Sub(Arithmetic):
    def evaluate(self, context: EvaluationContext) -> int:
        left = _require_int(self.left.evaluate(context), "-", self.line, self.column)
        right = _require_int(self.right.evaluate(context), "-", self.line, self.column)
        return left - right


@dataclass(frozen=True)
class Mul(Arithmetic):
    def evaluate(self, context: EvaluationContext) -> int:
        left = _require_int(self.left.evaluate(context), "*", self.line, self.column)
        right = _require_int(self.right.evaluate(context), "*", self.line, self.column)
        return left * right


@dataclass(frozen=True)
class Div(Arithmetic):
    def evaluate(self, context: EvaluationContext) -> int:
        left = _require_int(self.left.evaluate(context), "/", self.line, self.column)
        right = _require_int(self.right.evaluate(context), "/", self.line, self.column)
        if right == 0:
            raise InstinctRuntimeError("División por cero", self.line, self.column)
        return left // right


@dataclass(frozen=True)
class Mod(Arithmetic):
    def evaluate(self, context: EvaluationContext) -> int:
        left = _require_int(self.left.evaluate(context), "%", self.line, self.column)
        right = _require_int(self.right.evaluate(context), "%", self.line, self.column)
        if right == 0:
            raise InstinctRuntimeError("Módulo por cero", self.line, self.column)
        return left % right


# Comparaciones


@dataclass(frozen=True)
class Comparison(BinaryExpression):
    """Base de <, <=, >, >=, ==, !=."""


def _eval_order(
    left: int | str,
    right: int | str,
    op: str,
    line: int,
    column: int,
    predicate: Callable[[int, int], bool],
) -> int:
    _require_same_type(left, right, op, line, column)
    if not isinstance(left, int) or not isinstance(right, int):
        raise InstinctRuntimeError(
            f"El operador '{op}' solo admite enteros", line, column
        )
    return 1 if predicate(left, right) else 0


@dataclass(frozen=True)
class Less(Comparison):
    def evaluate(self, context: EvaluationContext) -> int:
        return _eval_order(
            self.left.evaluate(context),
            self.right.evaluate(context),
            "<",
            self.line,
            self.column,
            lambda a, b: a < b,
        )


@dataclass(frozen=True)
class LessEqual(Comparison):
    def evaluate(self, context: EvaluationContext) -> int:
        return _eval_order(
            self.left.evaluate(context),
            self.right.evaluate(context),
            "<=",
            self.line,
            self.column,
            lambda a, b: a <= b,
        )


@dataclass(frozen=True)
class Greater(Comparison):
    def evaluate(self, context: EvaluationContext) -> int:
        return _eval_order(
            self.left.evaluate(context),
            self.right.evaluate(context),
            ">",
            self.line,
            self.column,
            lambda a, b: a > b,
        )


@dataclass(frozen=True)
class GreaterEqual(Comparison):
    def evaluate(self, context: EvaluationContext) -> int:
        return _eval_order(
            self.left.evaluate(context),
            self.right.evaluate(context),
            ">=",
            self.line,
            self.column,
            lambda a, b: a >= b,
        )


@dataclass(frozen=True)
class Equal(Comparison):
    def evaluate(self, context: EvaluationContext) -> int:
        left = self.left.evaluate(context)
        right = self.right.evaluate(context)
        _require_same_type(left, right, "==", self.line, self.column)
        return 1 if left == right else 0


@dataclass(frozen=True)
class NotEqual(Comparison):
    def evaluate(self, context: EvaluationContext) -> int:
        left = self.left.evaluate(context)
        right = self.right.evaluate(context)
        _require_same_type(left, right, "!=", self.line, self.column)
        return 1 if left != right else 0


# Lógicos


@dataclass(frozen=True)
class Logical(BinaryExpression):
    """Base de and, or. Cortocircuitan."""


@dataclass(frozen=True)
class And(Logical):
    def evaluate(self, context: EvaluationContext) -> int:
        left = self.left.evaluate(context)
        if not _truthy(left):
            return 0
        right = self.right.evaluate(context)
        return 1 if _truthy(right) else 0


@dataclass(frozen=True)
class Or(Logical):
    def evaluate(self, context: EvaluationContext) -> int:
        left = self.left.evaluate(context)
        if _truthy(left):
            return 1
        right = self.right.evaluate(context)
        return 1 if _truthy(right) else 0
