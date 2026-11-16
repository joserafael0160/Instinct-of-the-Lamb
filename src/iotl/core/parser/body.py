"""Parser del cuerpo de una especie Instinct."""

from __future__ import annotations

from iotl.core.ast.body import Body
from iotl.core.ast.instructions.actions import Action
from iotl.core.ast.instructions.assignment import Assign
from iotl.core.ast.instructions.base import Instruction
from iotl.core.ast.instructions.control import Goto, IfGoto, Label
from iotl.core.catalogs import Catalogs
from iotl.core.errors import ParseError
from iotl.core.parser.cursor import ParserCursor
from iotl.core.parser.expressions import ExpressionParser
from iotl.core.tokens import TokenType


class BodyParser:
    """Parser del cuerpo: secuencia de instrucciones separadas por NEWLINE."""

    def __init__(self, cursor: ParserCursor, catalogs: Catalogs) -> None:
        self.cursor = cursor
        self.catalogs = catalogs
        self.expr_parser = ExpressionParser(cursor, catalogs)

    def parse(self) -> Body:
        body = Body()
        while True:
            while self.cursor.current().type == TokenType.NEWLINE:
                self.cursor.advance()
            if self.cursor.current().type == TokenType.EOF:
                break
            instr = self._parse_instruction()
            if isinstance(instr, Label):
                body.labels[instr.name] = len(body.instructions)
            body.instructions.append(instr)
            self.cursor.match(TokenType.NEWLINE)
        return body

    # --- Instrucciones individuales ---

    def _parse_instruction(self) -> Instruction:
        token = self.cursor.current()
        if token.type == TokenType.KEYWORD:
            if token.value == "goto":
                return self._parse_goto()
            if token.value == "if":
                return self._parse_if_goto()
            raise ParseError(
                f"Palabra reservada inesperada al inicio de instrucción: '{token.value}'",
                token.line,
                token.column,
            )
        if token.type == TokenType.IDENTIFIER:
            return self._parse_identifier_line()
        raise ParseError(
            f"Se esperaba una instrucción, se encontró {token.type.name}",
            token.line,
            token.column,
        )

    def _parse_goto(self) -> Goto:
        goto_token = self.cursor.advance()
        name_token = self.cursor.expect(TokenType.IDENTIFIER)
        return Goto(
            target_name=str(name_token.value),
            line=goto_token.line,
            column=goto_token.column,
        )

    def _parse_if_goto(self) -> IfGoto:
        if_token = self.cursor.advance()
        condition = self.expr_parser.parse()
        goto_token = self.cursor.current()
        if goto_token.type != TokenType.KEYWORD or goto_token.value != "goto":
            raise ParseError(
                "Se esperaba 'goto' después de la condición del 'if'",
                goto_token.line,
                goto_token.column,
            )
        self.cursor.advance()
        name_token = self.cursor.expect(TokenType.IDENTIFIER)
        return IfGoto(
            condition=condition,
            target_name=str(name_token.value),
            line=if_token.line,
            column=if_token.column,
        )

    def _parse_identifier_line(self) -> Instruction:
        ident_token = self.cursor.current()
        next_token = self.cursor.peek()

        if next_token.type == TokenType.COLON:
            self.cursor.advance()  # ident
            self.cursor.advance()  # colon
            return Label(
                name=str(ident_token.value),
                line=ident_token.line,
                column=ident_token.column,
            )

        if next_token.type == TokenType.ASSIGN:
            self.cursor.advance()  # ident
            self.cursor.advance()  # assign
            expr = self.expr_parser.parse()
            return Assign(
                name=str(ident_token.value),
                expression=expr,
                line=ident_token.line,
                column=ident_token.column,
            )

        if next_token.type == TokenType.LPAREN:
            return self._parse_action()

        raise ParseError(
            f"Se esperaba ':', '=' o '(' después de '{ident_token.value}'",
            ident_token.line,
            ident_token.column,
        )

    def _parse_action(self) -> Action:
        name_token = self.cursor.expect(TokenType.IDENTIFIER)
        name = str(name_token.value)
        if name not in self.catalogs.actions:
            raise ParseError(
                f"Acción desconocida: '{name}'",
                name_token.line,
                name_token.column,
            )
        self.cursor.expect(TokenType.LPAREN)
        args = []
        if self.cursor.current().type != TokenType.RPAREN:
            args.append(self.expr_parser.parse())
            while self.cursor.match(TokenType.COMMA) is not None:
                args.append(self.expr_parser.parse())
        self.cursor.expect(TokenType.RPAREN)

        expected = self.catalogs.actions.arity(name)
        if len(args) != expected:
            raise ParseError(
                f"La acción '{name}' espera {expected} argumento(s), recibió {len(args)}",
                name_token.line,
                name_token.column,
            )

        return self.catalogs.actions.create(
            name=name,
            args=tuple(args),
            line=name_token.line,
            column=name_token.column,
        )
