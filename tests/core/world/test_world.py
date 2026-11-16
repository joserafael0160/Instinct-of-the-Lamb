"""Tests de la World."""

from __future__ import annotations

import pytest

from iotl.core.world.entities import Terrain
from iotl.core.world.world import World
from tests.core.world.conftest import MakeSpecies, MakeWorld


class TestConstruction:
    def test_dimensions(self, make_world: MakeWorld) -> None:
        world = make_world(width=5, height=3)
        assert world.width == 5
        assert world.height == 3
        assert len(world.cells) == 3
        assert len(world.cells[0]) == 5

    def test_invalid_dimensions(self, grass: Terrain) -> None:
        with pytest.raises(ValueError):
            World(width=0, height=10, default_terrain=grass)
        with pytest.raises(ValueError):
            World(width=10, height=-1, default_terrain=grass)

    def test_initial_terrain_full(self, make_world: MakeWorld, grass: Terrain) -> None:
        world = make_world(width=3, height=3)
        for y in range(3):
            for x in range(3):
                cell = world.get_cell(x, y)
                assert cell is not None
                assert cell.terrain.name == "Grass"
                assert cell.terrain.reserve == grass.resource_max


class TestBounds:
    def test_in_bounds(self, make_world: MakeWorld) -> None:
        world = make_world(width=5, height=5)
        assert world.in_bounds(0, 0)
        assert world.in_bounds(4, 4)
        assert not world.in_bounds(-1, 0)
        assert not world.in_bounds(0, -1)
        assert not world.in_bounds(5, 0)
        assert not world.in_bounds(0, 5)

    def test_get_cell_out_of_bounds_returns_none(self, make_world: MakeWorld) -> None:
        world = make_world(width=5, height=5)
        assert world.get_cell(-1, 0) is None
        assert world.get_cell(10, 10) is None


class TestSpawning:
    def test_spawn_creature(self, make_world: MakeWorld, make_species: MakeSpecies) -> None:
        world = make_world(width=5, height=5)
        species = make_species()
        creature = world.spawn_creature(species=species, faction="test", x=2, y=3)
        assert creature.x == 2
        assert creature.y == 3
        assert creature.health == species.header.health
        assert creature.age == 0
        cell = world.get_cell(2, 3)
        assert cell is not None
        assert cell.creature is creature

    def test_spawn_outside_map(self, make_world: MakeWorld, make_species: MakeSpecies) -> None:
        world = make_world(width=5, height=5)
        species = make_species()
        with pytest.raises(ValueError, match="Fuera"):
            world.spawn_creature(species=species, faction="test", x=10, y=10)

    def test_spawn_with_custom_health(
        self, make_world: MakeWorld, make_species: MakeSpecies
    ) -> None:
        world = make_world(width=5, height=5)
        species = make_species()
        creature = world.spawn_creature(species=species, faction="test", x=0, y=0, health=3)
        assert creature.health == 3


class TestIteration:
    def test_creatures_empty(self, make_world: MakeWorld) -> None:
        world = make_world(width=5, height=5)
        assert world.total_creatures() == 0
        assert list(world.creatures()) == []

    def test_creatures_count(self, make_world: MakeWorld, make_species: MakeSpecies) -> None:
        world = make_world(width=5, height=5)
        species = make_species()
        world.spawn_creature(species, "test", 0, 0)
        world.spawn_creature(species, "test", 1, 1)
        world.spawn_creature(species, "test", 2, 2)
        assert world.total_creatures() == 3

    def test_remove_creature(self, make_world: MakeWorld, make_species: MakeSpecies) -> None:
        world = make_world(width=5, height=5)
        species = make_species()
        creature = world.spawn_creature(species, "test", 0, 0)
        assert world.total_creatures() == 1
        world.remove_creature(creature)
        assert world.total_creatures() == 0


class TestLog:
    def test_add_log(self, make_world: MakeWorld) -> None:
        world = make_world()
        world.tick = 5
        world.add_log("hello")
        assert "[Tick 5] hello" in world.log
