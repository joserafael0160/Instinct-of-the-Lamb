"""Fake ExecutionContext para tests de instrucciones."""

from __future__ import annotations

from collections.abc import Callable

import pytest


class FakeExecutionContext:
    """Contexto de ejecución falso: registra llamadas y devuelve valores fijos."""

    def __init__(
        self,
        variables: dict[str, int | str] | None = None,
        perceptions: dict[str, int | str] | None = None,
        labels: dict[str, int] | None = None,
        functions: dict[str, Callable[..., int | str]] | None = None,
    ) -> None:
        self.variables = variables or {}
        self.perceptions = perceptions or {}
        self.constants = {
            "NONE": -1,
            "GROUND": 0,
            "OBJECT": 1,
            "ALLY": 2,
            "ENEMY": 3,
        }
        self.labels = labels or {}
        self.functions = functions or {}
        self.action_calls: list[tuple[str, tuple[int | str, ...]]] = []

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

    def set_variable(self, name: str, value: int | str) -> None:
        self.variables[name] = value

    def execute_action(
        self,
        name: str,
        args: tuple[int | str, ...],
        line: int,
        column: int,
    ) -> None:
        self.action_calls.append((name, args))

    def resolve_label(self, name: str) -> int:
        return self.labels[name]


@pytest.fixture
def ctx() -> FakeExecutionContext:
    return FakeExecutionContext()
