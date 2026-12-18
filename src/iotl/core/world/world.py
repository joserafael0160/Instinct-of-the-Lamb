"""Grilla 2D del mundo."""

from __future__ import annotations

import random
from collections.abc import Iterator
from dataclasses import dataclass

from iotl.core.ast.species import Species
from iotl.core.world.cell import Cell
from iotl.core.world.entities import Creature, Terrain, WorldObject


@dataclass(frozen=True, slots=True)
class RoarEvent:
    """Rugido emitido por una criatura durante un tick."""

    x: int
    y: int
    text: str


class World:
    """Mundo simulado: grilla de celdas + estado global."""

    def __init__(
        self,
        width: int,
        height: int,
        default_terrain: Terrain,
        seed: int | None = None,
    ) -> None:
        if width <= 0 or height <= 0:
            raise ValueError(f"Dimensiones inválidas: {width}x{height}")
        self.width = width
        self.height = height
        self.seed = seed
        self.rng = random.Random(seed)
        self.cells: list[list[Cell]] = [
            [Cell(_clone_terrain(default_terrain, x, y)) for x in range(width)]
            for y in range(height)
        ]
        self.tick = 0
        self.log: list[str] = []
        self.current_roars: list[RoarEvent] = []
        self.previous_roars: list[RoarEvent] = []

    # --- Acceso a celdas ---

    def in_bounds(self, x: int, y: int) -> bool:
        return 0 <= x < self.width and 0 <= y < self.height

    def get_cell(self, x: int, y: int) -> Cell | None:
        if not self.in_bounds(x, y):
            return None
        return self.cells[y][x]

    # --- Colocación ---

    def place_creature(self, creature: Creature) -> None:
        cell = self.get_cell(creature.x, creature.y)
        if cell is None:
            raise ValueError(f"Fuera del mapa: ({creature.x}, {creature.y})")
        cell.place_creature(creature)

    def place_object(self, obj: WorldObject) -> None:
        cell = self.get_cell(obj.x, obj.y)
        if cell is None:
            raise ValueError(f"Fuera del mapa: ({obj.x}, {obj.y})")
        cell.place_object(obj)

    def remove_creature(self, creature: Creature) -> None:
        cell = self.get_cell(creature.x, creature.y)
        if cell is not None and cell.creature is creature:
            cell.remove_creature()

    def spawn_creature(
        self,
        species: Species,
        faction: str,
        x: int,
        y: int,
        health: int | None = None,
    ) -> Creature:
        """Crea una criatura nueva (sin variables) en (x, y)."""
        if health is None:
            health = species.header.health
        creature = Creature(
            x=x,
            y=y,
            species=species,
            faction=faction,
            health=health,
            age=0,
        )
        creature.interpreter.reset(creature.state)  # type: ignore[union-attr]
        self.place_creature(creature)
        return creature

    # --- Iteración ---

    def creatures(self) -> Iterator[Creature]:
        for row in self.cells:
            for cell in row:
                if cell.creature is not None:
                    yield cell.creature

    def creatures_list(self) -> list[Creature]:
        return list(self.creatures())

    def total_creatures(self) -> int:
        return sum(1 for _ in self.creatures())

    # --- Rugidos ---

    def record_roar(self, x: int, y: int, text: str) -> None:
        """Registra un rugido del tick actual (legible en el tick siguiente)."""
        self.current_roars.append(RoarEvent(x=x, y=y, text=text))

    def advance_roars(self) -> None:
        """Pasa los rugidos del tick actual a previous_roars y limpia el buffer."""
        self.previous_roars = self.current_roars
        self.current_roars = []

    # --- Log ---

    def add_log(self, message: str) -> None:
        self.log.append(f"[Tick {self.tick}] {message}")


def _clone_terrain(template: Terrain, x: int, y: int) -> Terrain:
    """Crea una copia del terreno en la posición (x, y) con reserva llena."""
    return Terrain(
        x=x,
        y=y,
        name=template.name,
        char=template.char,
        resource_max=template.resource_max,
        regen=template.regen,
        reserve=template.resource_max,
    )
