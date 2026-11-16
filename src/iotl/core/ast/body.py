"""Cuerpo de una especie: secuencia de instrucciones + índice de etiquetas."""

from __future__ import annotations

from dataclasses import dataclass, field

from iotl.core.ast.instructions.base import Instruction


@dataclass
class Body:
    """Cuerpo de una especie Instinct.

    - instructions: lista ordenada de instrucciones.
    - labels: nombre de etiqueta → índice en instructions.
    """

    instructions: list[Instruction] = field(default_factory=list)
    labels: dict[str, int] = field(default_factory=dict)

    def __len__(self) -> int:
        return len(self.instructions)

    def __getitem__(self, index: int) -> Instruction:
        return self.instructions[index]
