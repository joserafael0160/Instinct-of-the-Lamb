"""Tests del Interpreter."""

from __future__ import annotations

from collections.abc import Callable

from iotl.core.runtime.creature import CreatureState
from iotl.core.runtime.interpreter import Interpreter
from tests.core.runtime.conftest import RuntimeFakeContext

Setup = Callable[[str], tuple[Interpreter, CreatureState, RuntimeFakeContext]]


class TestReset:
    def test_reset_sets_pc_to_start(self, setup_turn: Setup) -> None:
        interpreter, creature, _ = setup_turn("wait(1)")
        creature.pc = 5
        creature.sleep_counter = 3
        creature.variables["x"] = 42
        interpreter.reset(creature)
        assert creature.pc == 0
        assert creature.sleep_counter == 0
        assert creature.variables == {}


class TestSimpleTurn:
    def test_label_advances_pc(self, setup_turn: Setup) -> None:
        # start:\n  → solo un Label en el cuerpo
        interpreter, creature, ctx = setup_turn("")
        interpreter.take_turn(creature, ctx)
        # El Label está en pc=0; ejecutarlo avanza a pc=1, luego pc>=body_len
        # y vuelve a start. Debe terminar sin sleep.
        assert creature.sleep_counter == 0
        assert ctx.action_calls == []

    def test_wait_1_executes_and_returns(self, setup_turn: Setup) -> None:
        interpreter, creature, ctx = setup_turn("wait(1)")
        interpreter.take_turn(creature, ctx)
        assert ctx.action_calls == [("wait", (1,))]
        assert creature.sleep_counter == 0  # wait(1) → 1-1 = 0

    def test_say_does_not_consume_turn(self, setup_turn: Setup) -> None:
        # say + move: say no consume, move sí
        interpreter, creature, ctx = setup_turn('say("hi")\nmove(1, 0, 1)')
        interpreter.take_turn(creature, ctx)
        assert ("say", ("hi",)) in ctx.action_calls
        assert ("move", (1, 0, 1)) in ctx.action_calls
        # Say se ejecutó primero, luego move terminó el turno
        assert ctx.action_calls.index(("say", ("hi",))) < ctx.action_calls.index(
            ("move", (1, 0, 1))
        )

    def test_move_consumes_turn(self, setup_turn: Setup) -> None:
        interpreter, creature, ctx = setup_turn("move(1, 0, 1)\nmove(0, 1, 1)")
        interpreter.take_turn(creature, ctx)
        # Solo el primer move debe ejecutarse (el segundo no)
        assert ctx.action_calls == [("move", (1, 0, 1))]


class TestWaitSleep:
    def test_wait_3_sets_sleep_2(self, setup_turn: Setup) -> None:
        interpreter, creature, ctx = setup_turn("wait(3)")
        interpreter.take_turn(creature, ctx)
        assert creature.sleep_counter == 2
        assert ctx.action_calls == [("wait", (3,))]

    def test_sleep_decrements(self, setup_turn: Setup) -> None:
        interpreter, creature, ctx = setup_turn("wait(3)")
        interpreter.take_turn(creature, ctx)  # sleep=2
        assert creature.sleep_counter == 2

        ctx.action_calls.clear()
        interpreter.take_turn(creature, ctx)  # sleep=1
        assert creature.sleep_counter == 1
        assert ctx.action_calls == []

        interpreter.take_turn(creature, ctx)  # sleep=0
        assert creature.sleep_counter == 0
        assert ctx.action_calls == []

    def test_wait_0_treated_as_1(self, setup_turn: Setup) -> None:
        interpreter, creature, ctx = setup_turn("wait(0)")
        interpreter.take_turn(creature, ctx)
        assert creature.sleep_counter == 0

    def test_wait_negative_treated_as_1(self, setup_turn: Setup) -> None:
        interpreter, creature, ctx = setup_turn("wait(-5)")
        interpreter.take_turn(creature, ctx)
        assert creature.sleep_counter == 0


class TestControlFlow:
    def test_goto_jumps(self, setup_turn: Setup) -> None:
        interpreter, creature, ctx = setup_turn("goto end\nwait(1)\nend:\nwait(2)")
        interpreter.take_turn(creature, ctx)
        # goto salta a 'end' (índice 3), ejecuta wait(2)
        assert ("wait", (2,)) in ctx.action_calls
        assert creature.sleep_counter == 1  # wait(2) → sleep=1

    def test_if_goto_true_jumps(self, setup_turn: Setup) -> None:
        interpreter, creature, ctx = setup_turn("if 1 goto end\nwait(1)\nend:\nwait(2)")
        interpreter.take_turn(creature, ctx)
        assert ("wait", (2,)) in ctx.action_calls
        assert creature.sleep_counter == 1

    def test_if_goto_false_continues(self, setup_turn: Setup) -> None:
        interpreter, creature, ctx = setup_turn("if 0 goto end\nwait(1)\nend:\nwait(2)")
        interpreter.take_turn(creature, ctx)
        assert ("wait", (1,)) in ctx.action_calls
        assert ("wait", (2,)) not in ctx.action_calls


class TestAssignment:
    def test_assign_variable(self, setup_turn: Setup) -> None:
        interpreter, creature, ctx = setup_turn("x = 42\nwait(1)")
        interpreter.take_turn(creature, ctx)
        assert creature.variables["x"] == 42

    def test_assign_persists_across_turns(self, setup_turn: Setup) -> None:
        interpreter, creature, ctx = setup_turn("x = 1\nwait(1)")
        interpreter.take_turn(creature, ctx)
        assert creature.variables["x"] == 1

        # Siguiente turno: ejecuta wait(1) de nuevo (loop)
        interpreter.take_turn(creature, ctx)
        assert creature.variables["x"] == 1  # sigue ahí

    def test_assign_uses_previous_variable(self, setup_turn: Setup) -> None:
        interpreter, creature, ctx = setup_turn("count = 5\ny = count + 1\nwait(1)")
        interpreter.take_turn(creature, ctx)
        assert creature.variables["count"] == 5
        assert creature.variables["y"] == 6


class TestEndOfBody:
    def test_reaches_end_and_restarts(self, setup_turn: Setup) -> None:
        interpreter, creature, ctx = setup_turn('say("a")\nsay("b")')
        interpreter.take_turn(creature, ctx)
        # Say no consume turno, así que ejecuta ambos, luego pc>=body_len
        # y vuelve a start. Nada más ejecutable (sólo Labels y Says).
        # Termina por límite de líneas o al volver a start.
        assert ("say", ("a",)) in ctx.action_calls
        assert ("say", ("b",)) in ctx.action_calls


class TestLineLimit:
    def test_100_line_limit(self, setup_turn: Setup) -> None:
        # 150 says, todos no-consumen-turno
        body = "\n".join(f'say("m{i}")' for i in range(150))
        interpreter, creature, ctx = setup_turn(body)
        interpreter.take_turn(creature, ctx)
        # Debe haber ejecutado exactamente MAX_LINES_PER_TURN = 100
        assert creature.pc == Interpreter.MAX_LINES_PER_TURN
        # 100 líneas ejecutadas: 1 Label + 99 Says
        assert len(ctx.action_calls) == Interpreter.MAX_LINES_PER_TURN - 1


class TestPcPersistence:
    def test_pc_persists_across_turns(self, setup_turn: Setup) -> None:
        interpreter, creature, ctx = setup_turn("x = 1\nwait(1)\nx = 2")
        interpreter.take_turn(creature, ctx)
        # Turno 1: Label, x=1, wait(1). pc queda en index del wait (3).
        # Turno 2: pc=3, x=2, luego pc>=body_len, salta a start, ejecuta Label,
        # luego x=1 de nuevo, wait(1).
        interpreter.take_turn(creature, ctx)
        # Al final del turno 2, x debería ser 1 (porque se ejecutó x=1 de nuevo)
        assert creature.variables["x"] == 1
