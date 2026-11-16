"""Tests unitarios y paramétricos del lexer."""

from __future__ import annotations

from collections.abc import Callable

import pytest

from iotl.core.errors import LexError
from iotl.core.tokens import Token, TokenType


class TestEmptyAndEOF:
    def test_empty_source_only_eof(self, lex: Callable[[str], list[Token]]) -> None:
        tokens = lex("")
        assert len(tokens) == 1
        assert tokens[0].type == TokenType.EOF

    def test_whitespace_only(self, lex: Callable[[str], list[Token]]) -> None:
        tokens = lex("   \t\r\n  ")
        assert all(t.type in (TokenType.NEWLINE, TokenType.EOF) for t in tokens)


class TestLiterals:
    def test_integer(self, lex: Callable[[str], list[Token]]) -> None:
        tokens = lex("42")
        assert tokens[0].type == TokenType.NUMBER
        assert tokens[0].value == 42
        assert (tokens[0].line, tokens[0].column) == (1, 1)

    def test_zero(self, lex: Callable[[str], list[Token]]) -> None:
        assert lex("0")[0].value == 0

    def test_large_integer(self, lex: Callable[[str], list[Token]]) -> None:
        assert lex("2147483647")[0].value == 2147483647

    @pytest.mark.parametrize(
        "text",
        ["hello", "", "with spaces", "with_underscores", "ñandú", "a-b"],
    )
    def test_text(self, lex: Callable[[str], list[Token]], text: str) -> None:
        tokens = lex(f'"{text}"')
        assert tokens[0].type == TokenType.TEXT
        assert tokens[0].value == text

    def test_unterminated_text_raises(self, lex: Callable[[str], list[Token]]) -> None:
        with pytest.raises(LexError, match="sin cerrar"):
            lex('"hello')

    def test_text_with_newline_raises(self, lex: Callable[[str], list[Token]]) -> None:
        with pytest.raises(LexError):
            lex('"hello\nworld"')


class TestIdentifiersAndKeywords:
    @pytest.mark.parametrize("kw", ["if", "goto", "and", "or", "not"])
    def test_keywords(self, lex: Callable[[str], list[Token]], kw: str) -> None:
        tokens = lex(kw)
        assert tokens[0].type == TokenType.KEYWORD
        assert tokens[0].value == kw

    @pytest.mark.parametrize("name", ["uruk", "flee", "_private", "x1", "Hobbit", "order_of_sun"])
    def test_identifiers(self, lex: Callable[[str], list[Token]], name: str) -> None:
        tokens = lex(name)
        assert tokens[0].type == TokenType.IDENTIFIER
        assert tokens[0].value == name

    def test_keyword_prefix_is_identifier(self, lex: Callable[[str], list[Token]]) -> None:
        assert lex("iffy")[0].type == TokenType.IDENTIFIER

    def test_case_sensitive(self, lex: Callable[[str], list[Token]]) -> None:
        assert lex("if")[0].type == TokenType.KEYWORD
        assert lex("IF")[0].type == TokenType.IDENTIFIER


class TestSymbols:
    @pytest.mark.parametrize(
        "source,expected",
        [
            ("+", TokenType.PLUS),
            ("-", TokenType.MINUS),
            ("*", TokenType.STAR),
            ("/", TokenType.SLASH),
            ("%", TokenType.PERCENT),
            ("=", TokenType.ASSIGN),
            ("==", TokenType.EQUAL),
            ("!=", TokenType.NOT_EQUAL),
            ("<", TokenType.LESS),
            ("<=", TokenType.LESS_EQUAL),
            (">", TokenType.GREATER),
            (">=", TokenType.GREATER_EQUAL),
            ("(", TokenType.LPAREN),
            (")", TokenType.RPAREN),
            (",", TokenType.COMMA),
            (":", TokenType.COLON),
        ],
    )
    def test_symbol(
        self,
        lex: Callable[[str], list[Token]],
        source: str,
        expected: TokenType,
    ) -> None:
        assert lex(source)[0].type == expected

    def test_unknown_character_raises(self, lex: Callable[[str], list[Token]]) -> None:
        with pytest.raises(LexError, match="@"):
            lex("@")

    def test_single_bang_raises(self, lex: Callable[[str], list[Token]]) -> None:
        with pytest.raises(LexError):
            lex("!")


class TestComments:
    def test_comment_only(self, lex: Callable[[str], list[Token]]) -> None:
        assert lex("# comment")[0].type == TokenType.EOF

    def test_comment_after_code(self, lex: Callable[[str], list[Token]]) -> None:
        tokens = lex("42 # comment")
        assert tokens[0].value == 42
        assert tokens[1].type == TokenType.EOF

    def test_comment_without_trailing_newline(self, lex: Callable[[str], list[Token]]) -> None:
        assert lex("42 # no newline")[0].value == 42


class TestPositions:
    def test_line_and_column(self, lex: Callable[[str], list[Token]]) -> None:
        tokens = lex("42\n43")
        assert (tokens[0].line, tokens[0].column) == (1, 1)
        # tokens[1] es NEWLINE
        assert (tokens[2].line, tokens[2].column) == (2, 1)

    def test_column_tracks_spaces(self, lex: Callable[[str], list[Token]]) -> None:
        assert lex("   42")[0].column == 4

    def test_line_tracks_newlines(self, lex: Callable[[str], list[Token]]) -> None:
        tokens = lex("\n\n\n42")
        assert tokens[-2].line == 4


class TestNewlines:
    def test_newline_emitted(self, lex: Callable[[str], list[Token]]) -> None:
        tokens = lex("42\n43")
        assert tokens[1].type == TokenType.NEWLINE

    def test_multiple_newlines(self, lex: Callable[[str], list[Token]]) -> None:
        tokens = lex("42\n\n\n43")
        assert sum(1 for t in tokens if t.type == TokenType.NEWLINE) == 3


class TestRealFile:
    """Integración con un fragmento de uruk.ins del enunciado."""

    def test_uruk_header_and_body(self, lex: Callable[[str], list[Token]]) -> None:
        source = (
            "creature Uruk\n"
            "faction isengard\n"
            "health 80\n"
            "vision 6\n"
            "lifespan 400\n"
            "\n"
            "start:\n"
            "if health < 20 goto flee\n"
        )
        tokens = lex(source)
        assert tokens[0].type == TokenType.IDENTIFIER
        assert tokens[0].value == "creature"
        assert any(t.type == TokenType.COLON for t in tokens)
        assert any(t.type == TokenType.KEYWORD and t.value == "goto" for t in tokens)
