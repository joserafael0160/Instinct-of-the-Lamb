"""Tests de percepciones (31 base) y funciones see(x, y) / name(x, y)."""

from __future__ import annotations

import pytest

from iotl.core.catalogs import Catalogs
from iotl.core.catalogs.perceptions import BASE_PERCEPTIONS
from iotl.core.errors import InstinctRuntimeError
from iotl.core.world.context import WorldExecutionContext
from iotl.core.world.entities import Terrain, WorldObject
from iotl.core.world.world import World
from tests.core.world.conftest import MakeSpecies, MakeWorld


class TestSelfAndWorldPerceptions:
    def test_all_31_base_perceptions_available(
        self, make_world: MakeWorld, make_species: MakeSpecies, catalogs: Catalogs
    ) -> None:
        world = make_world(width=8, height=6)
        sp = make_species(faction="shire")
        c = world.spawn_creature(sp, "shire", 2, 3, health=45)
        c.age = 12
        ctx = WorldExecutionContext(world, c, catalogs)

        for name in BASE_PERCEPTIONS:
            val = ctx.get_perception(name)
            assert isinstance(val, (int, str))

        assert ctx.get_perception("health") == 45
        assert ctx.get_perception("age") == 12
        assert ctx.get_perception("lifespan") == 100
        assert ctx.get_perception("vision") == 3
        assert ctx.get_perception("species") == "Foo"
        assert ctx.get_perception("faction") == "shire"
        assert ctx.get_perception("x") == 2
        assert ctx.get_perception("y") == 3
        assert ctx.get_perception("terrain_here") == "Grass"
        assert ctx.get_perception("reserve_here") == 100
        assert ctx.get_perception("width") == 8
        assert ctx.get_perception("height") == 6
        assert ctx.get_perception("tick") == 0

    def test_total_counts_exclude_self(
        self, make_world: MakeWorld, make_species: MakeSpecies, catalogs: Catalogs
    ) -> None:
        world = make_world(width=10, height=10)
        sp = make_species()
        me = world.spawn_creature(sp, "shire", 0, 0)
        world.spawn_creature(sp, "shire", 9, 9)  # aliado lejos
        world.spawn_creature(sp, "isengard", 8, 8)
        world.spawn_creature(sp, "isengard", 7, 7)

        ctx = WorldExecutionContext(world, me, catalogs)
        assert ctx.get_perception("total_creatures") == 3
        assert ctx.get_perception("total_allies") == 1
        assert ctx.get_perception("total_enemies") == 2

    def test_random_is_seeded_and_not_cached(
        self, grass: Terrain, make_species: MakeSpecies, catalogs: Catalogs
    ) -> None:
        sp = make_species()
        w1 = World(width=5, height=5, default_terrain=grass, seed=42)
        w2 = World(width=5, height=5, default_terrain=grass, seed=42)
        c1 = w1.spawn_creature(sp, "a", 2, 2)
        c2 = w2.spawn_creature(sp, "a", 2, 2)

        ctx1 = WorldExecutionContext(w1, c1, catalogs)
        ctx2 = WorldExecutionContext(w2, c2, catalogs)

        seq1 = [ctx1.get_perception("random") for _ in range(10)]
        seq2 = [ctx2.get_perception("random") for _ in range(10)]
        assert seq1 == seq2
        assert all(isinstance(v, int) and 0 <= v <= 99 for v in seq1)
        assert len(set(seq1)) > 1

    def test_snapshot_and_unknown_perception(
        self, make_world: MakeWorld, make_species: MakeSpecies, catalogs: Catalogs
    ) -> None:
        world = make_world(width=5, height=5)
        sp = make_species()
        c = world.spawn_creature(sp, "a", 1, 1)
        ctx = WorldExecutionContext(world, c, catalogs)
        snap = ctx.snapshot_perceptions()
        assert snap["health"] == 10
        with pytest.raises(KeyError):
            ctx.get_perception("does_not_exist")


class TestNearbyPerceptions:
    def test_none_visible(
        self, make_world: MakeWorld, make_species: MakeSpecies, catalogs: Catalogs
    ) -> None:
        world = make_world(width=10, height=10)
        sp = make_species()  # vision = 3
        me = world.spawn_creature(sp, "a", 0, 0)
        world.spawn_creature(sp, "b", 5, 5)  # dist = 5 > 3

        ctx = WorldExecutionContext(world, me, catalogs)
        assert ctx.get_perception("allies_near") == 0
        assert ctx.get_perception("enemies_near") == 0
        assert ctx.get_perception("objects_near") == 0
        assert ctx.get_perception("enemy_dist") == -1
        assert ctx.get_perception("enemy_dx") == 0
        assert ctx.get_perception("enemy_dy") == 0
        assert ctx.get_perception("ally_dist") == -1
        assert ctx.get_perception("object_dist") == -1

    def test_nearest_enemy_ally_object(
        self, make_world: MakeWorld, make_species: MakeSpecies, catalogs: Catalogs
    ) -> None:
        world = make_world(width=10, height=10)
        sp = make_species()  # vision = 3
        me = world.spawn_creature(sp, "a", 5, 5)
        world.spawn_creature(sp, "b", 7, 4)  # enemy dist=2, dx=1, dy=-1
        world.spawn_creature(sp, "b", 8, 8)  # enemy dist=3
        world.spawn_creature(sp, "a", 5, 3)  # ally dist=2, dx=0, dy=-1
        world.place_object(WorldObject(x=4, y=5, name="Rock", char="#", resource_max=100))

        ctx = WorldExecutionContext(world, me, catalogs)
        assert ctx.get_perception("enemies_near") == 2
        assert ctx.get_perception("allies_near") == 1
        assert ctx.get_perception("objects_near") == 1
        assert ctx.get_perception("enemy_dist") == 2
        assert ctx.get_perception("enemy_dx") == 1
        assert ctx.get_perception("enemy_dy") == -1
        assert ctx.get_perception("ally_dist") == 2
        assert ctx.get_perception("ally_dx") == 0
        assert ctx.get_perception("ally_dy") == -1
        assert ctx.get_perception("object_dist") == 1
        assert ctx.get_perception("object_dx") == -1
        assert ctx.get_perception("object_dy") == 0

    def test_tie_breaking_is_deterministic(
        self, make_world: MakeWorld, make_species: MakeSpecies, catalogs: Catalogs
    ) -> None:
        world = make_world(width=10, height=10)
        sp = make_species()
        me = world.spawn_creature(sp, "a", 5, 5)
        world.spawn_creature(sp, "b", 6, 5)
        world.spawn_creature(sp, "b", 4, 5)

        ctx1 = WorldExecutionContext(world, me, catalogs)
        ctx2 = WorldExecutionContext(world, me, catalogs)
        assert ctx1.get_perception("enemy_dx") == ctx2.get_perception("enemy_dx")
        assert ctx1.get_perception("enemy_dy") == ctx2.get_perception("enemy_dy")

    def test_roars_from_previous_tick_only(
        self, make_world: MakeWorld, make_species: MakeSpecies, catalogs: Catalogs
    ) -> None:
        world = make_world(width=10, height=10)
        sp = make_species()
        me = world.spawn_creature(sp, "a", 5, 5)
        world.record_roar(6, 5, "awooo")
        world.record_roar(9, 9, "far")

        ctx_now = WorldExecutionContext(world, me, catalogs)
        assert ctx_now.get_perception("roars_near") == 0
        assert ctx_now.get_perception("last_roar") == ""

        world.advance_roars()
        ctx_next = WorldExecutionContext(world, me, catalogs)
        assert ctx_next.get_perception("roars_near") == 1
        assert ctx_next.get_perception("last_roar") == "awooo"


class TestSeeAndName:
    def test_see_none_checked_before_out_of_bounds(
        self, make_world: MakeWorld, make_species: MakeSpecies, catalogs: Catalogs
    ) -> None:
        world = make_world(width=5, height=5)
        sp = make_species()  # vision = 3
        me = world.spawn_creature(sp, "a", 0, 0)
        ctx = WorldExecutionContext(world, me, catalogs)

        assert ctx.call_function("see", [-1, 0]) == 1  # dist=1 <= 3, fuera del mapa -> OBJECT
        assert ctx.call_function("see", [-4, 0]) == -1  # dist=4 > 3 -> NONE

    def test_see_all_cell_types(
        self, make_world: MakeWorld, make_species: MakeSpecies, catalogs: Catalogs
    ) -> None:
        world = make_world(width=6, height=6)
        sp = make_species()
        me = world.spawn_creature(sp, "a", 2, 2)
        world.spawn_creature(sp, "a", 3, 2)
        world.spawn_creature(sp, "b", 1, 2)
        world.place_object(WorldObject(x=2, y=3, name="Rock", char="#", resource_max=100))

        ctx = WorldExecutionContext(world, me, catalogs)
        assert ctx.call_function("see", [2, 2]) == 2  # propia casilla = ALLY
        assert ctx.call_function("see", [3, 2]) == 2  # ALLY
        assert ctx.call_function("see", [1, 2]) == 3  # ENEMY
        assert ctx.call_function("see", [2, 3]) == 1  # OBJECT
        assert ctx.call_function("see", [2, 1]) == 0  # GROUND

    def test_name_all_cases(
        self, make_world: MakeWorld, make_species: MakeSpecies, catalogs: Catalogs
    ) -> None:
        world = make_world(width=10, height=10)
        sp = make_species()  # vision = 3
        me = world.spawn_creature(sp, "a", 2, 2)
        world.spawn_creature(sp, "b", 1, 2)
        world.place_object(WorldObject(x=2, y=3, name="Rock", char="#", resource_max=100))

        ctx = WorldExecutionContext(world, me, catalogs)
        assert ctx.call_function("name", [1, 2]) == "Foo"
        assert ctx.call_function("name", [2, 3]) == "Rock"
        assert ctx.call_function("name", [2, 1]) == "Grass"
        assert ctx.call_function("name", [5, 5]) == "Grass"  # dist=3 <= 3, en mapa
        assert ctx.call_function("name", [6, 2]) == ""  # dist=4 > 3, dentro de mapa
        assert ctx.call_function("name", [-1, 2]) == ""  # dist=3 <= 3, fuera de mapa

    def test_see_name_errors(
        self, make_world: MakeWorld, make_species: MakeSpecies, catalogs: Catalogs
    ) -> None:
        world = make_world(width=5, height=5)
        sp = make_species()
        me = world.spawn_creature(sp, "a", 2, 2)
        ctx = WorldExecutionContext(world, me, catalogs)
        with pytest.raises(InstinctRuntimeError, match="enteras"):
            ctx.call_function("see", ["x", 0])
        with pytest.raises(InstinctRuntimeError, match="enteras"):
            ctx.call_function("name", [0, "y"])
        with pytest.raises(InstinctRuntimeError, match="2 argumentos"):
            ctx.call_function("see", [0])
        with pytest.raises(KeyError):
            ctx.call_function("unknown", [0, 0])


class TestWaitTypeValidation:
    def test_wait_with_text_raises_in_interpreter(
        self, make_world: MakeWorld, make_species: MakeSpecies, catalogs: Catalogs
    ) -> None:
        world = make_world(width=5, height=5)
        sp = make_species(body='wait("hola")\n')
        c = world.spawn_creature(sp, "a", 1, 1)
        ctx = WorldExecutionContext(world, c, catalogs)
        assert c.interpreter is not None
        with pytest.raises(InstinctRuntimeError, match="entero"):
            c.interpreter.take_turn(c.state, ctx)
