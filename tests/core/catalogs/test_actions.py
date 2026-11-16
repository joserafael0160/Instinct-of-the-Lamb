"""Tests del catálogo de acciones."""

from __future__ import annotations

import pytest

from iotl.core.ast.instructions.actions import Action, Move, Say
from iotl.core.ast.literals import Number
from iotl.core.catalogs import build_base_catalogs
from iotl.core.catalogs.actions import ActionCatalog, register_base_actions


def _dummy_action(name: str, arity: int) -> type[Action]:
    """Crea una clase Action con NAME y ARITY dados, para tests."""

    class Dummy(Action):
        NAME = name
        ARITY = arity

    return Dummy


class TestRegistration:
    def test_register_and_arity(self) -> None:
        cat = ActionCatalog()
        cat.register(_dummy_action("move", 3))
        assert cat.arity("move") == 3
        assert "move" in cat

    def test_duplicate_raises(self) -> None:
        cat = ActionCatalog()
        cat.register(_dummy_action("move", 3))
        with pytest.raises(ValueError, match="duplicada"):
            cat.register(_dummy_action("move", 3))

    def test_arity_missing_raises(self) -> None:
        cat = ActionCatalog()
        with pytest.raises(KeyError):
            cat.arity("move")

    def test_names(self) -> None:
        cat = ActionCatalog()
        cat.register(_dummy_action("a", 0))
        cat.register(_dummy_action("b", 1))
        assert cat.names() == frozenset({"a", "b"})

    def test_empty_catalog(self) -> None:
        cat = ActionCatalog()
        assert cat.names() == frozenset()
        assert "move" not in cat

    def test_action_without_name_raises(self) -> None:
        cat = ActionCatalog()
        with pytest.raises(ValueError, match="sin NAME"):
            cat.register(_dummy_action("", 0))


class TestBaseActions:
    def test_register_base_actions(self) -> None:
        cat = ActionCatalog()
        register_base_actions(cat)
        expected = {
            "wait",
            "move",
            "attack",
            "consume",
            "reproduce",
            "roar",
            "say",
        }
        assert cat.names() == expected

    def test_arities(self) -> None:
        cat = ActionCatalog()
        register_base_actions(cat)
        assert cat.arity("wait") == 1
        assert cat.arity("move") == 3
        assert cat.arity("attack") == 3
        assert cat.arity("consume") == 4
        assert cat.arity("reproduce") == 3
        assert cat.arity("roar") == 1
        assert cat.arity("say") == 1

    def test_only_say_does_not_consume_turn(self) -> None:
        cat = ActionCatalog()
        register_base_actions(cat)
        assert cat.consumes_turn("say") is False
        for name in ("wait", "move", "attack", "consume", "reproduce", "roar"):
            assert cat.consumes_turn(name) is True

    def test_create_returns_correct_class(self) -> None:
        cat = ActionCatalog()
        register_base_actions(cat)
        instr = cat.create(
            name="move",
            args=(
                Number(value=1, line=1, column=1),
                Number(value=0, line=1, column=1),
                Number(value=2, line=1, column=1),
            ),
            line=1,
            column=1,
        )
        assert isinstance(instr, Move)

    def test_create_say(self) -> None:
        cat = ActionCatalog()
        register_base_actions(cat)
        instr = cat.create(
            name="say",
            args=(Number(value=1, line=1, column=1),),
            line=1,
            column=1,
        )
        assert isinstance(instr, Say)


class TestBuildBaseCatalogs:
    def test_all_base_actions_present(self) -> None:
        catalogs = build_base_catalogs()
        for name in ("wait", "move", "attack", "consume", "reproduce", "roar", "say"):
            assert name in catalogs.actions
