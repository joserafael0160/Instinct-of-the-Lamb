"""Property-based tests del AST con Hypothesis."""

from __future__ import annotations

from hypothesis import given, settings
from hypothesis import strategies as st

from iotl.core.ast import (
    Add,
    And,
    Div,
    Equal,
    Greater,
    Less,
    Mod,
    Mul,
    Negate,
    Not,
    Or,
    Sub,
    Text,
)
from iotl.core.ast.literals import Number
from tests.core.ast.conftest import FakeContext


def num(v: int) -> Number:
    return Number(value=v, line=1, column=1)


def txt(v: str) -> Text:
    return Text(value=v, line=1, column=1)


@given(st.integers())
def test_negate_double_is_identity(n: int) -> None:
    ctx = FakeContext()
    inner = Negate(operand=num(n), line=1, column=1)
    outer = Negate(operand=inner, line=1, column=1)
    assert outer.evaluate(ctx) == n


@given(st.integers(), st.integers())
def test_add_commutative(a: int, b: int) -> None:
    ctx = FakeContext()
    left = Add(left=num(a), right=num(b), line=1, column=1).evaluate(ctx)
    right = Add(left=num(b), right=num(a), line=1, column=1).evaluate(ctx)
    assert left == right


@given(st.integers(), st.integers())
def test_sub_definition(a: int, b: int) -> None:
    ctx = FakeContext()
    assert Sub(left=num(a), right=num(b), line=1, column=1).evaluate(ctx) == a - b


@given(st.integers(), st.integers())
def test_mul_definition(a: int, b: int) -> None:
    ctx = FakeContext()
    assert Mul(left=num(a), right=num(b), line=1, column=1).evaluate(ctx) == a * b


@given(st.integers(), st.integers(min_value=1, max_value=100))
@settings(max_examples=200)
def test_div_mod(a: int, b: int) -> None:
    ctx = FakeContext()
    d = Div(left=num(a), right=num(b), line=1, column=1).evaluate(ctx)
    m = Mod(left=num(a), right=num(b), line=1, column=1).evaluate(ctx)
    assert d * b + m == a


@given(st.integers())
def test_not_is_boolean(n: int) -> None:
    ctx = FakeContext()
    result = Not(operand=num(n), line=1, column=1).evaluate(ctx)
    assert result in (0, 1)
    assert result == (0 if n != 0 else 1)


@given(st.integers(), st.integers())
def test_less_matches_python(a: int, b: int) -> None:
    ctx = FakeContext()
    result = Less(left=num(a), right=num(b), line=1, column=1).evaluate(ctx)
    assert result == (1 if a < b else 0)


@given(st.integers(), st.integers())
def test_greater_duality(a: int, b: int) -> None:
    ctx = FakeContext()
    lt = Less(left=num(a), right=num(b), line=1, column=1).evaluate(ctx)
    gt = Greater(left=num(b), right=num(a), line=1, column=1).evaluate(ctx)
    assert lt == gt


@given(st.integers(), st.integers())
def test_equal_reflexive(a: int, b: int) -> None:
    ctx = FakeContext()
    result = Equal(left=num(a), right=num(b), line=1, column=1).evaluate(ctx)
    assert result == (1 if a == b else 0)


@given(st.integers(), st.integers())
def test_and_or_de_morgan(a: int, b: int) -> None:
    ctx = FakeContext()
    lhs = Not(
        operand=And(left=num(a), right=num(b), line=1, column=1),
        line=1,
        column=1,
    ).evaluate(ctx)
    rhs = Or(
        left=Not(operand=num(a), line=1, column=1),
        right=Not(operand=num(b), line=1, column=1),
        line=1,
        column=1,
    ).evaluate(ctx)
    assert lhs == rhs


@given(st.text())
def test_text_identity(s: str) -> None:
    ctx = FakeContext()
    assert txt(s).evaluate(ctx) == s
