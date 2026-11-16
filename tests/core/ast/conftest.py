"""Fixtures para tests del AST."""

from __future__ import annotations

from collections.abc import Callable

import pytest


class FakeContext:
    """Contexto mínimo para evaluar expresiones en tests."""

    def __init__(
        self,
        variables: dict[str, int | str] | None = None,
        perceptions: dict[str, int | str] | None = None,
        constants: dict[str, int] | None = None,
        functions: dict[str, Callable[..., int | str]] | None = None,
    ) -> None:
        self.variables = variables or {}
        self.perceptions = perceptions or {}
        self.constants = constants or {
            "NONE": -1,
            "GROUND": 0,
            "OBJECT": 1,
            "ALLY": 2,
            "ENEMY": 3,
        }
        self.functions = functions or {}

    def get_variable(self, name: str) -> int | str:
        if name not in self.variables:
            raise KeyError(name)
        return self.variables[name]

    def get_perception(self, name: str) -> int | str:
        if name not in self.perceptions:
            raise KeyError(name)
        return self.perceptions[name]

    def get_constant(self, name: str) -> int:
        return self.constants[name]

    def call_function(self, name: str, args: list[int | str]) -> int | str:
        return self.functions[name](*args)


@pytest.fixture
def ctx() -> FakeContext:
    return FakeContext()
