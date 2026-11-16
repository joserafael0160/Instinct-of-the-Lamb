"""Fixtures para tests del parser."""

from __future__ import annotations

from collections.abc import Callable

import pytest

from iotl.core.ast.base import Expression
from iotl.core.catalogs import Catalogs, build_base_catalogs
from iotl.core.lexer import Lexer
from iotl.core.parser.cursor import ParserCursor
from iotl.core.parser.expressions import ExpressionParser


@pytest.fixture
def catalogs() -> Catalogs:
    return build_base_catalogs()


@pytest.fixture
def parse_expr(catalogs: Catalogs) -> Callable[[str], Expression]:
    """Parsea un string como expresión completa (exige EOF)."""

    def _parse(source: str) -> Expression:
        tokens = Lexer(source).tokenize()
        cursor = ParserCursor(tokens)
        parser = ExpressionParser(cursor, catalogs)
        return parser.parse_full()

    return _parse
