"""Tests de las entidades del mundo."""

from __future__ import annotations

from iotl.core.world.entities import Terrain, WorldObject


class TestTerrain:
    def test_regenerate(self) -> None:
        t = Terrain(x=0, y=0, name="G", char=".", resource_max=100, regen=2, reserve=50)
        t.regenerate()
        assert t.reserve == 52

    def test_regenerate_caps_at_max(self) -> None:
        t = Terrain(x=0, y=0, name="G", char=".", resource_max=100, regen=10, reserve=95)
        t.regenerate()
        assert t.reserve == 100

    def test_regenerate_full_stays(self) -> None:
        t = Terrain(x=0, y=0, name="G", char=".", resource_max=100, regen=5, reserve=100)
        t.regenerate()
        assert t.reserve == 100


class TestWorldObject:
    def test_is_depleted(self) -> None:
        obj = WorldObject(x=0, y=0, name="Rock", char="#", resource_max=100, reserve=0)
        assert obj.is_depleted()

    def test_is_not_depleted(self) -> None:
        obj = WorldObject(x=0, y=0, name="Rock", char="#", resource_max=100, reserve=50)
        assert not obj.is_depleted()

    def test_negative_reserve_is_depleted(self) -> None:
        obj = WorldObject(x=0, y=0, name="Rock", char="#", resource_max=100, reserve=-5)
        assert obj.is_depleted()
