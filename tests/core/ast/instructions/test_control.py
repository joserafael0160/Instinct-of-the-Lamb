"""Tests de Label, Goto, IfGoto."""

from __future__ import annotations

import pytest

from iotl.core.ast.instructions.control import Goto, IfGoto, Label
from iotl.core.ast.literals import Number
from tests.core.ast.instructions.conftest import FakeExecutionContext


class TestLabel:
    def test_execute_returns_none(self, ctx: FakeExecutionContext) -> None:
        assert Label(name="start", line=1, column=1).execute(ctx) is None


class TestGoto:
    def test_execute_returns_pc(self, ctx: FakeExecutionContext) -> None:
        ctx.labels["flee"] = 42
        assert Goto(target_name="flee", line=1, column=1).execute(ctx) == 42

    def test_unknown_label_raises(self, ctx: FakeExecutionContext) -> None:
        with pytest.raises(KeyError):
            Goto(target_name="missing", line=1, column=1).execute(ctx)


class TestIfGoto:
    def test_true_condition_jumps(self, ctx: FakeExecutionContext) -> None:
        ctx.labels["flee"] = 10
        instr = IfGoto(
            condition=Number(value=1, line=1, column=1),
            target_name="flee",
            line=1,
            column=1,
        )
        assert instr.execute(ctx) == 10

    def test_false_condition_does_not_jump(self, ctx: FakeExecutionContext) -> None:
        ctx.labels["flee"] = 10
        instr = IfGoto(
            condition=Number(value=0, line=1, column=1),
            target_name="flee",
            line=1,
            column=1,
        )
        assert instr.execute(ctx) is None

    def test_empty_text_is_falsy(self, ctx: FakeExecutionContext) -> None:
        from iotl.core.ast.literals import Text

        ctx.labels["flee"] = 10
        instr = IfGoto(
            condition=Text(value="", line=1, column=1),
            target_name="flee",
            line=1,
            column=1,
        )
        assert instr.execute(ctx) is None
