"""Tests del chequeo semántico."""

from __future__ import annotations

import pytest

from iotl.core.catalogs import Catalogs, build_base_catalogs
from iotl.core.errors import SemanticError
from iotl.core.parser.program import ProgramParser
from iotl.core.semantic import check_semantics


@pytest.fixture
def catalogs() -> Catalogs:
    return build_base_catalogs()


def parse_and_check(source: str, catalogs: Catalogs) -> list[SemanticError]:
    species = ProgramParser(source, catalogs).parse()
    return check_semantics(species, catalogs)


def valid_program(body: str) -> str:
    return f"creature X\nfaction Y\nhealth 10\nvision 3\nlifespan 100\n\nstart:\n{body}"


class TestValidPrograms:
    def test_simple_valid(self, catalogs: Catalogs) -> None:
        errors = parse_and_check(valid_program("wait(1)\n"), catalogs)
        assert errors == []

    def test_goto_existing_label(self, catalogs: Catalogs) -> None:
        errors = parse_and_check(valid_program("goto end\nend:\nwait(1)\n"), catalogs)
        assert errors == []


class TestMissingStart:
    def test_start_missing(self, catalogs: Catalogs) -> None:
        # ProgramParser exige start, así que construimos Species a mano
        from iotl.core.ast.body import Body
        from iotl.core.ast.species import Header, Species

        header = Header(creature="X", faction="Y", health=10, vision=3, lifespan=100)
        species = Species(header=header, body=Body())
        errors = check_semantics(species, catalogs)
        assert any("start" in e.message for e in errors)


class TestDuplicateLabels:
    def test_duplicate_start(self, catalogs: Catalogs) -> None:
        source = valid_program("wait(1)\nstart:\nwait(1)\n")
        errors = parse_and_check(source, catalogs)
        assert any("duplicada" in e.message for e in errors)


class TestUnknownLabels:
    def test_goto_missing_label(self, catalogs: Catalogs) -> None:
        errors = parse_and_check(valid_program("goto nowhere\n"), catalogs)
        assert any("inexistente" in e.message for e in errors)

    def test_if_goto_missing_label(self, catalogs: Catalogs) -> None:
        errors = parse_and_check(valid_program("if 1 goto nowhere\n"), catalogs)
        assert any("inexistente" in e.message for e in errors)


class TestAssignToReadOnly:
    def test_assign_to_perception(self, catalogs: Catalogs) -> None:
        errors = parse_and_check(valid_program("health = 50\n"), catalogs)
        assert any("percepción" in e.message for e in errors)

    def test_assign_to_constant(self, catalogs: Catalogs) -> None:
        errors = parse_and_check(valid_program("NONE = 5\n"), catalogs)
        assert any("constante" in e.message for e in errors)

    def test_assign_to_variable_ok(self, catalogs: Catalogs) -> None:
        errors = parse_and_check(valid_program("my_var = 5\n"), catalogs)
        assert errors == []


class TestErrorsAccumulate:
    def test_multiple_errors(self, catalogs: Catalogs) -> None:
        source = valid_program("goto nowhere\nhealth = 5\nNONE = 3\nstart:\nwait(1)\n")
        errors = parse_and_check(source, catalogs)
        assert len(errors) >= 3
