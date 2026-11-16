"""Catálogo de percepciones del lenguaje Instinct."""

from __future__ import annotations

BASE_PERCEPTIONS: frozenset[str] = frozenset(
    {
        # Sobre sí misma (sección 2.6)
        "health",
        "age",
        "lifespan",
        "vision",
        "species",
        "faction",
        "x",
        "y",
        "terrain_here",
        "reserve_here",
        # Sobre el mundo
        "width",
        "height",
        "tick",
        "total_creatures",
        "total_allies",
        "total_enemies",
        "random",
        # Sobre lo cercano
        "allies_near",
        "enemies_near",
        "objects_near",
        "enemy_dist",
        "enemy_dx",
        "enemy_dy",
        "ally_dist",
        "ally_dx",
        "ally_dy",
        "object_dist",
        "object_dx",
        "object_dy",
        "roars_near",
        "last_roar",
    }
)
"""Percepciones de la base del lenguaje. 31 en total."""


class PerceptionCatalog:
    """Registro de percepciones. Solo almacena nombres; el contexto las calcula."""

    def __init__(self) -> None:
        self._names: set[str] = set()

    def register(self, name: str) -> None:
        if name in self._names:
            raise ValueError(f"Percepción duplicada: {name}")
        self._names.add(name)

    def __contains__(self, name: str) -> bool:
        return name in self._names

    def names(self) -> frozenset[str]:
        return frozenset(self._names)
