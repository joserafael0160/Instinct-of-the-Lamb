"""Celda del mundo: terreno + (objeto XOR criatura)."""

from __future__ import annotations

from iotl.core.world.entities import Creature, Terrain, WorldObject


class Cell:
    """Una casilla del mundo.

    Invariante: nunca hay objeto y criatura a la vez. El terreno siempre existe.
    """

    def __init__(self, terrain: Terrain) -> None:
        self.terrain = terrain
        self.object: WorldObject | None = None
        self.creature: Creature | None = None

    # --- Consultas ---

    def is_empty(self) -> bool:
        """True si solo hay terreno (sin objeto ni criatura)."""
        return self.object is None and self.creature is None

    def is_walkable(self) -> bool:
        """True si una criatura puede pisarla (solo terreno)."""
        return self.is_empty()

    def has_object(self) -> bool:
        return self.object is not None

    def has_creature(self) -> bool:
        return self.creature is not None

    # --- Mutaciones (mantener invariante) ---

    def place_object(self, obj: WorldObject) -> None:
        if self.object is not None:
            raise ValueError(f"Ya hay un objeto en ({self.object.x}, {self.object.y})")
        if self.creature is not None:
            raise ValueError(f"Hay una criatura en ({self.creature.x}, {self.creature.y})")
        self.object = obj

    def remove_object(self) -> WorldObject | None:
        obj = self.object
        self.object = None
        return obj

    def place_creature(self, creature: Creature) -> None:
        if self.creature is not None:
            raise ValueError(f"Ya hay una criatura en ({self.creature.x}, {self.creature.y})")
        if self.object is not None:
            raise ValueError(f"Hay un objeto en ({self.object.x}, {self.object.y})")
        self.creature = creature

    def remove_creature(self) -> Creature | None:
        creature = self.creature
        self.creature = None
        return creature
