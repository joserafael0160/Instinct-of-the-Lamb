"""Tests del catálogo de percepciones."""

from __future__ import annotations

import pytest

from iotl.core.catalogs import build_base_catalogs
from iotl.core.catalogs.perceptions import BASE_PERCEPTIONS, PerceptionCatalog


class TestRegistration:
    def test_register_and_contains(self) -> None:
        cat = PerceptionCatalog()
        cat.register("foo")
        assert "foo" in cat
        assert "bar" not in cat

    def test_duplicate_raises(self) -> None:
        cat = PerceptionCatalog()
        cat.register("foo")
        with pytest.raises(ValueError, match="duplicada"):
            cat.register("foo")

    def test_names(self) -> None:
        cat = PerceptionCatalog()
        cat.register("a")
        cat.register("b")
        assert cat.names() == frozenset({"a", "b"})


class TestBasePerceptions:
    def test_base_perceptions_count(self) -> None:
        assert len(BASE_PERCEPTIONS) == 31

    def test_self_perceptions(self) -> None:
        for name in (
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
        ):
            assert name in BASE_PERCEPTIONS

    def test_world_perceptions(self) -> None:
        for name in (
            "width",
            "height",
            "tick",
            "total_creatures",
            "total_allies",
            "total_enemies",
            "random",
        ):
            assert name in BASE_PERCEPTIONS

    def test_nearby_perceptions(self) -> None:
        for name in (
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
        ):
            assert name in BASE_PERCEPTIONS

    def test_base_catalogs_have_all_perceptions(self) -> None:
        catalogs = build_base_catalogs()
        for name in BASE_PERCEPTIONS:
            assert name in catalogs.perceptions
