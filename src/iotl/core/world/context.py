"""WorldExecutionContext: implementa ExecutionContext sobre el mundo real.

En Fase 8b, las percepciones y funciones (see/name) quedan para Fase 8c.
Los tests de acciones usan literales para no depender de ellas.
"""

from __future__ import annotations

from iotl.core.catalogs import Catalogs
from iotl.core.errors import InstinctRuntimeError
from iotl.core.world.actions import (
    apply_attack,
    apply_consume,
    apply_move,
    apply_reproduce,
    apply_roar,
    apply_say,
    apply_wait,
)
from iotl.core.world.entities import Creature
from iotl.core.world.world import World


class WorldExecutionContext:
    """Contexto de ejecución: conecta el intérprete con el mundo."""

    def __init__(self, world: World, creature: Creature, catalogs: Catalogs) -> None:
        self.world = world
        self.creature = creature
        self.catalogs = catalogs

    # --- Variables ---

    def get_variable(self, name: str) -> int | str:
        if name not in self.creature.state.variables:
            raise KeyError(name)
        return self.creature.state.variables[name]

    def set_variable(self, name: str, value: int | str) -> None:
        self.creature.state.variables[name] = value

    # --- Percepciones y funciones (Fase 8c) ---

    def get_perception(self, name: str) -> int | str:
        raise InstinctRuntimeError(
            f"Percepción '{name}' no implementada todavía (Fase 8c)",
            0,
            0,
        )

    def call_function(self, name: str, args: list[int | str]) -> int | str:
        raise InstinctRuntimeError(
            f"Función '{name}' no implementada todavía (Fase 8c)",
            0,
            0,
        )

    # --- Constantes ---

    def get_constant(self, name: str) -> int:
        return self.catalogs.constants.get(name)

        # --- Dispatch de acciones ---

    def execute_action(
        self,
        name: str,
        args: tuple[int | str, ...],
        line: int,
        column: int,
    ) -> None:
        if name == "attack":
            if len(args) != 3:
                raise InstinctRuntimeError(
                    f"attack espera 3 argumentos, recibió {len(args)}", line, column
                )
            apply_attack(self.world, self.creature, args[0], args[1], args[2], line, column)
        elif name == "consume":
            if len(args) != 4:
                raise InstinctRuntimeError(
                    f"consume espera 4 argumentos, recibió {len(args)}", line, column
                )
            apply_consume(
                self.world,
                self.creature,
                args[0],
                args[1],
                args[2],
                args[3],
                line,
                column,
            )
        elif name == "move":
            if len(args) != 3:
                raise InstinctRuntimeError(
                    f"move espera 3 argumentos, recibió {len(args)}", line, column
                )
            apply_move(self.world, self.creature, args[0], args[1], args[2], line, column)
        elif name == "reproduce":
            if len(args) != 3:
                raise InstinctRuntimeError(
                    f"reproduce espera 3 argumentos, recibió {len(args)}", line, column
                )
            apply_reproduce(self.world, self.creature, args[0], args[1], args[2], line, column)
        elif name == "roar":
            if len(args) != 1:
                raise InstinctRuntimeError(
                    f"roar espera 1 argumento, recibió {len(args)}", line, column
                )
            apply_roar(self.world, self.creature, args[0], line, column)
        elif name == "say":
            if len(args) != 1:
                raise InstinctRuntimeError(
                    f"say espera 1 argumento, recibió {len(args)}", line, column
                )
            apply_say(self.world, self.creature, args[0], line, column)
        elif name == "wait":
            if len(args) != 1:
                raise InstinctRuntimeError(
                    f"wait espera 1 argumento, recibió {len(args)}", line, column
                )
            apply_wait(self.world, self.creature, args[0], line, column)
        else:
            raise InstinctRuntimeError(f"Acción desconocida: '{name}'", line, column)

    # --- Control de flujo ---

    def resolve_label(self, name: str) -> int:
        return self.creature.species.body.labels[name]
