"""Tests del catálogo de funciones."""

from __future__ import annotations

import pytest

from iotl.core.catalogs import build_base_catalogs
from iotl.core.catalogs.functions import FunctionCatalog


class TestRegistration:
    def test_register_and_arity(self) -> None:
        cat = FunctionCatalog()
        cat.register("foo", arity=2)
        assert cat.arity("foo") == 2
        assert "foo" in cat

    def test_duplicate_raises(self) -> None:
        cat = FunctionCatalog()
        cat.register("foo", 1)
        with pytest.raises(ValueError, match="duplicada"):
            cat.register("foo", 2)

    def test_arity_missing_raises(self) -> None:
        cat = FunctionCatalog()
        with pytest.raises(KeyError):
            cat.arity("foo")

    def test_names(self) -> None:
        cat = FunctionCatalog()
        cat.register("a", 1)
        cat.register("b", 2)
        assert cat.names() == frozenset({"a", "b"})


class TestBaseFunctions:
    def test_see_and_name_present(self) -> None:
        catalogs = build_base_catalogs()
        assert "see" in catalogs.functions
        assert "name" in catalogs.functions

    def test_both_have_arity_2(self) -> None:
        catalogs = build_base_catalogs()
        assert catalogs.functions.arity("see") == 2
        assert catalogs.functions.arity("name") == 2
