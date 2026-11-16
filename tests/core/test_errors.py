"""Tests de la jerarquía de errores."""

from __future__ import annotations

import pytest

from iotl.core.errors import (
    InstinctError,
    InstinctRuntimeError,
    LexError,
    ParseError,
    SemanticError,
)


class TestHierarchy:
    def test_all_errors_inherit_from_instinct_error(self) -> None:
        for cls in (LexError, ParseError, SemanticError, InstinctRuntimeError):
            assert issubclass(cls, InstinctError)

    def test_instinct_error_inherits_from_exception(self) -> None:
        assert issubclass(InstinctError, Exception)


class TestMessageFormatting:
    def test_message_includes_line_and_column(self) -> None:
        err = InstinctError("algo falló", 3, 7)
        text = str(err)
        assert "Línea 3" in text
        assert "columna 7" in text
        assert "algo falló" in text

    def test_attributes_are_accessible(self) -> None:
        err = LexError("mal carácter", 2, 5)
        assert err.message == "mal carácter"
        assert err.line == 2
        assert err.column == 5


class TestSubclasses:
    @pytest.mark.parametrize(
        "cls,message",
        [
            (LexError, "carácter inesperado"),
            (ParseError, "token inesperado"),
            (SemanticError, "etiqueta inexistente"),
            (InstinctRuntimeError, "división por cero"),
        ],
    )
    def test_can_be_raised_and_caught(self, cls: type[InstinctError], message: str) -> None:
        with pytest.raises(InstinctError, match=message):
            raise cls(message, 1, 1)

    @pytest.mark.parametrize("cls", [LexError, ParseError, SemanticError, InstinctRuntimeError])
    def test_caught_as_own_type(self, cls: type[InstinctError]) -> None:
        with pytest.raises(cls):
            raise cls("x", 1, 1)
