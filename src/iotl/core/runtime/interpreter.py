"""Intérprete que recorre el AST de una especie y ejecuta turnos."""

from __future__ import annotations

from iotl.core.ast.instructions.actions import Action, Wait
from iotl.core.ast.instructions.base import ExecutionContext
from iotl.core.ast.species import Species
from iotl.core.errors import InstinctRuntimeError
from iotl.core.runtime.creature import CreatureState


class Interpreter:
    """Ejecuta turnos de una criatura según su especie.

    Es stateless respecto a la criatura: recibe su estado como parámetro.
    Eso permite tener múltiples criaturas compartiendo el mismo intérprete
    (si son de la misma especie).
    """

    MAX_LINES_PER_TURN: int = 100
    """Máximo de instrucciones ejecutadas por turno (sección 2.7 del enunciado)."""

    def __init__(self, species: Species) -> None:
        self.species = species

    def reset(self, creature: CreatureState) -> None:
        """Reinicia el estado de la criatura al inicio del programa."""
        creature.pc = self.species.body.labels["start"]
        creature.sleep_counter = 0
        creature.variables.clear()

    def take_turn(self, creature: CreatureState, ctx: ExecutionContext) -> None:
        """Ejecuta un turno completo de la criatura.

        Reglas (sección 2.7):
        - Si está dormida (sleep_counter > 0), decrementa y retorna.
        - Si no, ejecuta desde creature.pc hasta:
          * Ejecutar una acción que consume turno (fin del turno).
          * Alcanzar MAX_LINES_PER_TURN sin acción (fin del turno).
          * Alcanzar el final del cuerpo (el próximo turno arranca en start).
        - wait(n) duerme (n - 1) turnos adicionales.
        """
        if creature.sleep_counter > 0:
            creature.sleep_counter -= 1
            return

        lines_executed = 0
        body_len = len(self.species.body.instructions)

        while lines_executed < self.MAX_LINES_PER_TURN:
            if creature.pc >= body_len:
                creature.pc = self.species.body.labels["start"]
                continue

            instr = self.species.body.instructions[creature.pc]

            if isinstance(instr, Wait):
                n = instr.args[0].evaluate(ctx)
                ctx.execute_action(instr.NAME, (n,), instr.line, instr.column)
                if not isinstance(n, int):
                    raise InstinctRuntimeError(
                        "wait() requiere un entero", instr.line, instr.column
                    )
                creature.sleep_counter = max(0, n - 1)
                creature.pc += 1
                break

            next_pc = instr.execute(ctx)
            lines_executed += 1

            if next_pc is not None:
                creature.pc = next_pc
            else:
                creature.pc += 1

            if isinstance(instr, Action) and instr.CONSUMES_TURN:
                break
