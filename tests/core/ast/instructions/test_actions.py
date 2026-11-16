"""Tests de las 7 acciones base."""

from __future__ import annotations

import pytest

from iotl.core.ast.base import Expression
from iotl.core.ast.instructions.actions import (
    Action,
    Attack,
    Consume,
    Move,
    Reproduce,
    Roar,
    Say,
    Wait,
)
from iotl.core.ast.literals import Number, Text
from iotl.core.catalogs import build_base_catalogs
from tests.core.ast.instructions.conftest import FakeExecutionContext


def num(v: int) -> Number:
    return Number(value=v, line=1, column=1)


def txt(s: str) -> Text:
    return Text(value=s, line=1, column=1)


class TestExecute:
    @pytest.mark.parametrize(
        "action_class,args,expected_name",
        [
            (Wait, (num(5),), "wait"),
            (Move, (num(1), num(0), num(3)), "move"),
            (Attack, (num(1), num(0), num(15)), "attack"),
            (Consume, (num(1), num(0), num(10), num(10)), "consume"),
            (Reproduce, (num(0), num(1), num(20)), "reproduce"),
            (Roar, (txt("hello"),), "roar"),
            (Say, (txt("hello"),), "say"),
        ],
    )
    def test_action_records_call(
        self,
        ctx: FakeExecutionContext,
        action_class: type[Action],
        args: tuple[Expression, ...],
        expected_name: str,
    ) -> None:
        instr = action_class(args=args, line=1, column=1)
        result = instr.execute(ctx)
        assert result is None
        assert len(ctx.action_calls) == 1
        name, recorded_args = ctx.action_calls[0]
        assert name == expected_name
        assert len(recorded_args) == len(args)


class TestMetadata:
    def test_action_names(self) -> None:
        assert Wait.NAME == "wait"
        assert Move.NAME == "move"
        assert Attack.NAME == "attack"
        assert Consume.NAME == "consume"
        assert Reproduce.NAME == "reproduce"
        assert Roar.NAME == "roar"
        assert Say.NAME == "say"

    def test_arities(self) -> None:
        assert Wait.ARITY == 1
        assert Move.ARITY == 3
        assert Attack.ARITY == 3
        assert Consume.ARITY == 4
        assert Reproduce.ARITY == 3
        assert Roar.ARITY == 1
        assert Say.ARITY == 1

    def test_only_say_does_not_consume_turn(self) -> None:
        for cls in (Wait, Move, Attack, Consume, Reproduce, Roar):
            assert cls.CONSUMES_TURN is True, cls.__name__
        assert Say.CONSUMES_TURN is False


class TestCatalogIntegration:
    def test_all_base_actions_registered(self) -> None:
        catalogs = build_base_catalogs()
        for name in ("wait", "move", "attack", "consume", "reproduce", "roar", "say"):
            assert name in catalogs.actions

    def test_arities_in_catalog(self) -> None:
        catalogs = build_base_catalogs()
        assert catalogs.actions.arity("wait") == 1
        assert catalogs.actions.arity("move") == 3
        assert catalogs.actions.arity("consume") == 4
        assert catalogs.actions.consumes_turn("say") is False
        assert catalogs.actions.consumes_turn("move") is True

    def test_create_returns_correct_class(self) -> None:
        catalogs = build_base_catalogs()
        instr = catalogs.actions.create(
            name="move", args=(num(1), num(0), num(2)), line=1, column=1
        )
        assert isinstance(instr, Move)
