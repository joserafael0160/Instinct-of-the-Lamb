"""Parser de un programa .ins completo: cabecera + cuerpo."""

from __future__ import annotations

from iotl.core.ast.species import Species
from iotl.core.catalogs import Catalogs
from iotl.core.errors import ParseError
from iotl.core.lexer import Lexer
from iotl.core.parser.body import BodyParser
from iotl.core.parser.cursor import ParserCursor
from iotl.core.parser.header import HeaderParser
from iotl.core.tokens import TokenType


class ProgramParser:
    """Parser de un .ins completo."""

    def __init__(self, source: str, catalogs: Catalogs) -> None:
        self.tokens = Lexer(source).tokenize()
        self.cursor = ParserCursor(self.tokens)
        self.catalogs = catalogs

    def parse(self) -> Species:
        # 1. Saltar NEWLINEs iniciales
        while self.cursor.current().type == TokenType.NEWLINE:
            self.cursor.advance()

        # 2. Cabecera (deja el cursor en el token tras el último NEWLINE)
        header = HeaderParser(self.cursor).parse()

        # 3. Cuerpo completo (incluye el 'start:' como Label)
        body = BodyParser(self.cursor, self.catalogs).parse()

        # 4. Verificar que el cuerpo arranca en 'start:'
        if "start" not in body.labels:
            token = self.cursor.current()
            raise ParseError(
                "El cuerpo debe contener la etiqueta 'start:'",
                token.line,
                token.column,
            )

        return Species(header=header, body=body)
