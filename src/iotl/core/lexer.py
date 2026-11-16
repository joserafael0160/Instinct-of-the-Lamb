"""Lexer (tokenizador) para el lenguaje Instinct.

Reglas léxicas (sección 2.3 del enunciado):
- Comentarios empiezan por # y llegan hasta el final de la línea.
- Identificadores: empiezan por letra ASCII o _, siguen con letras ASCII, dígitos o _.
- Palabras reservadas: if, goto, and, or, not.
- Números: secuencias de dígitos ASCII (enteros).
- Textos: entre comillas dobles, en una sola línea.
- Símbolos: + - * / % = == != < <= > >= ( ) , :
- Indentación libre e irrelevante.
- Case-sensitive.
"""

from __future__ import annotations

from iotl.core.errors import LexError
from iotl.core.tokens import KEYWORDS, Token, TokenType

_SIMPLE_SYMBOLS: dict[str, TokenType] = {
    "+": TokenType.PLUS,
    "-": TokenType.MINUS,
    "*": TokenType.STAR,
    "/": TokenType.SLASH,
    "%": TokenType.PERCENT,
    "(": TokenType.LPAREN,
    ")": TokenType.RPAREN,
    ",": TokenType.COMMA,
    ":": TokenType.COLON,
}

_DIGITS = "0123456789"


class Lexer:
    """Convierte código fuente Instinct en una lista de tokens."""

    def __init__(self, source: str) -> None:
        self.source = source
        self.pos = 0
        self.line = 1
        self.column = 1

    # --- Navegación ---

    def _current(self) -> str | None:
        if self.pos >= len(self.source):
            return None
        return self.source[self.pos]

    def _advance(self) -> str:
        ch = self.source[self.pos]
        self.pos += 1
        if ch == "\n":
            self.line += 1
            self.column = 1
        else:
            self.column += 1
        return ch

    # --- Utilidades ---

    def _skip_whitespace_and_comments(self) -> None:
        while True:
            ch = self._current()
            if ch is None:
                return
            if ch in " \t\r":
                self._advance()
            elif ch == "#":
                while self._current() is not None and self._current() != "\n":
                    self._advance()
            else:
                return

    # --- Lectores ---

    def _read_number(self) -> Token:
        line, col = self.line, self.column
        start = self.pos
        while True:
            ch = self._current()
            if ch is None or ch not in _DIGITS:
                break
            self._advance()
        return Token(TokenType.NUMBER, int(self.source[start : self.pos]), line, col)

    def _read_text(self) -> Token:
        line, col = self.line, self.column
        self._advance()  # comilla de apertura
        start = self.pos
        while True:
            ch = self._current()
            if ch is None or ch == '"':
                break
            if ch in ("\n", "\r"):
                raise LexError("Texto sin cerrar (salto de línea dentro de comillas)", line, col)
            self._advance()
        if self._current() is None:
            raise LexError("Texto sin cerrar", line, col)
        text = self.source[start : self.pos]
        self._advance()  # comilla de cierre
        return Token(TokenType.TEXT, text, line, col)

    def _read_identifier_or_keyword(self) -> Token:
        line, col = self.line, self.column
        start = self.pos
        while True:
            ch = self._current()
            if ch is None or not (ch.isascii() and (ch.isalnum() or ch == "_")):
                break
            self._advance()
        value = self.source[start : self.pos]
        ttype = TokenType.KEYWORD if value in KEYWORDS else TokenType.IDENTIFIER
        return Token(ttype, value, line, col)

    def _read_symbol(self) -> Token:
        line, col = self.line, self.column
        ch = self._advance()

        if ch in _SIMPLE_SYMBOLS:
            return Token(_SIMPLE_SYMBOLS[ch], ch, line, col)

        if ch == "=":
            if self._current() == "=":
                self._advance()
                return Token(TokenType.EQUAL, "==", line, col)
            return Token(TokenType.ASSIGN, "=", line, col)

        if ch == "!":
            if self._current() == "=":
                self._advance()
                return Token(TokenType.NOT_EQUAL, "!=", line, col)
            raise LexError("Carácter inesperado '!'. ¿Querías '!='?", line, col)

        if ch == "<":
            if self._current() == "=":
                self._advance()
                return Token(TokenType.LESS_EQUAL, "<=", line, col)
            return Token(TokenType.LESS, "<", line, col)

        if ch == ">":
            if self._current() == "=":
                self._advance()
                return Token(TokenType.GREATER_EQUAL, ">=", line, col)
            return Token(TokenType.GREATER, ">", line, col)

        raise LexError(f"Carácter inesperado: {ch!r}", line, col)

    # --- API pública ---

    def tokenize(self) -> list[Token]:
        """Devuelve la lista completa de tokens, terminando en EOF."""
        tokens: list[Token] = []
        while True:
            self._skip_whitespace_and_comments()
            ch = self._current()
            if ch is None:
                break

            if ch == "\n":
                line, col = self.line, self.column
                self._advance()
                tokens.append(Token(TokenType.NEWLINE, "\n", line, col))
            elif ch in _DIGITS:
                tokens.append(self._read_number())
            elif ch == '"':
                tokens.append(self._read_text())
            elif (ch.isascii() and ch.isalpha()) or ch == "_":
                tokens.append(self._read_identifier_or_keyword())
            else:
                tokens.append(self._read_symbol())

        tokens.append(Token(TokenType.EOF, "", self.line, self.column))
        return tokens
