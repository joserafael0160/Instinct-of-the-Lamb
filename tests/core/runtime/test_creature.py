"""Tests del CreatureState."""

from __future__ import annotations

from iotl.core.runtime.creature import CreatureState


class TestDefaults:
    def test_pc_starts_zero(self) -> None:
        c = CreatureState()
        assert c.pc == 0

    def test_no_sleep(self) -> None:
        c = CreatureState()
        assert c.sleep_counter == 0

    def test_variables_empty(self) -> None:
        c = CreatureState()
        assert c.variables == {}

    def test_variables_shared_are_independent(self) -> None:
        a = CreatureState()
        b = CreatureState()
        a.variables["x"] = 1
        assert "x" not in b.variables
