"""Tests unitarios del parser de expresiones."""

from __future__ import annotations

from collections.abc import Callable

import pytest

from iotl.core.ast.base import Expression
from iotl.core.errors import ParseError


def shape(expr: Expression) -> str:
    """Representación canónica del AST (ignora posiciones)."""
    from iotl.core.ast import (
        Constant,
        FunctionCall,
        Negate,
        Not,
        Number,
        Perception,
        Text,
        Variable,
    )
    from iotl.core.ast.operators import BinaryExpression

    if isinstance(expr, Number):
        return f"Num({expr.value})"
    if isinstance(expr, Text):
        return f"Text({expr.value!r})"
    if isinstance(expr, Constant):
        return f"Const({expr.name})"
    if isinstance(expr, Perception):
        return f"Perc({expr.name})"
    if isinstance(expr, Variable):
        return f"Var({expr.name})"
    if isinstance(expr, FunctionCall):
        args = ", ".join(shape(a) for a in expr.args)
        return f"Call({expr.name}, [{args}])"
    if isinstance(expr, Negate):
        return f"Neg({shape(expr.operand)})"
    if isinstance(expr, Not):
        return f"Not({shape(expr.operand)})"
    assert isinstance(expr, BinaryExpression)
    op = type(expr).__name__
    return f"{op}({shape(expr.left)}, {shape(expr.right)})"


class TestLiterals:
    def test_number(self, parse_expr: Callable[[str], Expression]) -> None:
        assert shape(parse_expr("42")) == "Num(42)"

    def test_text(self, parse_expr: Callable[[str], Expression]) -> None:
        assert shape(parse_expr('"hello"')) == "Text('hello')"

    def test_negative_number_folds(self, parse_expr: Callable[[str], Expression]) -> None:
        assert shape(parse_expr("-7")) == "Num(-7)"


class TestPrecedence:
    def test_mul_before_add(self, parse_expr: Callable[[str], Expression]) -> None:
        assert shape(parse_expr("3 * 5 + 2")) == "Add(Mul(Num(3), Num(5)), Num(2))"

    def test_add_after_mul(self, parse_expr: Callable[[str], Expression]) -> None:
        assert shape(parse_expr("2 + 3 * 5")) == "Add(Num(2), Mul(Num(3), Num(5)))"

    def test_parens_override(self, parse_expr: Callable[[str], Expression]) -> None:
        assert shape(parse_expr("(1 + 2) * 3")) == "Mul(Add(Num(1), Num(2)), Num(3))"

    def test_comparison_below_arith(self, parse_expr: Callable[[str], Expression]) -> None:
        assert shape(parse_expr("1 + 2 < 5")) == "Less(Add(Num(1), Num(2)), Num(5))"

    def test_and_below_comparison(self, parse_expr: Callable[[str], Expression]) -> None:
        result = shape(parse_expr("foo < 1 and bar > 2"))
        assert result == "And(Less(Var(foo), Num(1)), Greater(Var(bar), Num(2)))"

    def test_or_below_and(self, parse_expr: Callable[[str], Expression]) -> None:
        result = shape(parse_expr("foo and bar or baz"))
        assert result == "Or(And(Var(foo), Var(bar)), Var(baz))"


class TestAssociativity:
    def test_sub_left_assoc(self, parse_expr: Callable[[str], Expression]) -> None:
        assert shape(parse_expr("10 - 4 - 2")) == "Sub(Sub(Num(10), Num(4)), Num(2))"

    def test_div_left_assoc(self, parse_expr: Callable[[str], Expression]) -> None:
        assert shape(parse_expr("12 / 4 / 2")) == "Div(Div(Num(12), Num(4)), Num(2))"

    def test_add_left_assoc(self, parse_expr: Callable[[str], Expression]) -> None:
        assert shape(parse_expr("1 + 2 + 3")) == "Add(Add(Num(1), Num(2)), Num(3))"

    def test_and_left_assoc(self, parse_expr: Callable[[str], Expression]) -> None:
        assert shape(parse_expr("foo and bar and baz")) == (
            "And(And(Var(foo), Var(bar)), Var(baz))"
        )


class TestUnary:
    def test_negate_variable(self, parse_expr: Callable[[str], Expression]) -> None:
        assert shape(parse_expr("-foo")) == "Neg(Var(foo))"

    def test_not(self, parse_expr: Callable[[str], Expression]) -> None:
        assert shape(parse_expr("not foo")) == "Not(Var(foo))"

    def test_double_not(self, parse_expr: Callable[[str], Expression]) -> None:
        assert shape(parse_expr("not not foo")) == "Not(Not(Var(foo)))"

    def test_negate_binds_tighter_than_mul(self, parse_expr: Callable[[str], Expression]) -> None:
        assert shape(parse_expr("-foo * bar")) == "Mul(Neg(Var(foo)), Var(bar))"

    def test_not_binds_tighter_than_comparison(
        self, parse_expr: Callable[[str], Expression]
    ) -> None:
        assert shape(parse_expr("not foo < bar")) == "Less(Not(Var(foo)), Var(bar))"


class TestNames:
    def test_constant(self, parse_expr: Callable[[str], Expression]) -> None:
        assert shape(parse_expr("NONE")) == "Const(NONE)"
        assert shape(parse_expr("GROUND")) == "Const(GROUND)"

    def test_perception(self, parse_expr: Callable[[str], Expression]) -> None:
        assert shape(parse_expr("health")) == "Perc(health)"
        assert shape(parse_expr("enemy_dist")) == "Perc(enemy_dist)"

    def test_variable(self, parse_expr: Callable[[str], Expression]) -> None:
        assert shape(parse_expr("my_var")) == "Var(my_var)"

    def test_x_is_perception_not_variable(self, parse_expr: Callable[[str], Expression]) -> None:
        """x es percepción (posición en el mapa), no variable."""
        assert shape(parse_expr("x")) == "Perc(x)"
        assert shape(parse_expr("y")) == "Perc(y)"


class TestFunctionCalls:
    def test_see(self, parse_expr: Callable[[str], Expression]) -> None:
        assert shape(parse_expr("see(foo, bar)")) == "Call(see, [Var(foo), Var(bar)])"

    def test_name_function(self, parse_expr: Callable[[str], Expression]) -> None:
        assert shape(parse_expr("name(1, 2)")) == "Call(name, [Num(1), Num(2)])"

    def test_nested(self, parse_expr: Callable[[str], Expression]) -> None:
        assert shape(parse_expr("see(foo + 1, bar)")) == (
            "Call(see, [Add(Var(foo), Num(1)), Var(bar)])"
        )

    def test_unknown_function_raises(self, parse_expr: Callable[[str], Expression]) -> None:
        with pytest.raises(ParseError, match="desconocida"):
            parse_expr("unknown_fn(1)")

    def test_wrong_arity_raises(self, parse_expr: Callable[[str], Expression]) -> None:
        with pytest.raises(ParseError, match="espera 2"):
            parse_expr("see(foo)")


class TestErrors:
    def test_empty_raises(self, parse_expr: Callable[[str], Expression]) -> None:
        with pytest.raises(ParseError):
            parse_expr("")

    def test_unclosed_paren_raises(self, parse_expr: Callable[[str], Expression]) -> None:
        with pytest.raises(ParseError):
            parse_expr("(1 + 2")

    def test_trailing_token_raises(self, parse_expr: Callable[[str], Expression]) -> None:
        with pytest.raises(ParseError, match="Token inesperado"):
            parse_expr("1 2")


class TestErrorPaths:
    def test_negate_at_eof_raises(self, parse_expr: Callable[[str], Expression]) -> None:
        with pytest.raises(ParseError):
            parse_expr("-")

    def test_not_at_eof_raises(self, parse_expr: Callable[[str], Expression]) -> None:
        with pytest.raises(ParseError):
            parse_expr("not")
