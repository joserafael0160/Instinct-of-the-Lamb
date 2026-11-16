"""Base de las instrucciones del AST y protocolo del contexto de ejecución."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Protocol

from iotl.core.ast.base import EvaluationContext


class ExecutionContext(EvaluationContext, Protocol):
    """Protocolo del contexto de ejecución.

    Extiende EvaluationContext (variables, percepciones, constantes, funciones)
    con operaciones propias de la ejecución de instrucciones.
    """

    def set_variable(self, name: str, value: int | str) -> None:
        """Asigna una variable."""
        ...

    def execute_action(
        self,
        name: str,
        args: tuple[int | str, ...],
        line: int,
        column: int,
    ) -> None:
        """Ejecuta una acción del mundo con sus argumentos ya evaluados."""
        ...

    def resolve_label(self, name: str) -> int:
        """Devuelve el índice de instrucción al que apunta la etiqueta.

        Lanza KeyError si la etiqueta no existe (el chequeo semántico
        previo debería haberlo detectado).
        """
        ...


class Instruction(ABC):
    """Base abstracta de todas las instrucciones del AST.

    Cada instrucción conoce su posición en el código fuente y sabe
    ejecutarse a sí misma contra un contexto de ejecución.

    Contrato de `execute`:
    - Devuelve None si la ejecución debe continuar con la siguiente
      instrucción (control secuencial).
    - Devuelve un int si la ejecución debe saltar a esa posición
      (control de flujo: goto, if goto).
    """

    line: int
    column: int

    @abstractmethod
    def execute(self, context: ExecutionContext) -> int | None:
        """Ejecuta esta instrucción y devuelve el siguiente PC o None."""
        ...
