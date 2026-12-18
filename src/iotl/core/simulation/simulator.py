"""Simulador: ejecuta ticks completos sobre un World."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol

from iotl.core.ast.instructions.base import ExecutionContext
from iotl.core.catalogs import Catalogs
from iotl.core.errors import InstinctRuntimeError
from iotl.core.world.context import WorldExecutionContext
from iotl.core.world.entities import Creature
from iotl.core.world.world import World


class SimulationExtension(Protocol):
    """Hook opcional para extensiones temáticas (p. ej. Cults en Fase 12)."""

    def on_tick_start(self, world: World) -> None: ...

    def on_tick_end(self, world: World) -> None: ...


ContextFactory = Callable[[World, Creature, Catalogs], ExecutionContext]


@dataclass(frozen=True, slots=True)
class TickResult:
    """Resumen inmutable de lo ocurrido durante un tick."""

    tick: int
    alive_count: int
    deaths: int
    runtime_errors: int
    logs: tuple[str, ...]


class Simulator:
    """Orquesta la simulación por ticks respetando las leyes del enunciado."""

    def __init__(
        self,
        world: World,
        catalogs: Catalogs,
        context_factory: ContextFactory | None = None,
        extensions: list[SimulationExtension] | None = None,
    ) -> None:
        self.world = world
        self.catalogs = catalogs
        self._context_factory: ContextFactory = context_factory or WorldExecutionContext
        self._extensions: list[SimulationExtension] = list(extensions or [])

    def step(self) -> TickResult:
        """Ejecuta un tick completo y devuelve su resumen."""
        self.world.tick += 1
        log_start = len(self.world.log)

        for ext in self._extensions:
            ext.on_tick_start(self.world)

        deaths = 0
        runtime_errors = 0

        # 1. Orden aleatorio de turnos sobre criaturas vivas al inicio del tick
        turn_order = self.world.creatures_list()
        self.world.rng.shuffle(turn_order)

        # 2. Turno de cada criatura
        for creature in turn_order:
            if not self._is_active_creature(creature):
                continue

            assert creature.interpreter is not None
            ctx = self._context_factory(self.world, creature, self.catalogs)
            try:
                creature.interpreter.take_turn(creature.state, ctx)
            except InstinctRuntimeError as err:
                runtime_errors += 1
                deaths += 1
                self.world.add_log(
                    f"ERROR (ictus) {creature.name} ({creature.x},{creature.y}) "
                    f"línea {err.line}: {err.message}"
                )
                creature.health = 0
                self.world.remove_creature(creature)

        # 3. Reglas de fin de tick (sección 3.4)
        deaths += self._apply_end_of_tick()

        for ext in self._extensions:
            ext.on_tick_end(self.world)

        self.world.advance_roars()

        return TickResult(
            tick=self.world.tick,
            alive_count=self.world.total_creatures(),
            deaths=deaths,
            runtime_errors=runtime_errors,
            logs=tuple(self.world.log[log_start:]),
        )

    def run(self, ticks: int) -> list[TickResult]:
        """Ejecuta exactamente `ticks` ticks y devuelve sus resúmenes."""
        if ticks < 0:
            raise ValueError(f"El número de ticks no puede ser negativo: {ticks}")
        return [self.step() for _ in range(ticks)]

    # --- Reglas internas ---

    def _is_active_creature(self, creature: Creature) -> bool:
        if not creature.is_alive:
            return False
        cell = self.world.get_cell(creature.x, creature.y)
        return cell is not None and cell.creature is creature

    def _apply_end_of_tick(self) -> int:
        deaths = 0
        for creature in self.world.creatures_list():
            creature.health -= 1
            creature.age = max(0, creature.age + 1)

            if creature.health <= 0:
                self.world.add_log(f"{creature.name} ({creature.x},{creature.y}) murió (sin vida)")
                self.world.remove_creature(creature)
                deaths += 1
            elif creature.age >= creature.lifespan:
                self.world.add_log(
                    f"{creature.name} ({creature.x},{creature.y}) murió de vejez "
                    f"({creature.age}/{creature.lifespan})"
                )
                self.world.remove_creature(creature)
                deaths += 1

        for row in self.world.cells:
            for cell in row:
                cell.terrain.regenerate()
                if cell.object is not None and cell.object.is_depleted():
                    cell.remove_object()

        return deaths
