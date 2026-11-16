"""Tests del catálogo de constantes."""

from __future__ import annotations

import pytest

from iotl.core.catalogs.constants import ConstantCatalog


class TestRegistration:
    def test_register_and_get(self) -> None:
        cat = ConstantCatalog()
        cat.register("FOO", 42)
        assert cat.get("FOO") == 42

    def test_duplicate_raises(self) -> None:
        cat = ConstantCatalog()
        cat.register("FOO", 1)
        with pytest.raises(ValueError, match="duplicada"):
            cat.register("FOO", 2)

    def test_contains(self) -> None:
        cat = ConstantCatalog()
        cat.register("FOO", 1)
        assert "FOO" in cat
        assert "BAR" not in cat

    def test_get_missing_raises(self) -> None:
        cat = ConstantCatalog()
        with pytest.raises(KeyError):
            cat.get("FOO")

    def test_names(self) -> None:
        cat = ConstantCatalog()
        cat.register("A", 1)
        cat.register("B", 2)
        assert cat.names() == frozenset({"A", "B"})


class TestBaseConstants:
    def test_base_constants_present(self) -> None:
        from iotl.core.catalogs import build_base_catalogs

        catalogs = build_base_catalogs()
        expected = {
            "NONE": -1,
            "GROUND": 0,
            "OBJECT": 1,
            "ALLY": 2,
            "ENEMY": 3,
        }
        for name, value in expected.items():
            assert name in catalogs.constants
            assert catalogs.constants.get(name) == value
