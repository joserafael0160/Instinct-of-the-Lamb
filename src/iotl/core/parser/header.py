from __future__ import annotations

from iotl.core.ast.species import Header
from iotl.core.errors import ParseError
from iotl.core.parser.cursor import ParserCursor
from iotl.core.tokens import TokenType

_HEADER_KEYS: frozenset[str] = frozenset(
    {
        "creature",
        "faction",
        "health",
        "vision",
        "lifespan",
    }
)


class HeaderParser:
    """Parser de la cabecera. Consume tokens hasta encontrar 'start:'."""

    def __init__(self, cursor: ParserCursor) -> None:
        self.cursor = cursor
        self.values: dict[str, str | int] = {}
        self.first_token = cursor.current()
        self.first_key: str | None = None

    def parse(self) -> Header:
        """Parsea la cabecera completa. Lanza ParseError si falta algo."""
        while self._at_header_line():
            self._parse_header_line()

        self._validate_all_keys_present()
        self._validate_creature_first()
        return self._build_header()

    # --- Navegación ---

    def _at_header_line(self) -> bool:
        token = self.cursor.current()
        return token.type == TokenType.IDENTIFIER and str(token.value) in _HEADER_KEYS

    # --- Parseo de una línea ---

    def _parse_header_line(self) -> None:
        key_token = self.cursor.advance()
        key = str(key_token.value)

        if self.first_key is None:
            self.first_key = key

        if key in self.values:
            raise ParseError(
                f"Clave de cabecera duplicada: '{key}'",
                key_token.line,
                key_token.column,
            )

        value_token = self.cursor.current()
        if key in ("creature", "faction"):
            if value_token.type != TokenType.IDENTIFIER:
                raise ParseError(
                    f"'{key}' espera un identificador, se encontró {value_token.type.name}",
                    value_token.line,
                    value_token.column,
                )
            self.cursor.advance()
            self.values[key] = str(value_token.value)
        else:  # health, vision, lifespan
            if value_token.type != TokenType.NUMBER:
                raise ParseError(
                    f"'{key}' espera un entero, se encontró {value_token.type.name}",
                    value_token.line,
                    value_token.column,
                )
            self.cursor.advance()
            assert isinstance(value_token.value, int)
            self.values[key] = value_token.value

        # Saltar NEWLINEs tras la línea
        while self.cursor.current().type == TokenType.NEWLINE:
            self.cursor.advance()

    # --- Validaciones ---

    def _validate_all_keys_present(self) -> None:
        missing = _HEADER_KEYS - set(self.values.keys())
        if missing:
            token = self.first_token
            raise ParseError(
                f"Faltan claves de cabecera: {sorted(missing)}",
                token.line,
                token.column,
            )

    def _validate_creature_first(self) -> None:
        if self.first_key != "creature":
            raise ParseError(
                "La primera línea de la cabecera debe ser 'creature Name'",
                self.first_token.line,
                self.first_token.column,
            )

    def _build_header(self) -> Header:
        health = self.values["health"]
        vision = self.values["vision"]
        lifespan = self.values["lifespan"]
        assert isinstance(health, int)
        assert isinstance(vision, int)
        assert isinstance(lifespan, int)

        if health <= 0:
            raise ParseError(
                f"'health' debe ser > 0, se encontró {health}",
                self.first_token.line,
                self.first_token.column,
            )
        if vision < 1:
            raise ParseError(
                f"'vision' debe ser >= 1, se encontró {vision}",
                self.first_token.line,
                self.first_token.column,
            )
        if lifespan <= 0:
            raise ParseError(
                f"'lifespan' debe ser > 0, se encontró {lifespan}",
                self.first_token.line,
                self.first_token.column,
            )

        return Header(
            creature=str(self.values["creature"]),
            faction=str(self.values["faction"]),
            health=health,
            vision=vision,
            lifespan=lifespan,
        )
