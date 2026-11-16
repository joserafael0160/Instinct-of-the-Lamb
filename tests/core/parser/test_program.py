"""Tests del ProgramParser (archivo .ins completo)."""

from __future__ import annotations

from collections.abc import Callable

import pytest

from iotl.core.ast.species import Species
from iotl.core.catalogs import Catalogs
from iotl.core.errors import ParseError
from iotl.core.parser.program import ProgramParser


@pytest.fixture
def parse_program(catalogs: Catalogs) -> Callable[[str], Species]:
    def _parse(source: str) -> Species:
        return ProgramParser(source, catalogs).parse()

    return _parse


URUK = """\
creature Uruk
faction isengard
health 80
vision 6
lifespan 400

start:
if health < 20 goto flee
goto start

flee:
wait(1)
goto start
"""


class TestValidPrograms:
    def test_uruk_parses(self, parse_program: Callable[[str], Species]) -> None:
        species = parse_program(URUK)
        assert species.header.creature == "Uruk"
        assert species.header.faction == "isengard"
        assert "start" in species.body.labels
        assert "flee" in species.body.labels

    def test_body_has_instructions(self, parse_program: Callable[[str], Species]) -> None:
        species = parse_program(URUK)
        assert len(species.body.instructions) > 0


class TestMissingStart:
    def test_no_start_raises(self, parse_program: Callable[[str], Species]) -> None:
        source = "creature X\nfaction Y\nhealth 1\nvision 1\nlifespan 1\n\nwait(1)\n"
        with pytest.raises(ParseError, match="start"):
            parse_program(source)

    def test_start_without_colon_raises(self, parse_program: Callable[[str], Species]) -> None:
        source = "creature X\nfaction Y\nhealth 1\nvision 1\nlifespan 1\n\nstart\nwait(1)\n"
        with pytest.raises(ParseError, match="':'"):
            parse_program(source)
