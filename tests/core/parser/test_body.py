"""Tests del BodyParser."""

from __future__ import annotations

from collections.abc import Callable

import pytest

from iotl.core.ast.body import Body
from iotl.core.ast.instructions.actions import Move, Say
from iotl.core.ast.instructions.assignment import Assign
from iotl.core.ast.instructions.control import Goto, IfGoto, Label
from iotl.core.catalogs import Catalogs
from iotl.core.errors import ParseError
from iotl.core.lexer import Lexer
from iotl.core.parser.body import BodyParser
from iotl.core.parser.cursor import ParserCursor


@pytest.fixture
def parse_body(catalogs: Catalogs) -> Callable[[str], Body]:
    def _parse(source: str) -> Body:
        tokens = Lexer(source).tokenize()
        return BodyParser(ParserCursor(tokens), catalogs).parse()

    return _parse


class TestLabels:
    def test_single_label(self, parse_body: Callable[[str], Body]) -> None:
        body = parse_body("start:")
        assert len(body) == 1
        assert isinstance(body[0], Label)
        assert body[0].name == "start"
        assert body.labels == {"start": 0}

    def test_two_labels(self, parse_body: Callable[[str], Body]) -> None:
        body = parse_body("start:\nend:\n")
        assert body.labels == {"start": 0, "end": 1}


class TestGoto:
    def test_goto(self, parse_body: Callable[[str], Body]) -> None:
        body = parse_body("start:\ngoto start")
        assert len(body) == 2
        assert isinstance(body[1], Goto)
        assert body[1].target_name == "start"

    def test_goto_without_label_parses(self, parse_body: Callable[[str], Body]) -> None:
        # El parser no valida que la etiqueta exista; eso es semántica.
        body = parse_body("goto nowhere")
        assert isinstance(body[0], Goto)
        assert body[0].target_name == "nowhere"


class TestIfGoto:
    def test_simple_condition(self, parse_body: Callable[[str], Body]) -> None:
        body = parse_body("if 1 goto end")
        assert isinstance(body[0], IfGoto)
        assert body[0].target_name == "end"

    def test_complex_condition(self, parse_body: Callable[[str], Body]) -> None:
        body = parse_body("if health < 20 and enemy_dist == 1 goto flee")
        assert isinstance(body[0], IfGoto)
        assert body[0].target_name == "flee"

    def test_missing_goto_raises(self, parse_body: Callable[[str], Body]) -> None:
        with pytest.raises(ParseError, match="goto"):
            parse_body("if 1 end")


class TestAssign:
    def test_simple(self, parse_body: Callable[[str], Body]) -> None:
        body = parse_body("x = 5")
        assert isinstance(body[0], Assign)
        assert body[0].name == "x"

    def test_complex_expression(self, parse_body: Callable[[str], Body]) -> None:
        body = parse_body("x = 1 + 2 * 3")
        assert isinstance(body[0], Assign)
        assert body[0].name == "x"


class TestActions:
    @pytest.mark.parametrize(
        "source,expected_name",
        [
            ("wait(1)", "wait"),
            ("move(1, 0, 2)", "move"),
            ("attack(1, 0, 15)", "attack"),
            ("consume(1, 0, 10, 10)", "consume"),
            ("reproduce(0, 1, 30)", "reproduce"),
            ('roar("hello")', "roar"),
            ('say("hi")', "say"),
        ],
    )
    def test_action(
        self,
        parse_body: Callable[[str], Body],
        source: str,
        expected_name: str,
    ) -> None:
        from iotl.core.ast.instructions.actions import Action

        body = parse_body(source)
        assert len(body) == 1
        assert isinstance(body[0], Action)
        assert expected_name == body[0].NAME

    def test_wrong_arity_raises(self, parse_body: Callable[[str], Body]) -> None:
        with pytest.raises(ParseError, match="espera 3"):
            parse_body("move(1, 0)")

    def test_unknown_action_raises(self, parse_body: Callable[[str], Body]) -> None:
        with pytest.raises(ParseError, match="desconocida"):
            parse_body("fake_action(1)")

    def test_say_does_not_consume_turn(self) -> None:
        assert Say.CONSUMES_TURN is False


class TestFullBody:
    def test_uruk_fragment(self, parse_body: Callable[[str], Body]) -> None:
        source = (
            "start:\n"
            "if health < 20 goto flee\n"
            "if enemy_dist == 1 goto bite\n"
            "wander: move(1, 0, 2) goto start\n"
            "bite: consume(enemy_dx, enemy_dy, 15, 15) goto start\n"
            "flee: move(-1, 0, 3) goto start\n"
        )
        body = parse_body(source)
        assert "start" in body.labels
        assert "wander" in body.labels
        assert "bite" in body.labels
        assert "flee" in body.labels
        # Contar tipos
        labels = [i for i in body.instructions if isinstance(i, Label)]
        gotos = [i for i in body.instructions if isinstance(i, Goto)]
        ifs = [i for i in body.instructions if isinstance(i, IfGoto)]
        moves = [i for i in body.instructions if isinstance(i, Move)]
        assert len(labels) == 4
        assert len(gotos) >= 1
        assert len(ifs) >= 2
        assert len(moves) >= 1


class TestErrors:
    @pytest.mark.parametrize("keyword", ["and", "or", "not"])
    def test_unknown_keyword_at_start(
        self, parse_body: Callable[[str], Body], keyword: str
    ) -> None:
        """and/or/not al inicio de instrucción deben dar ParseError."""
        with pytest.raises(ParseError, match="inesperada"):
            parse_body(f"{keyword} 5")

    def test_identifier_without_suffix_raises(self, parse_body: Callable[[str], Body]) -> None:
        with pytest.raises(ParseError, match="Se esperaba"):
            parse_body("foo")

    def test_goto_without_identifier_raises(self, parse_body: Callable[[str], Body]) -> None:
        with pytest.raises(ParseError, match="IDENTIFIER"):
            parse_body("goto")

    def test_if_without_goto_raises(self, parse_body: Callable[[str], Body]) -> None:
        with pytest.raises(ParseError, match="goto"):
            parse_body("if 1 2")


class TestCoverageEdgeCases:
    def test_body_with_only_newlines(self, parse_body: Callable[[str], Body]) -> None:
        body = parse_body("\n\n\n")
        assert len(body) == 0

    def test_if_without_goto_raises(self, parse_body: Callable[[str], Body]) -> None:
        with pytest.raises(ParseError, match="goto"):
            parse_body("if 1 2")
