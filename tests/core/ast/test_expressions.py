"""Tests unitarios del AST de expresiones."""

from __future__ import annotations

import pytest

from iotl.core.ast import (
    Add,
    And,
    BinaryExpression,
    Comparison,
    Constant,
    Div,
    Equal,
    FunctionCall,
    Greater,
    GreaterEqual,
    Less,
    LessEqual,
    Mod,
    Mul,
    Negate,
    Not,
    NotEqual,
    Number,
    Or,
    Perception,
    Sub,
    Text,
    Variable,
)
from iotl.core.errors import InstinctRuntimeError
from tests.core.ast.conftest import FakeContext


def num(v: int) -> Number:
    return Number(value=v, line=1, column=1)


def txt(v: str) -> Text:
    return Text(value=v, line=1, column=1)


# --- Literales ---


class TestLiterals:
    def test_number(self, ctx: FakeContext) -> None:
        assert num(42).evaluate(ctx) == 42

    def test_negative_number(self, ctx: FakeContext) -> None:
        assert num(-7).evaluate(ctx) == -7

    def test_text(self, ctx: FakeContext) -> None:
        assert txt("hello").evaluate(ctx) == "hello"

    def test_empty_text(self, ctx: FakeContext) -> None:
        assert txt("").evaluate(ctx) == ""


# --- Accesores ---


class TestVariable:
    def test_reads_value(self, ctx: FakeContext) -> None:
        ctx.variables["x"] = 10
        assert Variable(name="x", line=1, column=1).evaluate(ctx) == 10

    def test_undefined_raises(self, ctx: FakeContext) -> None:
        with pytest.raises(InstinctRuntimeError, match="no asignada"):
            Variable(name="y", line=1, column=1).evaluate(ctx)


class TestPerception:
    def test_reads_value(self, ctx: FakeContext) -> None:
        ctx.perceptions["health"] = 80
        assert Perception(name="health", line=1, column=1).evaluate(ctx) == 80

    def test_missing_raises(self, ctx: FakeContext) -> None:
        with pytest.raises(InstinctRuntimeError, match="no disponible"):
            Perception(name="unknown", line=1, column=1).evaluate(ctx)


class TestConstant:
    def test_none(self, ctx: FakeContext) -> None:
        assert Constant(name="NONE", line=1, column=1).evaluate(ctx) == -1

    def test_all_constants(self, ctx: FakeContext) -> None:
        for name, expected in [
            ("GROUND", 0),
            ("OBJECT", 1),
            ("ALLY", 2),
            ("ENEMY", 3),
        ]:
            assert Constant(name=name, line=1, column=1).evaluate(ctx) == expected

    def test_unknown_raises(self, ctx: FakeContext) -> None:
        with pytest.raises(InstinctRuntimeError, match="no existe"):
            Constant(name="FOO", line=1, column=1).evaluate(ctx)


class TestFunctionCall:
    def test_evaluates_args_then_calls(self, ctx: FakeContext) -> None:
        ctx.functions["double"] = lambda x: x * 2
        call = FunctionCall(
            name="double",
            args=(num(21),),
            line=1,
            column=1,
        )
        assert call.evaluate(ctx) == 42

    def test_unknown_function_raises(self, ctx: FakeContext) -> None:
        call = FunctionCall(name="missing", args=(), line=1, column=1)
        with pytest.raises(InstinctRuntimeError, match="no existe"):
            call.evaluate(ctx)


# --- Unarios ---


class TestNegate:
    def test_positive(self, ctx: FakeContext) -> None:
        assert Negate(operand=num(5), line=1, column=1).evaluate(ctx) == -5

    def test_negative(self, ctx: FakeContext) -> None:
        assert Negate(operand=num(-3), line=1, column=1).evaluate(ctx) == 3

    def test_text_raises(self, ctx: FakeContext) -> None:
        with pytest.raises(InstinctRuntimeError, match="requiere enteros"):
            Negate(operand=txt("x"), line=1, column=1).evaluate(ctx)


class TestNot:
    @pytest.mark.parametrize(
        "value,expected",
        [(0, 1), (1, 0), (-1, 0), (100, 0)],
    )
    def test_int(self, ctx: FakeContext, value: int, expected: int) -> None:
        assert Not(operand=num(value), line=1, column=1).evaluate(ctx) == expected

    @pytest.mark.parametrize("value,expected", [("", 1), ("x", 0), ("0", 0)])
    def test_text(self, ctx: FakeContext, value: str, expected: int) -> None:
        assert Not(operand=txt(value), line=1, column=1).evaluate(ctx) == expected


# --- Aritméticos ---


class TestArithmetic:
    @pytest.mark.parametrize(
        "op,expected",
        [
            (Add, 5),  # 3 + 2
            (Sub, 1),  # 3 - 2
            (Mul, 6),  # 3 * 2
            (Div, 1),  # 3 // 2
            (Mod, 1),  # 3 % 2
        ],
    )
    def test_int_ok(
        self,
        ctx: FakeContext,
        op: type[BinaryExpression],
        expected: int,
    ) -> None:
        assert op(left=num(3), right=num(2), line=1, column=1).evaluate(ctx) == expected

    def test_div_by_zero(self, ctx: FakeContext) -> None:
        with pytest.raises(InstinctRuntimeError, match="División por cero"):
            Div(left=num(1), right=num(0), line=1, column=1).evaluate(ctx)

    def test_mod_by_zero(self, ctx: FakeContext) -> None:
        with pytest.raises(InstinctRuntimeError, match="Módulo por cero"):
            Mod(left=num(1), right=num(0), line=1, column=1).evaluate(ctx)

    def test_text_raises(self, ctx: FakeContext) -> None:
        with pytest.raises(InstinctRuntimeError, match="requiere enteros"):
            Add(left=txt("a"), right=num(1), line=1, column=1).evaluate(ctx)


# --- Comparaciones ---


class TestOrderComparison:
    @pytest.mark.parametrize(
        "op,a,b,expected",
        [
            (Less, 1, 2, 1),
            (Less, 2, 1, 0),
            (Less, 1, 1, 0),
            (LessEqual, 1, 1, 1),
            (LessEqual, 2, 1, 0),
            (Greater, 2, 1, 1),
            (Greater, 1, 1, 0),
            (GreaterEqual, 1, 1, 1),
            (GreaterEqual, 1, 2, 0),
        ],
    )
    def test_int(
        self,
        ctx: FakeContext,
        op: type[Comparison],
        a: int,
        b: int,
        expected: int,
    ) -> None:
        assert op(left=num(a), right=num(b), line=1, column=1).evaluate(ctx) == expected

    def test_text_raises(self, ctx: FakeContext) -> None:
        with pytest.raises(InstinctRuntimeError, match="solo admite enteros"):
            Less(left=txt("a"), right=txt("b"), line=1, column=1).evaluate(ctx)


class TestEqualityComparison:
    @pytest.mark.parametrize(
        "op,a,b,expected",
        [
            (Equal, 1, 1, 1),
            (Equal, 1, 2, 0),
            (NotEqual, 1, 2, 1),
            (NotEqual, 1, 1, 0),
        ],
    )
    def test_int(
        self,
        ctx: FakeContext,
        op: type[Comparison],
        a: int,
        b: int,
        expected: int,
    ) -> None:
        assert op(left=num(a), right=num(b), line=1, column=1).evaluate(ctx) == expected

    @pytest.mark.parametrize(
        "op,a,b,expected",
        [
            (Equal, "x", "x", 1),
            (Equal, "x", "y", 0),
            (NotEqual, "x", "y", 1),
            (NotEqual, "x", "x", 0),
        ],
    )
    def test_text(
        self,
        ctx: FakeContext,
        op: type[Comparison],
        a: str,
        b: str,
        expected: int,
    ) -> None:
        assert op(left=txt(a), right=txt(b), line=1, column=1).evaluate(ctx) == expected

    def test_mixed_types_raise(self, ctx: FakeContext) -> None:
        with pytest.raises(InstinctRuntimeError, match="mismo tipo"):
            Equal(left=num(1), right=txt("1"), line=1, column=1).evaluate(ctx)


# --- Lógicos ---


class TestLogical:
    @pytest.mark.parametrize(
        "op,a,b,expected",
        [
            (And, 1, 1, 1),
            (And, 1, 0, 0),
            (And, 0, 1, 0),
            (And, 0, 0, 0),
            (Or, 1, 1, 1),
            (Or, 1, 0, 1),
            (Or, 0, 1, 1),
            (Or, 0, 0, 0),
        ],
    )
    def test_int(
        self,
        ctx: FakeContext,
        op: type[BinaryExpression],
        a: int,
        b: int,
        expected: int,
    ) -> None:
        assert op(left=num(a), right=num(b), line=1, column=1).evaluate(ctx) == expected

    @pytest.mark.parametrize(
        "op,a,b,expected",
        [
            (And, "x", "y", 1),
            (And, "", "y", 0),
            (And, "x", "", 0),
            (Or, "x", "", 1),
            (Or, "", "", 0),
        ],
    )
    def test_text(
        self,
        ctx: FakeContext,
        op: type[BinaryExpression],
        a: str,
        b: str,
        expected: int,
    ) -> None:
        assert op(left=txt(a), right=txt(b), line=1, column=1).evaluate(ctx) == expected

    def test_and_short_circuits(self, ctx: FakeContext) -> None:
        """El lado derecho no debe evaluarse si el izquierdo es falso."""
        rhs = Variable(name="undefined", line=1, column=1)
        expr = And(left=num(0), right=rhs, line=1, column=1)
        assert expr.evaluate(ctx) == 0

    def test_or_short_circuits(self, ctx: FakeContext) -> None:
        rhs = Variable(name="undefined", line=1, column=1)
        expr = Or(left=num(1), right=rhs, line=1, column=1)
        assert expr.evaluate(ctx) == 1
