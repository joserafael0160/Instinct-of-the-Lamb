"""Tests del Body."""

from __future__ import annotations

from iotl.core.ast.body import Body
from iotl.core.ast.instructions.control import Label
from iotl.core.ast.literals import Number


class TestBody:
    def test_empty_body(self) -> None:
        body = Body()
        assert len(body) == 0
        assert body.labels == {}

    def test_body_with_instructions(self) -> None:
        body = Body()
        body.instructions.append(Label(name="start", line=1, column=1))
        body.instructions.append(Number(value=42, line=2, column=1))  # type: ignore[arg-type]
        assert len(body) == 2

    def test_getitem(self) -> None:
        label = Label(name="start", line=1, column=1)
        body = Body(instructions=[label], labels={"start": 0})
        assert body[0] is label
        assert body.labels["start"] == 0
