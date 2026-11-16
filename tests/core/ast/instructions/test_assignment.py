"""Tests de Assign."""

from __future__ import annotations

from iotl.core.ast.instructions.assignment import Assign
from iotl.core.ast.literals import Number, Text
from tests.core.ast.instructions.conftest import FakeExecutionContext


class TestAssign:
    def test_assign_int(self, ctx: FakeExecutionContext) -> None:
        Assign(
            name="x",
            expression=Number(value=42, line=1, column=1),
            line=1,
            column=1,
        ).execute(ctx)
        assert ctx.variables["x"] == 42

    def test_assign_text(self, ctx: FakeExecutionContext) -> None:
        Assign(
            name="msg",
            expression=Text(value="hello", line=1, column=1),
            line=1,
            column=1,
        ).execute(ctx)
        assert ctx.variables["msg"] == "hello"

    def test_assign_overwrites(self, ctx: FakeExecutionContext) -> None:
        ctx.variables["x"] = 1
        Assign(
            name="x",
            expression=Number(value=2, line=1, column=1),
            line=1,
            column=1,
        ).execute(ctx)
        assert ctx.variables["x"] == 2

    def test_returns_none(self, ctx: FakeExecutionContext) -> None:
        result = Assign(
            name="x",
            expression=Number(value=1, line=1, column=1),
            line=1,
            column=1,
        ).execute(ctx)
        assert result is None
