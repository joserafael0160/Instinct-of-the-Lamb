"""AST de una especie Instinct: cabecera + cuerpo."""

from __future__ import annotations

from dataclasses import dataclass, field

from iotl.core.ast.body import Body


@dataclass(frozen=True)
class Header:
    """Cabecera de una especie (las 5 claves obligatorias del enunciado)."""

    creature: str  # nombre de la especie
    faction: str  # nombre de la facción
    health: int  # vida inicial (> 0)
    vision: int  # radio de visión (>= 1)
    lifespan: int  # esperanza de vida (> 0)


@dataclass
class Species:
    """Una especie completa: cabecera + cuerpo."""

    header: Header
    body: Body = field(default_factory=Body)
