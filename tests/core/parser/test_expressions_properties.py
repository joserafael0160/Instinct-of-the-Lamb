"""Property-based tests del parser de expresiones."""

from __future__ import annotations

from hypothesis import given, settings
from hypothesis import strategies as st

from iotl.core.ast import Add, Div, Mod, Mul, Sub
from iotl.core.ast.base import Expression
from iotl.core.catalogs import build_base_catalogs
from iotl.core.lexer import Lexer
from iotl.core.parser.cursor import ParserCursor
from iotl.core.parser.expressions import ExpressionParser


def parse(source: str) -> Expression:
    """Parsea una expresión completa (exige EOF)."""
    catalogs = build_base_catalogs()
    tokens = Lexer(source).tokenize()
    return ExpressionParser(ParserCursor(tokens), catalogs).parse_full()


class _Ctx:
    """Contexto mínimo para evaluar expresiones numéricas."""

    def get_variable(self, name: str) -> int | str:
        raise KeyError(name)

    def get_perception(self, name: str) -> int | str:
        raise KeyError(name)

    def get_constant(self, name: str) -> int:
        return {"NONE": -1, "GROUND": 0, "OBJECT": 1, "ALLY": 2, "ENEMY": 3}[name]

    def call_function(self, name: str, args: list[int | str]) -> int | str:
        raise KeyError(name)


@given(
    st.integers(min_value=-100, max_value=100),
    st.integers(min_value=-100, max_value=100),
)
def test_add_matches_python(a: int, b: int) -> None:
    expr = parse(f"({a}) + ({b})")
    assert isinstance(expr, Add)
    assert expr.evaluate(_Ctx()) == a + b


@given(
    st.integers(min_value=-100, max_value=100),
    st.integers(min_value=-100, max_value=100),
)
def test_sub_matches_python(a: int, b: int) -> None:
    expr = parse(f"({a}) - ({b})")
    assert isinstance(expr, Sub)
    assert expr.evaluate(_Ctx()) == a - b


@given(
    st.integers(min_value=-50, max_value=50),
    st.integers(min_value=-50, max_value=50),
)
def test_mul_matches_python(a: int, b: int) -> None:
    expr = parse(f"({a}) * ({b})")
    assert isinstance(expr, Mul)
    assert expr.evaluate(_Ctx()) == a * b


@given(
    st.integers(min_value=-1000, max_value=1000),
    st.integers(min_value=1, max_value=100),
)
def test_div_matches_python_floor(a: int, b: int) -> None:
    expr = parse(f"({a}) / ({b})")
    assert isinstance(expr, Div)
    assert expr.evaluate(_Ctx()) == a // b


@given(
    st.integers(min_value=-1000, max_value=1000),
    st.integers(min_value=1, max_value=100),
)
def test_mod_matches_python(a: int, b: int) -> None:
    expr = parse(f"({a}) % ({b})")
    assert isinstance(expr, Mod)
    assert expr.evaluate(_Ctx()) == a % b


@given(
    st.integers(min_value=-20, max_value=20),
    st.integers(min_value=-20, max_value=20),
    st.integers(min_value=-20, max_value=20),
)
def test_mul_precedence_matches_python(a: int, b: int, c: int) -> None:
    source = f"({a}) * ({b}) + ({c})"
    expr = parse(source)
    expected = a * b + c
    assert expr.evaluate(_Ctx()) == expected


@given(
    st.integers(min_value=-20, max_value=20),
    st.integers(min_value=-20, max_value=20),
    st.integers(min_value=-20, max_value=20),
)
def test_parens_precedence_matches_python(a: int, b: int, c: int) -> None:
    source = f"(({a}) + ({b})) * ({c})"
    expr = parse(source)
    expected = (a + b) * c
    assert expr.evaluate(_Ctx()) == expected


@given(
    st.integers(min_value=-100, max_value=100),
    st.integers(min_value=-100, max_value=100),
    st.integers(min_value=-100, max_value=100),
)
def test_sub_is_left_associative(a: int, b: int, c: int) -> None:
    source = f"({a}) - ({b}) - ({c})"
    expr = parse(source)
    expected = (a - b) - c
    assert expr.evaluate(_Ctx()) == expected


@given(
    st.integers(min_value=-100, max_value=100),
    st.integers(min_value=1, max_value=20),
    st.integers(min_value=1, max_value=20),
)
def test_div_is_left_associative(a: int, b: int, c: int) -> None:
    source = f"({a}) / ({b}) / ({c})"
    expr = parse(source)
    expected = (a // b) // c
    assert expr.evaluate(_Ctx()) == expected


@given(st.integers(), st.integers())
@settings(max_examples=200)
def test_parse_is_deterministic(a: int, b: int) -> None:
    source = f"({a}) + ({b}) * 2"
    expr1 = parse(source)
    expr2 = parse(source)
    assert expr1.evaluate(_Ctx()) == expr2.evaluate(_Ctx())
