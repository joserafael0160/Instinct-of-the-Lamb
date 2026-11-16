"""Base del AST: Expression y protocolo del contexto de evaluación."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Protocol


class EvaluationContext(Protocol):
    """Protocolo del contexto de evaluación.

    El simulador implementa este protocolo. El AST no sabe (ni le importa)
    cómo se implementa. Solo sabe que puede pedir variables, percepciones,
    constantes y llamadas a funciones.
    """

    def get_variable(self, name: str) -> int | str:
        """Devuelve el valor de una variable. Lanza KeyError si no está asignada."""
        ...

    def get_perception(self, name: str) -> int | str:
        """Devuelve el valor de una percepción. Lanza KeyError si no existe."""
        ...

    def get_constant(self, name: str) -> int:
        """Devuelve el valor de una constante. Lanza KeyError si no existe."""
        ...

    def call_function(self, name: str, args: list[int | str]) -> int | str:
        """Llama a una función reservada. Lanza InstinctRuntimeError si falla."""
        ...


class Expression(ABC):
    """Base abstracta de todos los nodos de expresión del AST.

    Cada expresión conoce su posición en el código fuente (line, column)
    para que los errores de ejecución se reporten con precisión.
    Cada expresión sabe evaluarse a sí misma contra un contexto.
    """

    line: int
    column: int

    @abstractmethod
    def evaluate(self, context: EvaluationContext) -> int | str:
        """Evalúa esta expresión y devuelve su valor (int o str)."""
        ...
