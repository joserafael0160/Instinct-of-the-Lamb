"""Fixtures compartidas por toda la suite de tests."""

from __future__ import annotations

from collections.abc import Callable

import pytest

from iotl.core.lexer import Lexer
from iotl.core.tokens import Token


@pytest.fixture
def lex() -> Callable[[str], list[Token]]:
    """Devuelve una función que tokeniza un string."""

    def _lex(source: str) -> list[Token]:
        return Lexer(source).tokenize()

    return _lex
