"""Tests del ParserCursor."""

from __future__ import annotations

import pytest

from iotl.core.errors import ParseError
from iotl.core.lexer import Lexer
from iotl.core.parser.cursor import ParserCursor
from iotl.core.tokens import TokenType


def cursor(source: str) -> ParserCursor:
    return ParserCursor(Lexer(source).tokenize())


class TestNavigation:
    def test_current_returns_first(self) -> None:
        c = cursor("42 43")
        assert c.current().value == 42

    def test_advance_moves_forward(self) -> None:
        c = cursor("42 43")
        assert c.advance().value == 42
        assert c.current().value == 43

    def test_advance_at_eof_stays(self) -> None:
        c = cursor("")
        assert c.current().type == TokenType.EOF
        c.advance()
        assert c.current().type == TokenType.EOF

    def test_peek_looks_ahead(self) -> None:
        c = cursor("42 43 44")
        assert c.peek().value == 43
        assert c.peek(2).value == 44

    def test_peek_past_end_returns_eof(self) -> None:
        c = cursor("42")
        assert c.peek(100).type == TokenType.EOF


class TestExpect:
    def test_expect_ok(self) -> None:
        c = cursor("42")
        token = c.expect(TokenType.NUMBER)
        assert token.value == 42

    def test_expect_fails(self) -> None:
        c = cursor("42")
        with pytest.raises(ParseError, match="Se esperaba"):
            c.expect(TokenType.TEXT)

    def test_expect_reports_position(self) -> None:
        c = cursor("42")
        with pytest.raises(ParseError) as exc:
            c.expect(TokenType.TEXT)
        assert exc.value.line == 1
        assert exc.value.column == 1


class TestMatch:
    def test_match_ok(self) -> None:
        c = cursor("42 43")
        token = c.match(TokenType.NUMBER)
        assert token is not None
        assert token.value == 42
        assert c.current().value == 43

    def test_match_fails(self) -> None:
        c = cursor("42")
        token = c.match(TokenType.TEXT)
        assert token is None
        assert c.current().value == 42
