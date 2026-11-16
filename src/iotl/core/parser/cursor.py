"""Cursor de tokens: navegación y expectativas."""

from __future__ import annotations

from iotl.core.errors import ParseError
from iotl.core.tokens import Token, TokenType


class ParserCursor:
    """Navegador sobre la lista de tokens con operaciones de parser."""

    def __init__(self, tokens: list[Token]) -> None:
        self.tokens = tokens
        self.pos = 0

    def current(self) -> Token:
        return self.tokens[self.pos]

    def peek(self, offset: int = 1) -> Token:
        idx = self.pos + offset
        if idx >= len(self.tokens):
            return self.tokens[-1]  # EOF
        return self.tokens[idx]

    def advance(self) -> Token:
        token = self.tokens[self.pos]
        if self.pos < len(self.tokens) - 1:
            self.pos += 1
        return token

    def expect(self, token_type: TokenType) -> Token:
        token = self.current()
        if token.type != token_type:
            raise ParseError(
                f"Se esperaba {token_type.name}, se encontró {token.type.name}",
                token.line,
                token.column,
            )
        return self.advance()

    def match(self, token_type: TokenType) -> Token | None:
        if self.current().type == token_type:
            return self.advance()
        return None
