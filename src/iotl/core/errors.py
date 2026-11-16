"""Errores del compilador e intérprete de Instinct.

Todos los errores llevan línea y columna para que la UI pueda señalarlos
con precisión. Se distinguen por fase: léxica, sintáctica, semántica y
ejecución.
"""

from __future__ import annotations


class InstinctError(Exception):
    """Base de todos los errores del lenguaje Instinct.

    Args:
        message: descripción legible del error.
        line: línea del código fuente (1-indexada).
        column: columna del código fuente (1-indexada).
    """

    def __init__(self, message: str, line: int, column: int) -> None:
        self.message = message
        self.line = line
        self.column = column
        super().__init__(f"Línea {line}, columna {column}: {message}")


class LexError(InstinctError):
    """Error en la fase léxica (carácter desconocido, texto sin cerrar, etc.)."""


class ParseError(InstinctError):
    """Error en la fase sintáctica (token inesperado, expresión mal formada)."""


class SemanticError(InstinctError):
    """Error en la fase semántica (etiqueta inexistente, acción desconocida, etc.)."""


class InstinctRuntimeError(InstinctError):
    """Error en tiempo de ejecución (división por cero, tipo incompatible, etc.).

    Se llama InstinctRuntimeError para no colisionar con el RuntimeError
    nativo de Python.
    """
