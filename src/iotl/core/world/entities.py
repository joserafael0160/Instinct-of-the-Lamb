"""Jerarquía de entidades del mundo: Terrain, WorldObject, Creature.

Reglas (sección 3.1 del enunciado):
- Terreno: siempre hay uno por celda. Tiene reserva que se regenera.
- Objeto: opcional, sobre el terreno. Tiene reserva que NO se regenera.
- Criatura: opcional, sobre el terreno (nunca junto con objeto). Tiene vida.

Cada entidad conoce su posición (x, y). La celda correspondiente la conoce
a ella. Son dos caras de la misma relación: World mantiene ambas en sync.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from iotl.core.ast.species import Species
from iotl.core.runtime.creature import CreatureState
from iotl.core.runtime.interpreter import Interpreter


@dataclass
class Entity:
    """Base de toda entidad posicionada en el mundo."""

    x: int
    y: int


@dataclass
class Terrain(Entity):
    """Terreno: siempre hay uno por celda. Regenera reserva.

    Atributos (sección 3.2):
    - name: nombre del terreno (Grass, Water, ...)
    - char: carácter para mapas ASCII
    - resource_max: reserva máxima
    - regen: reserva que recupera por tick
    - reserve: reserva actual (mutable)
    """

    name: str
    char: str
    resource_max: int
    regen: int
    reserve: int = 0

    def regenerate(self) -> None:
        """Recupera regen de reserva, sin pasar de resource_max."""
        self.reserve = min(self.resource_max, self.reserve + self.regen)


@dataclass
class WorldObject(Entity):
    """Objeto: opcional, encima del terreno. NO regenera.

    Cuando reserve llega a 0 o menos, desaparece del mundo.
    """

    name: str
    char: str
    resource_max: int
    reserve: int = 0

    def is_depleted(self) -> bool:
        return self.reserve <= 0


@dataclass
class Creature(Entity):
    """Criatura: opcional, encima del terreno. Tiene vida y edad.

    La especie (Species) es compartida por todas las criaturas de la misma
    raza. El estado (CreatureState) es individual: PC, variables, sleep.
    El intérprete también es compartido por la especie.
    """

    species: Species
    faction: str
    health: int
    age: int = 0
    state: CreatureState = field(default_factory=CreatureState)
    interpreter: Interpreter | None = None

    def __post_init__(self) -> None:
        if self.interpreter is None:
            self.interpreter = Interpreter(self.species)

    @property
    def vision(self) -> int:
        return self.species.header.vision

    @property
    def lifespan(self) -> int:
        return self.species.header.lifespan

    @property
    def name(self) -> str:
        return self.species.header.creature

    @property
    def is_alive(self) -> bool:
        return self.health > 0
