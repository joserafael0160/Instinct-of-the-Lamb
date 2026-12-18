"""Tests del HeaderParser."""

from __future__ import annotations

from collections.abc import Callable

import pytest

from iotl.core.ast.species import Header
from iotl.core.errors import ParseError
from iotl.core.lexer import Lexer
from iotl.core.parser.cursor import ParserCursor
from iotl.core.parser.header import HeaderParser


@pytest.fixture
def parse_header() -> Callable[[str], Header]:
    def _parse(source: str) -> Header:
        tokens = Lexer(source).tokenize()
        return HeaderParser(ParserCursor(tokens)).parse()

    return _parse


class TestValidHeaders:
    def test_full_header(self, parse_header: Callable[[str], Header]) -> None:
        header = parse_header(
            "creature Uruk\nfaction isengard\nhealth 80\nvision 6\nlifespan 400\n\nstart:\n"
        )
        assert header.creature == "Uruk"
        assert header.faction == "isengard"
        assert header.health == 80
        assert header.vision == 6
        assert header.lifespan == 400

    def test_any_order_after_creature(self, parse_header: Callable[[str], Header]) -> None:
        header = parse_header(
            "creature Foo\nvision 5\nlifespan 100\nhealth 50\nfaction bar\n\nstart:\n"
        )
        assert header.creature == "Foo"
        assert header.health == 50


class TestMissingKeys:
    @pytest.mark.parametrize(
        "source,missing",
        [
            ("creature X\nfaction Y\nhealth 1\nvision 1\nstart:\n", "lifespan"),
            ("creature X\nfaction Y\nhealth 1\nlifespan 1\nstart:\n", "vision"),
            ("creature X\nfaction Y\nvision 1\nlifespan 1\nstart:\n", "health"),
            ("creature X\nhealth 1\nvision 1\nlifespan 1\nstart:\n", "faction"),
            ("faction Y\nhealth 1\nvision 1\nlifespan 1\nstart:\n", "creature"),
        ],
    )
    def test_missing_key_raises(
        self, parse_header: Callable[[str], Header], source: str, missing: str
    ) -> None:
        with pytest.raises(ParseError, match=missing):
            parse_header(source)

    def test_creature_not_first_raises(self, parse_header: Callable[[str], Header]) -> None:
        with pytest.raises(ParseError, match="primera línea"):
            parse_header("vision 5\ncreature Foo\nlifespan 100\nhealth 50\nfaction bar\nstart:\n")


class TestDuplicates:
    def test_duplicate_key_raises(self, parse_header: Callable[[str], Header]) -> None:
        with pytest.raises(ParseError, match="duplicada"):
            parse_header(
                "creature X\ncreature Y\nfaction Z\nhealth 1\nvision 1\nlifespan 1\nstart:\n"
            )


class TestInvalidValues:
    def test_health_zero_raises(self, parse_header: Callable[[str], Header]) -> None:
        with pytest.raises(ParseError, match="health"):
            parse_header("creature X\nfaction Y\nhealth 0\nvision 1\nlifespan 1\nstart:\n")

    def test_health_negative_raises(self, parse_header: Callable[[str], Header]) -> None:
        with pytest.raises(ParseError, match="health"):
            parse_header("creature X\nfaction Y\nhealth -5\nvision 1\nlifespan 1\nstart:\n")

    def test_vision_zero_raises(self, parse_header: Callable[[str], Header]) -> None:
        with pytest.raises(ParseError, match="vision"):
            parse_header("creature X\nfaction Y\nhealth 1\nvision 0\nlifespan 1\nstart:\n")

    def test_lifespan_zero_raises(self, parse_header: Callable[[str], Header]) -> None:
        with pytest.raises(ParseError, match="lifespan"):
            parse_header("creature X\nfaction Y\nhealth 1\nvision 1\nlifespan 0\nstart:\n")

    def test_health_text_raises(self, parse_header: Callable[[str], Header]) -> None:
        with pytest.raises(ParseError, match="entero"):
            parse_header('creature X\nfaction Y\nhealth "abc"\nvision 1\nlifespan 1\nstart:\n')

    def test_creature_number_raises(self, parse_header: Callable[[str], Header]) -> None:
        with pytest.raises(ParseError, match="identificador"):
            parse_header("creature 42\nfaction Y\nhealth 1\nvision 1\nlifespan 1\nstart:\n")
