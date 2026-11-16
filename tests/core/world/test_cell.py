"""Tests de la Cell."""

from __future__ import annotations

import pytest

from iotl.core.world.cell import Cell
from iotl.core.world.entities import Creature, Terrain, WorldObject
from tests.core.world.conftest import MakeSpecies


@pytest.fixture
def terrain() -> Terrain:
    return Terrain(x=0, y=0, name="Grass", char=".", resource_max=100, regen=2, reserve=100)


@pytest.fixture
def rock() -> WorldObject:
    return WorldObject(x=0, y=0, name="Rock", char="#", resource_max=100, reserve=50)


@pytest.fixture
def creature(make_species: MakeSpecies) -> Creature:
    species = make_species()
    return Creature(x=0, y=0, species=species, faction="test", health=10)


class TestEmpty:
    def test_new_cell_is_empty(self, terrain: Terrain) -> None:
        cell = Cell(terrain)
        assert cell.is_empty()
        assert cell.is_walkable()

    def test_cell_with_object_not_empty(self, terrain: Terrain, rock: WorldObject) -> None:
        cell = Cell(terrain)
        cell.place_object(rock)
        assert not cell.is_empty()
        assert not cell.is_walkable()
        assert cell.has_object()

    def test_cell_with_creature_not_empty(self, terrain: Terrain, creature: Creature) -> None:
        cell = Cell(terrain)
        cell.place_creature(creature)
        assert not cell.is_empty()
        assert not cell.is_walkable()
        assert cell.has_creature()


class TestInvariants:
    def test_cannot_place_object_on_creature(
        self, terrain: Terrain, rock: WorldObject, creature: Creature
    ) -> None:
        cell = Cell(terrain)
        cell.place_creature(creature)
        with pytest.raises(ValueError, match="criatura"):
            cell.place_object(rock)

    def test_cannot_place_creature_on_object(
        self, terrain: Terrain, rock: WorldObject, creature: Creature
    ) -> None:
        cell = Cell(terrain)
        cell.place_object(rock)
        with pytest.raises(ValueError, match="objeto"):
            cell.place_creature(creature)

    def test_cannot_place_two_objects(self, terrain: Terrain, rock: WorldObject) -> None:
        cell = Cell(terrain)
        cell.place_object(rock)
        other = WorldObject(x=0, y=0, name="Rock2", char="%", resource_max=50, reserve=50)
        with pytest.raises(ValueError, match="objeto"):
            cell.place_object(other)

    def test_cannot_place_two_creatures(self, terrain: Terrain, creature: Creature) -> None:
        cell = Cell(terrain)
        cell.place_creature(creature)
        with pytest.raises(ValueError, match="criatura"):
            cell.place_creature(creature)


class TestRemoval:
    def test_remove_object(self, terrain: Terrain, rock: WorldObject) -> None:
        cell = Cell(terrain)
        cell.place_object(rock)
        removed = cell.remove_object()
        assert removed is rock
        assert cell.object is None
        assert cell.is_empty()

    def test_remove_creature(self, terrain: Terrain, creature: Creature) -> None:
        cell = Cell(terrain)
        cell.place_creature(creature)
        removed = cell.remove_creature()
        assert removed is creature
        assert cell.creature is None
        assert cell.is_empty()

    def test_remove_object_when_empty(self, terrain: Terrain) -> None:
        cell = Cell(terrain)
        assert cell.remove_object() is None

    def test_remove_creature_when_empty(self, terrain: Terrain) -> None:
        cell = Cell(terrain)
        assert cell.remove_creature() is None
