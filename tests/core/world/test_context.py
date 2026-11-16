"""Tests del WorldExecutionContext."""

from __future__ import annotations

import pytest

from iotl.core.catalogs import Catalogs
from iotl.core.errors import InstinctRuntimeError
from iotl.core.world.context import WorldExecutionContext
from tests.core.world.conftest import MakeSpecies, MakeWorld


class TestVariables:
    def test_get_set_variable(
        self, make_world: MakeWorld, make_species: MakeSpecies, catalogs: Catalogs
    ) -> None:
        world = make_world()
        sp = make_species()
        c = world.spawn_creature(sp, "a", 0, 0)
        ctx = WorldExecutionContext(world, c, catalogs)
        ctx.set_variable("x", 42)
        assert ctx.get_variable("x") == 42
        assert c.state.variables["x"] == 42

    def test_get_undefined_raises(
        self, make_world: MakeWorld, make_species: MakeSpecies, catalogs: Catalogs
    ) -> None:
        world = make_world()
        sp = make_species()
        c = world.spawn_creature(sp, "a", 0, 0)
        ctx = WorldExecutionContext(world, c, catalogs)
        with pytest.raises(KeyError):
            ctx.get_variable("missing")


class TestConstants:
    def test_get_constant(
        self, make_world: MakeWorld, make_species: MakeSpecies, catalogs: Catalogs
    ) -> None:
        world = make_world()
        sp = make_species()
        c = world.spawn_creature(sp, "a", 0, 0)
        ctx = WorldExecutionContext(world, c, catalogs)
        assert ctx.get_constant("NONE") == -1
        assert ctx.get_constant("ENEMY") == 3


class TestExecuteAction:
    def test_dispatch_attack(
        self, make_world: MakeWorld, make_species: MakeSpecies, catalogs: Catalogs
    ) -> None:
        world = make_world()
        sp = make_species()
        a = world.spawn_creature(sp, "x", 0, 0)
        b = world.spawn_creature(sp, "y", 1, 0)
        ctx = WorldExecutionContext(world, a, catalogs)
        ctx.execute_action("attack", (1, 0, 5), 1, 1)
        assert b.health == sp.header.health - 5

    def test_dispatch_move(
        self, make_world: MakeWorld, make_species: MakeSpecies, catalogs: Catalogs
    ) -> None:
        world = make_world()
        sp = make_species()
        a = world.spawn_creature(sp, "x", 0, 0)
        ctx = WorldExecutionContext(world, a, catalogs)
        ctx.execute_action("move", (1, 0, 2), 1, 1)
        assert (a.x, a.y) == (2, 0)

    def test_dispatch_unknown_raises(
        self, make_world: MakeWorld, make_species: MakeSpecies, catalogs: Catalogs
    ) -> None:
        world = make_world()
        sp = make_species()
        a = world.spawn_creature(sp, "x", 0, 0)
        ctx = WorldExecutionContext(world, a, catalogs)
        with pytest.raises(InstinctRuntimeError, match="desconocida"):
            ctx.execute_action("fake", (), 1, 1)


class TestResolveLabel:
    def test_resolve(
        self, make_world: MakeWorld, make_species: MakeSpecies, catalogs: Catalogs
    ) -> None:
        world = make_world()
        sp = make_species(body="goto next\nnext:\nwait(1)\n")
        c = world.spawn_creature(sp, "a", 0, 0)
        ctx = WorldExecutionContext(world, c, catalogs)
        assert ctx.resolve_label("start") == 0
        assert ctx.resolve_label("next") > 0
