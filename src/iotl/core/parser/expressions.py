"""Parser de expresiones con precedencia y asociatividad correctas.

Gramática (de mayor a menor precedencia, según sección 2.5):
    expression := or
    or         := and ( 'or' and )*
    and        := comparison ( 'and' comparison )*
    comparison := additive ( ('<'|'<='|'>'|'>='|'=='|'!=') additive )?
    additive   := multiplicative ( ('+'|'-') multiplicative )*
    multiplicative := unary ( ('*'|'/'|'%') unary )*
    unary      := ('-'|'not') unary | primary
    primary    := NUMBER | TEXT | '(' expression ')' | identifier ['(' args ')']

Los operadores binarios son asociativos por la izquierda, salvo la
comparación que es no asociativa (una sola por nivel).
"""

from __future__ import annotations

from iotl.core.ast.accessors import Constant, FunctionCall, Perception, Variable
from iotl.core.ast.base import Expression
from iotl.core.ast.literals import Number, Text
from iotl.core.ast.operators import (
    Add,
    And,
    BinaryExpression,
    Div,
    Equal,
    Greater,
    GreaterEqual,
    Less,
    LessEqual,
    Mod,
    Mul,
    Negate,
    Not,
    NotEqual,
    Or,
    Sub,
)
from iotl.core.catalogs import Catalogs
from iotl.core.errors import ParseError
from iotl.core.parser.cursor import ParserCursor
from iotl.core.tokens import Token, TokenType

_COMPARISON_OPS: dict[TokenType, type[BinaryExpression]] = {
    TokenType.LESS: Less,
    TokenType.LESS_EQUAL: LessEqual,
    TokenType.GREATER: Greater,
    TokenType.GREATER_EQUAL: GreaterEqual,
    TokenType.EQUAL: Equal,
    TokenType.NOT_EQUAL: NotEqual,
}

_ADDITIVE_OPS: dict[TokenType, type[BinaryExpression]] = {
    TokenType.PLUS: Add,
    TokenType.MINUS: Sub,
}

_MULTIPLICATIVE_OPS: dict[TokenType, type[BinaryExpression]] = {
    TokenType.STAR: Mul,
    TokenType.SLASH: Div,
    TokenType.PERCENT: Mod,
}


class ExpressionParser:
    """Parser de expresiones. Consume tokens del cursor y produce AST."""

    def __init__(self, cursor: ParserCursor, catalogs: Catalogs) -> None:
        self.cursor = cursor
        self.catalogs = catalogs

    def parse(self) -> Expression:
        """Parsea una expresión sin exigir EOF (para sub-expresiones)."""
        return self._parse_or()

    def parse_full(self) -> Expression:
        """Parsea una expresión completa: exige que no queden tokens."""
        expr = self._parse_or()
        while self.cursor.current().type == TokenType.NEWLINE:
            self.cursor.advance()
        token = self.cursor.current()
        if token.type != TokenType.EOF:
            raise ParseError(
                f"Token inesperado después de la expresión: {token.type.name}",
                token.line,
                token.column,
            )
        return expr

    # --- Niveles de precedencia ---

    def _parse_or(self) -> Expression:
        left = self._parse_and()
        while self._is_keyword("or"):
            op_token = self.cursor.advance()
            right = self._parse_and()
            left = Or(left=left, right=right, line=op_token.line, column=op_token.column)
        return left

    def _parse_and(self) -> Expression:
        left = self._parse_comparison()
        while self._is_keyword("and"):
            op_token = self.cursor.advance()
            right = self._parse_comparison()
            left = And(left=left, right=right, line=op_token.line, column=op_token.column)
        return left

    def _parse_comparison(self) -> Expression:
        left = self._parse_additive()
        token = self.cursor.current()
        if token.type in _COMPARISON_OPS:
            op_token = self.cursor.advance()
            right = self._parse_additive()
            cls = _COMPARISON_OPS[op_token.type]
            return cls(left=left, right=right, line=op_token.line, column=op_token.column)
        return left

    def _parse_additive(self) -> Expression:
        left = self._parse_multiplicative()
        while self.cursor.current().type in _ADDITIVE_OPS:
            op_token = self.cursor.advance()
            right = self._parse_multiplicative()
            cls = _ADDITIVE_OPS[op_token.type]
            left = cls(left=left, right=right, line=op_token.line, column=op_token.column)
        return left

    def _parse_multiplicative(self) -> Expression:
        left = self._parse_unary()
        while self.cursor.current().type in _MULTIPLICATIVE_OPS:
            op_token = self.cursor.advance()
            right = self._parse_unary()
            cls = _MULTIPLICATIVE_OPS[op_token.type]
            left = cls(left=left, right=right, line=op_token.line, column=op_token.column)
        return left

    def _parse_unary(self) -> Expression:
        token = self.cursor.current()
        if token.type == TokenType.MINUS:
            op_token = self.cursor.advance()
            # Plegado: -NUMBER → NUMBER(-value)
            if self.cursor.current().type == TokenType.NUMBER:
                num_token = self.cursor.advance()
                assert isinstance(num_token.value, int)
                return Number(
                    value=-num_token.value,
                    line=op_token.line,
                    column=op_token.column,
                )
            operand = self._parse_unary()
            return Negate(operand=operand, line=op_token.line, column=op_token.column)
        if self._is_keyword("not"):
            op_token = self.cursor.advance()
            operand = self._parse_unary()
            return Not(operand=operand, line=op_token.line, column=op_token.column)
        return self._parse_primary()

    # --- Primario ---

    def _parse_primary(self) -> Expression:
        token = self.cursor.current()

        if token.type == TokenType.NUMBER:
            self.cursor.advance()
            assert isinstance(token.value, int)
            return Number(value=token.value, line=token.line, column=token.column)

        if token.type == TokenType.TEXT:
            self.cursor.advance()
            assert isinstance(token.value, str)
            return Text(value=token.value, line=token.line, column=token.column)

        if token.type == TokenType.LPAREN:
            self.cursor.advance()
            expr = self._parse_or()
            self.cursor.expect(TokenType.RPAREN)
            return expr

        if token.type == TokenType.IDENTIFIER:
            return self._parse_identifier()

        raise ParseError(
            f"Se esperaba una expresión, se encontró {token.type.name}",
            token.line,
            token.column,
        )

    def _parse_identifier(self) -> Expression:
        token = self.cursor.advance()
        assert isinstance(token.value, str)
        name = token.value

        # ¿Llamada a función?
        if self.cursor.current().type == TokenType.LPAREN:
            self.cursor.advance()
            args: list[Expression] = []
            if self.cursor.current().type != TokenType.RPAREN:
                args.append(self._parse_or())
                while self.cursor.match(TokenType.COMMA) is not None:
                    args.append(self._parse_or())
            self.cursor.expect(TokenType.RPAREN)
            return self._build_function_call(name, args, token)

        # Constante, percepción o variable
        if name in self.catalogs.constants:
            return Constant(name=name, line=token.line, column=token.column)
        if name in self.catalogs.perceptions:
            return Perception(name=name, line=token.line, column=token.column)
        return Variable(name=name, line=token.line, column=token.column)

    def _build_function_call(self, name: str, args: list[Expression], token: Token) -> FunctionCall:
        if name not in self.catalogs.functions:
            raise ParseError(
                f"Función desconocida: '{name}'",
                token.line,
                token.column,
            )
        expected = self.catalogs.functions.arity(name)
        if len(args) != expected:
            raise ParseError(
                f"La función '{name}' espera {expected} argumento(s), recibió {len(args)}",
                token.line,
                token.column,
            )
        return FunctionCall(name=name, args=tuple(args), line=token.line, column=token.column)

    # --- Utilidades ---

    def _is_keyword(self, keyword: str) -> bool:
        token = self.cursor.current()
        return token.type == TokenType.KEYWORD and token.value == keyword
