"""Fixtures para tests del mundo."""

from __future__ import annotations

from typing import Protocol

import pytest

from iotl.core.ast.species import Species
from iotl.core.catalogs import Catalogs, build_base_catalogs
from iotl.core.parser.program import ProgramParser
from iotl.core.world.entities import Terrain
from iotl.core.world.world import World


class MakeWorld(Protocol):
    def __call__(self, width: int = 10, height: int = 10) -> World: ...


class MakeSpecies(Protocol):
    def __call__(self, faction: str = "test", body: str = "wait(1)\n") -> Species: ...


@pytest.fixture
def catalogs() -> Catalogs:
    return build_base_catalogs()


@pytest.fixture
def grass() -> Terrain:
    return Terrain(x=0, y=0, name="Grass", char=".", resource_max=100, regen=2, reserve=100)


@pytest.fixture
def make_world(grass: Terrain) -> MakeWorld:
    def _make(width: int = 10, height: int = 10) -> World:
        return World(width=width, height=height, default_terrain=grass)

    return _make


@pytest.fixture
def make_species(catalogs: Catalogs) -> MakeSpecies:
    def _make(faction: str = "test", body: str = "wait(1)\n") -> Species:
        source = (
            f"creature Foo\nfaction {faction}\nhealth 10\nvision 3\nlifespan 100\nstart:\n{body}"
        )
        return ProgramParser(source, catalogs).parse()

    return _make
