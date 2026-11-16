"""Property-based tests del lexer con Hypothesis.

Estos tests generan cientos de entradas aleatorias y verifican que el lexer
se comporta correctamente en todos los casos. Es la red de seguridad más
fuerte: si el lexer tiene un bug en un caso borde, Hypothesis lo encontrará.
"""

from __future__ import annotations

import contextlib

from hypothesis import given, settings
from hypothesis import strategies as st

from iotl.core.errors import LexError
from iotl.core.lexer import Lexer
from iotl.core.tokens import Token, TokenType


def lexer_like(source: str) -> list[Token]:
    """Helper para usar el lexer sin fixture (Hypothesis no usa fixtures)."""
    return Lexer(source).tokenize()


@given(st.integers(min_value=0, max_value=2**31 - 1))
def test_integer_roundtrip(n: int) -> None:
    tokens = lexer_like(str(n))
    assert tokens[0].type == TokenType.NUMBER
    assert tokens[0].value == n


@given(
    st.text(
        alphabet=st.characters(
            blacklist_categories=("Cc", "Cs"),
            blacklist_characters='"\n',
        ),
    )
)
def test_text_roundtrip(s: str) -> None:
    tokens = lexer_like(f'"{s}"')
    assert tokens[0].type == TokenType.TEXT
    assert tokens[0].value == s


@given(st.text())
@settings(max_examples=500)
def test_lexer_only_raises_lex_error(source: str) -> None:
    """El lexer nunca debe lanzar una excepción que no sea LexError."""
    with contextlib.suppress(LexError):
        lexer_like(source)


@given(st.text())
@settings(max_examples=200)
def test_lexer_ends_with_eof_when_succeeds(source: str) -> None:
    """Si el lexer no lanza error, el último token debe ser EOF."""
    try:
        tokens = lexer_like(source)
    except LexError:
        return
    assert tokens[-1].type == TokenType.EOF


@given(st.lists(st.integers(min_value=0, max_value=999), min_size=1, max_size=20))
def test_many_numbers_roundtrip(numbers: list[int]) -> None:
    source = "\n".join(str(n) for n in numbers)
    tokens = lexer_like(source)
    parsed = [t.value for t in tokens if t.type == TokenType.NUMBER]
    assert parsed == numbers
