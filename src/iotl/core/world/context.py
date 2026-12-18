"""WorldExecutionContext: implementa ExecutionContext sobre el mundo real."""

from __future__ import annotations

from collections.abc import Callable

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
from iotl.core.world.sensors import eval_name, eval_see, sense_all_base
from iotl.core.world.world import World

ActionHandler = Callable[[World, Creature, tuple[int | str, ...], int, int], None]
FunctionHandler = Callable[[list[int | str]], int | str]


def _base_action_handlers() -> dict[str, ActionHandler]:
    return {
        "attack": lambda w, c, a, ln, col: apply_attack(w, c, a[0], a[1], a[2], ln, col),
        "consume": lambda w, c, a, ln, col: apply_consume(w, c, a[0], a[1], a[2], a[3], ln, col),
        "move": lambda w, c, a, ln, col: apply_move(w, c, a[0], a[1], a[2], ln, col),
        "reproduce": lambda w, c, a, ln, col: apply_reproduce(w, c, a[0], a[1], a[2], ln, col),
        "roar": lambda w, c, a, ln, col: apply_roar(w, c, a[0], ln, col),
        "say": lambda w, c, a, ln, col: apply_say(w, c, a[0], ln, col),
        "wait": lambda w, c, a, ln, col: apply_wait(w, c, a[0], ln, col),
    }


class WorldExecutionContext:
    """Contexto de ejecución: conecta el intérprete con el mundo."""

    def __init__(self, world: World, creature: Creature, catalogs: Catalogs) -> None:
        self.world = world
        self.creature = creature
        self.catalogs = catalogs

        self._perceptions: dict[str, int | str] = {}
        self._dynamic_perceptions: dict[str, Callable[[], int | str]] = {
            "random": lambda: self.world.rng.randint(0, 99),
        }
        self._functions: dict[str, FunctionHandler] = {
            "see": lambda args: eval_see(self.world, self.creature, args, self.catalogs),
            "name": lambda args: eval_name(self.world, self.creature, args),
        }
        self._actions: dict[str, ActionHandler] = _base_action_handlers()

        self.refresh_perceptions()

    # --- Variables ---

    def get_variable(self, name: str) -> int | str:
        if name not in self.creature.state.variables:
            raise KeyError(name)
        return self.creature.state.variables[name]

    def set_variable(self, name: str, value: int | str) -> None:
        self.creature.state.variables[name] = value

    # --- Percepciones y funciones ---

    def refresh_perceptions(self) -> None:
        """Recalcula el snapshot de percepciones al inicio del turno."""
        self._perceptions = sense_all_base(self.world, self.creature)

    def snapshot_perceptions(self) -> dict[str, int | str]:
        """Devuelve una copia del snapshot actual (útil para inspector/debug)."""
        return dict(self._perceptions)

    def get_perception(self, name: str) -> int | str:
        if name in self._dynamic_perceptions:
            return self._dynamic_perceptions[name]()
        if name in self._perceptions:
            return self._perceptions[name]
        raise KeyError(name)

    def call_function(self, name: str, args: list[int | str]) -> int | str:
        if name not in self._functions:
            raise KeyError(name)
        return self._functions[name](args)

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
        handler = self._actions.get(name)
        if handler is None:
            raise InstinctRuntimeError(f"Acción desconocida: '{name}'", line, column)
        expected = self.catalogs.actions.arity(name)
        if len(args) != expected:
            raise InstinctRuntimeError(
                f"{name} espera {expected} argumento(s), recibió {len(args)}",
                line,
                column,
            )
        handler(self.world, self.creature, args, line, column)

    # --- Control de flujo ---

    def resolve_label(self, name: str) -> int:
        return self.creature.species.body.labels[name]
