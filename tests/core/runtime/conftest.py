"""Fixtures para tests del runtime."""

from __future__ import annotations

from collections.abc import Callable

import pytest

from iotl.core.ast.species import Species
from iotl.core.catalogs import Catalogs, build_base_catalogs
from iotl.core.parser.program import ProgramParser
from iotl.core.runtime.creature import CreatureState
from iotl.core.runtime.interpreter import Interpreter


class RuntimeFakeContext:
    """ExecutionContext que escribe variables en el CreatureState real.

    A diferencia del FakeExecutionContext de AST, este está atado a un
    CreatureState, así podemos verificar que 'set_variable' actualiza el
    estado de la criatura igual que en producción.
    """

    def __init__(self, creature: CreatureState, labels: dict[str, int]) -> None:
        self.creature = creature
        self.labels = labels
        self.constants = {
            "NONE": -1,
            "GROUND": 0,
            "OBJECT": 1,
            "ALLY": 2,
            "ENEMY": 3,
        }
        self.perceptions: dict[str, int | str] = {}
        self.functions: dict[str, Callable[..., int | str]] = {}
        self.action_calls: list[tuple[str, tuple[int | str, ...]]] = []

    def get_variable(self, name: str) -> int | str:
        if name not in self.creature.variables:
            raise KeyError(name)
        return self.creature.variables[name]

    def get_perception(self, name: str) -> int | str:
        if name not in self.perceptions:
            raise KeyError(name)
        return self.perceptions[name]

    def get_constant(self, name: str) -> int:
        return self.constants[name]

    def call_function(self, name: str, args: list[int | str]) -> int | str:
        return self.functions[name](*args)

    def set_variable(self, name: str, value: int | str) -> None:
        self.creature.variables[name] = value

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
def catalogs() -> Catalogs:
    return build_base_catalogs()


@pytest.fixture
def setup_turn(
    catalogs: Catalogs,
) -> Callable[[str], tuple[Interpreter, CreatureState, RuntimeFakeContext]]:
    """Devuelve (interpreter, creature, ctx) para un body dado."""

    def _setup(
        body_source: str,
    ) -> tuple[Interpreter, CreatureState, RuntimeFakeContext]:
        source = f"creature X\nfaction Y\nhealth 10\nvision 3\nlifespan 100\nstart:\n{body_source}"
        species: Species = ProgramParser(source, catalogs).parse()
        interpreter = Interpreter(species)
        creature = CreatureState(pc=species.body.labels["start"])
        ctx = RuntimeFakeContext(creature, labels=dict(species.body.labels))
        return interpreter, creature, ctx

    return _setup
