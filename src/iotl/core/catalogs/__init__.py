"""Catálogos extensibles del lenguaje Instinct.

Los catálogos desacoplan el parser del vocabulario concreto. Añadir una
percepción, constante o función nueva es registrar una entrada, no tocar
el parser ni el AST.
"""

from __future__ import annotations

from dataclasses import dataclass

from iotl.core.catalogs.actions import ActionCatalog
from iotl.core.catalogs.constants import ConstantCatalog
from iotl.core.catalogs.functions import FunctionCatalog
from iotl.core.catalogs.perceptions import BASE_PERCEPTIONS, PerceptionCatalog


@dataclass
class Catalogs:
    """Bundle de todos los catálogos del lenguaje."""

    actions: ActionCatalog
    perceptions: PerceptionCatalog
    functions: FunctionCatalog
    constants: ConstantCatalog


def build_base_catalogs() -> Catalogs:
    """Construye los catálogos con SOLO la base del lenguaje (sección 2)."""
    constants = ConstantCatalog()
    constants.register("NONE", -1)
    constants.register("GROUND", 0)
    constants.register("OBJECT", 1)
    constants.register("ALLY", 2)
    constants.register("ENEMY", 3)

    perceptions = PerceptionCatalog()
    for name in BASE_PERCEPTIONS:
        perceptions.register(name)

    functions = FunctionCatalog()
    functions.register("see", arity=2)
    functions.register("name", arity=2)

    actions = ActionCatalog()  # se puebla en la Fase 5

    return Catalogs(
        actions=actions,
        perceptions=perceptions,
        functions=functions,
        constants=constants,
    )
