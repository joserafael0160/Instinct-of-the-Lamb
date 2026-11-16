"""Tests de la definición de tokens."""

from __future__ import annotations

import pytest

from iotl.core.tokens import KEYWORDS, Token, TokenType


class TestKeywords:
    def test_contains_all_reserved_words(self) -> None:
        assert set(KEYWORDS) == {"if", "goto", "and", "or", "not"}

    def test_is_frozen(self) -> None:
        with pytest.raises(AttributeError):
            KEYWORDS.add("while")  # type: ignore[attr-defined]


class TestToken:
    def test_equality_by_value(self) -> None:
        t1 = Token(TokenType.NUMBER, 42, 1, 1)
        t2 = Token(TokenType.NUMBER, 42, 1, 1)
        assert t1 == t2

    def test_different_position_not_equal(self) -> None:
        t1 = Token(TokenType.NUMBER, 42, 1, 1)
        t2 = Token(TokenType.NUMBER, 42, 2, 1)
        assert t1 != t2

    def test_is_hashable(self) -> None:
        t = Token(TokenType.NUMBER, 42, 1, 1)
        assert {t: "value"}[t] == "value"

    def test_is_immutable(self) -> None:
        t = Token(TokenType.NUMBER, 42, 1, 1)
        with pytest.raises(AttributeError):
            t.value = 43  # type: ignore[misc]

    def test_repr(self) -> None:
        t = Token(TokenType.NUMBER, 42, 1, 1)
        assert "Token(NUMBER, 42, 1:1)" in repr(t)


class TestTokenType:
    def test_all_expected_types_exist(self) -> None:
        expected = {
            "NUMBER",
            "TEXT",
            "IDENTIFIER",
            "KEYWORD",
            "PLUS",
            "MINUS",
            "STAR",
            "SLASH",
            "PERCENT",
            "LESS",
            "LESS_EQUAL",
            "GREATER",
            "GREATER_EQUAL",
            "EQUAL",
            "NOT_EQUAL",
            "ASSIGN",
            "LPAREN",
            "RPAREN",
            "COMMA",
            "COLON",
            "NEWLINE",
            "EOF",
        }
        assert {t.name for t in TokenType} == expected
