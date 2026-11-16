"""Tests de las apply_* del mundo."""

from __future__ import annotations

import pytest

from iotl.core.errors import InstinctRuntimeError
from iotl.core.world.actions import (
    apply_attack,
    apply_consume,
    apply_move,
    apply_reproduce,
    apply_roar,
    apply_say,
    apply_wait,
)
from iotl.core.world.entities import WorldObject
from tests.core.world.conftest import MakeSpecies, MakeWorld

# --- attack ---


class TestAttack:
    def test_attack_creature(self, make_world: MakeWorld, make_species: MakeSpecies) -> None:
        world = make_world(width=5, height=5)
        sp = make_species()
        attacker = world.spawn_creature(sp, "a", 0, 0)
        target = world.spawn_creature(sp, "b", 1, 0)
        apply_attack(world, attacker, 1, 0, 5, 1, 1)
        assert target.health == sp.header.health - 5

    def test_attack_kills_creature(self, make_world: MakeWorld, make_species: MakeSpecies) -> None:
        world = make_world(width=5, height=5)
        sp = make_species()
        attacker = world.spawn_creature(sp, "a", 0, 0)
        world.spawn_creature(sp, "b", 1, 0, health=3)
        apply_attack(world, attacker, 1, 0, 5, 1, 1)
        assert world.total_creatures() == 1
        cell = world.get_cell(1, 0)
        assert cell is not None
        assert cell.creature is None

    def test_attack_object(self, make_world: MakeWorld, make_species: MakeSpecies) -> None:
        world = make_world(width=5, height=5)
        sp = make_species()
        attacker = world.spawn_creature(sp, "a", 0, 0)
        obj = WorldObject(x=1, y=0, name="Rock", char="#", resource_max=50, reserve=50)
        world.place_object(obj)
        apply_attack(world, attacker, 1, 0, 20, 1, 1)
        assert obj.reserve == 30

    def test_attack_destroys_object(self, make_world: MakeWorld, make_species: MakeSpecies) -> None:
        world = make_world(width=5, height=5)
        sp = make_species()
        attacker = world.spawn_creature(sp, "a", 0, 0)
        obj = WorldObject(x=1, y=0, name="Rock", char="#", resource_max=50, reserve=5)
        world.place_object(obj)
        apply_attack(world, attacker, 1, 0, 10, 1, 1)
        cell = world.get_cell(1, 0)
        assert cell is not None
        assert cell.object is None

    def test_attack_terrain(self, make_world: MakeWorld, make_species: MakeSpecies) -> None:
        world = make_world(width=5, height=5)
        sp = make_species()
        attacker = world.spawn_creature(sp, "a", 0, 0)
        cell = world.get_cell(1, 0)
        assert cell is not None
        initial = cell.terrain.reserve
        apply_attack(world, attacker, 1, 0, 10, 1, 1)
        assert cell.terrain.reserve == initial - 10

    def test_attack_00_targets_own_terrain(
        self, make_world: MakeWorld, make_species: MakeSpecies
    ) -> None:
        world = make_world(width=5, height=5)
        sp = make_species()
        attacker = world.spawn_creature(sp, "a", 2, 2)
        cell = world.get_cell(2, 2)
        assert cell is not None
        initial = cell.terrain.reserve
        apply_attack(world, attacker, 0, 0, 10, 1, 1)
        assert cell.terrain.reserve == initial - 10
        assert attacker.health == sp.header.health

    def test_attack_out_of_bounds_silent(
        self, make_world: MakeWorld, make_species: MakeSpecies
    ) -> None:
        world = make_world(width=3, height=3)
        sp = make_species()
        attacker = world.spawn_creature(sp, "a", 0, 0)
        apply_attack(world, attacker, -1, 0, 10, 1, 1)

    def test_attack_invalid_direction(
        self, make_world: MakeWorld, make_species: MakeSpecies
    ) -> None:
        world = make_world(width=5, height=5)
        sp = make_species()
        attacker = world.spawn_creature(sp, "a", 2, 2)
        with pytest.raises(InstinctRuntimeError, match="dx y dy"):
            apply_attack(world, attacker, 2, 0, 10, 1, 1)

    def test_attack_text_damage(self, make_world: MakeWorld, make_species: MakeSpecies) -> None:
        world = make_world(width=5, height=5)
        sp = make_species()
        attacker = world.spawn_creature(sp, "a", 2, 2)
        with pytest.raises(InstinctRuntimeError, match="entero"):
            apply_attack(world, attacker, 1, 0, "hola", 1, 1)


# --- consume ---


class TestConsume:
    def test_consume_heals_actor(self, make_world: MakeWorld, make_species: MakeSpecies) -> None:
        world = make_world(width=5, height=5)
        sp = make_species()
        actor = world.spawn_creature(sp, "a", 0, 0, health=5)
        apply_consume(world, actor, 1, 0, 10, 7, 1, 1)
        assert actor.health == 12

    def test_consume_00_heals_actor(self, make_world: MakeWorld, make_species: MakeSpecies) -> None:
        world = make_world(width=5, height=5)
        sp = make_species()
        actor = world.spawn_creature(sp, "a", 2, 2, health=3)
        cell = world.get_cell(2, 2)
        assert cell is not None
        initial = cell.terrain.reserve
        apply_consume(world, actor, 0, 0, 5, 10, 1, 1)
        assert actor.health == 13
        assert cell.terrain.reserve == initial - 5


# --- move ---


class TestMove:
    def test_move_one_step(self, make_world: MakeWorld, make_species: MakeSpecies) -> None:
        world = make_world(width=5, height=5)
        sp = make_species()
        actor = world.spawn_creature(sp, "a", 0, 0)
        apply_move(world, actor, 1, 0, 1, 1, 1)
        assert (actor.x, actor.y) == (1, 0)
        src = world.get_cell(0, 0)
        dst = world.get_cell(1, 0)
        assert src is not None
        assert dst is not None
        assert src.creature is None
        assert dst.creature is actor

    def test_move_multiple_steps(self, make_world: MakeWorld, make_species: MakeSpecies) -> None:
        world = make_world(width=5, height=5)
        sp = make_species()
        actor = world.spawn_creature(sp, "a", 0, 0)
        apply_move(world, actor, 1, 0, 3, 1, 1)
        assert (actor.x, actor.y) == (3, 0)

    def test_move_stops_at_obstacle(self, make_world: MakeWorld, make_species: MakeSpecies) -> None:
        world = make_world(width=5, height=5)
        sp = make_species()
        actor = world.spawn_creature(sp, "a", 0, 0)
        obj = WorldObject(x=2, y=0, name="R", char="#", resource_max=50, reserve=50)
        world.place_object(obj)
        apply_move(world, actor, 1, 0, 4, 1, 1)
        assert (actor.x, actor.y) == (1, 0)

    def test_move_stops_at_bounds(self, make_world: MakeWorld, make_species: MakeSpecies) -> None:
        world = make_world(width=5, height=5)
        sp = make_species()
        actor = world.spawn_creature(sp, "a", 4, 4)
        apply_move(world, actor, 1, 0, 3, 1, 1)
        assert (actor.x, actor.y) == (4, 4)

    def test_move_diagonal(self, make_world: MakeWorld, make_species: MakeSpecies) -> None:
        world = make_world(width=5, height=5)
        sp = make_species()
        actor = world.spawn_creature(sp, "a", 0, 0)
        apply_move(world, actor, 1, 1, 2, 1, 1)
        assert (actor.x, actor.y) == (2, 2)

    def test_move_00_no_op(self, make_world: MakeWorld, make_species: MakeSpecies) -> None:
        world = make_world(width=5, height=5)
        sp = make_species()
        actor = world.spawn_creature(sp, "a", 2, 2)
        apply_move(world, actor, 0, 0, 5, 1, 1)
        assert (actor.x, actor.y) == (2, 2)


# --- reproduce ---


class TestReproduce:
    def test_reproduce_creates_child(
        self, make_world: MakeWorld, make_species: MakeSpecies
    ) -> None:
        world = make_world(width=5, height=5)
        sp = make_species()
        mother = world.spawn_creature(sp, "a", 2, 2, health=50)
        apply_reproduce(world, mother, 0, 1, 20, 1, 1)
        assert mother.health == 30
        cell = world.get_cell(2, 3)
        assert cell is not None
        child = cell.creature
        assert child is not None
        assert child.health == 20
        assert child.age == 0
        assert child.faction == "a"
        assert child.state.variables == {}

    def test_reproduce_fails_low_health(
        self, make_world: MakeWorld, make_species: MakeSpecies
    ) -> None:
        world = make_world(width=5, height=5)
        sp = make_species()
        mother = world.spawn_creature(sp, "a", 2, 2, health=10)
        apply_reproduce(world, mother, 0, 1, 20, 1, 1)
        assert world.total_creatures() == 1

    def test_reproduce_fails_occupied(
        self, make_world: MakeWorld, make_species: MakeSpecies
    ) -> None:
        world = make_world(width=5, height=5)
        sp = make_species()
        mother = world.spawn_creature(sp, "a", 2, 2, health=50)
        other = WorldObject(x=2, y=3, name="R", char="#", resource_max=10, reserve=10)
        world.place_object(other)
        apply_reproduce(world, mother, 0, 1, 20, 1, 1)
        assert mother.health == 50

    def test_reproduce_out_of_bounds(
        self, make_world: MakeWorld, make_species: MakeSpecies
    ) -> None:
        world = make_world(width=3, height=3)
        sp = make_species()
        mother = world.spawn_creature(sp, "a", 0, 0, health=50)
        apply_reproduce(world, mother, -1, 0, 20, 1, 1)
        assert mother.health == 50


# --- roar / say / wait ---


class TestLogActions:
    def test_roar_logs(self, make_world: MakeWorld, make_species: MakeSpecies) -> None:
        world = make_world()
        sp = make_species()
        actor = world.spawn_creature(sp, "a", 0, 0)
        apply_roar(world, actor, "hello", 1, 1)
        assert any("rugió" in line for line in world.log)

    def test_say_logs(self, make_world: MakeWorld, make_species: MakeSpecies) -> None:
        world = make_world()
        sp = make_species()
        actor = world.spawn_creature(sp, "a", 0, 0)
        apply_say(world, actor, "hi", 1, 1)
        assert any("dijo" in line for line in world.log)

    def test_wait_no_op(self, make_world: MakeWorld, make_species: MakeSpecies) -> None:
        world = make_world()
        sp = make_species()
        actor = world.spawn_creature(sp, "a", 0, 0)
        apply_wait(world, actor, 3, 1, 1)
