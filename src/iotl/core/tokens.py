"""Definición de tokens del lenguaje Instinct."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto


class TokenType(Enum):
    """Tipos de token que produce el lexer."""

    # Literales
    NUMBER = auto()
    TEXT = auto()

    # Identificadores y palabras reservadas
    IDENTIFIER = auto()
    KEYWORD = auto()

    # Operadores aritméticos
    PLUS = auto()  # +
    MINUS = auto()  # -
    STAR = auto()  # *
    SLASH = auto()  # /
    PERCENT = auto()  # %

    # Operadores de comparación
    LESS = auto()  # <
    LESS_EQUAL = auto()  # <=
    GREATER = auto()  # >
    GREATER_EQUAL = auto()  # >=
    EQUAL = auto()  # ==
    NOT_EQUAL = auto()  # !=

    # Asignación
    ASSIGN = auto()  # =

    # Puntuación
    LPAREN = auto()  # (
    RPAREN = auto()  # )
    COMMA = auto()  # ,
    COLON = auto()  # :

    # Especiales
    NEWLINE = auto()
    EOF = auto()


KEYWORDS: frozenset[str] = frozenset({"if", "goto", "and", "or", "not"})
"""Palabras reservadas del lenguaje (sección 2.3 del enunciado)."""


@dataclass(frozen=True, slots=True)
class Token:
    """Un token con su posición en el código fuente."""

    type: TokenType
    value: str | int
    line: int
    column: int

    def __repr__(self) -> str:
        return f"Token({self.type.name}, {self.value!r}, {self.line}:{self.column})"
