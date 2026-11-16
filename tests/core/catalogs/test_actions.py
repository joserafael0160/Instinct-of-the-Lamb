"""Tests del catálogo de acciones."""

from __future__ import annotations

import pytest

from iotl.core.catalogs.actions import ActionCatalog


class TestRegistration:
    def test_register_and_arity(self) -> None:
        cat = ActionCatalog()
        cat.register("move", arity=3)
        assert cat.arity("move") == 3
        assert "move" in cat

    def test_duplicate_raises(self) -> None:
        cat = ActionCatalog()
        cat.register("move", 3)
        with pytest.raises(ValueError, match="duplicada"):
            cat.register("move", 3)

    def test_arity_missing_raises(self) -> None:
        cat = ActionCatalog()
        with pytest.raises(KeyError):
            cat.arity("move")

    def test_names(self) -> None:
        cat = ActionCatalog()
        cat.register("a", 0)
        cat.register("b", 1)
        assert cat.names() == frozenset({"a", "b"})

    def test_empty_catalog(self) -> None:
        cat = ActionCatalog()
        assert cat.names() == frozenset()
        assert "move" not in cat
