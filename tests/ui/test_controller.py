"""Tests unitarios del SimulationController (modo Preparación y Simulación)."""

from __future__ import annotations

from pathlib import Path

import pytest

from iotl.core.catalogs import build_base_catalogs
from iotl.core.loader import Repository
from iotl.ui.controller import AppMode, SimulationController

pytestmark = pytest.mark.ui
PROJECT_DATA = Path(__file__).resolve().parent.parent.parent / "data"


@pytest.fixture
def repo() -> Repository:
    catalogs = build_base_catalogs()
    r = Repository(catalogs)
    r.load_all(PROJECT_DATA)
    return r


class TestPreparation:
    def test_initial_state(self, repo: Repository) -> None:
        ctrl = SimulationController(repo, repo.catalogs, seed=7)
        assert ctrl.mode == AppMode.PREPARATION
        assert ctrl.selected_map == "Plain with rocks"
        assert ctrl.world is not None
        assert ctrl.world.total_creatures() == 0

    def test_place_and_remove_creature(self, repo: Repository) -> None:
        ctrl = SimulationController(repo, repo.catalogs)
        assert ctrl.place_creature("Uruk", 0, 0) is True
        assert ctrl.world is not None
        assert ctrl.world.total_creatures() == 1

        # No permite colocar sobre objeto '#' en (3, 1) ni sobre otra criatura en (0, 0)
        assert ctrl.place_creature("Hobbit", 3, 1) is False
        assert ctrl.place_creature("Hobbit", 0, 0) is False

        assert ctrl.remove_creature_at(0, 0) is True
        assert ctrl.world.total_creatures() == 0

    def test_undo_and_clear(self, repo: Repository) -> None:
        ctrl = SimulationController(repo, repo.catalogs)
        ctrl.place_creature("Uruk", 0, 0)
        ctrl.place_creature("Hobbit", 1, 0)
        assert ctrl.undo_last_placement() is True
        assert ctrl.world is not None
        assert ctrl.world.total_creatures() == 1
        ctrl.clear_placements()
        assert ctrl.world.total_creatures() == 0


class TestSimulationAndReset:
    def test_start_step_speed_and_reset_preserves_seed_and_placements(
        self, repo: Repository
    ) -> None:
        ctrl = SimulationController(repo, repo.catalogs, seed=99)
        ctrl.place_creature("Uruk", 1, 1)
        assert ctrl.start_simulation() is True
        ctrl.pause()
        assert ctrl.mode == AppMode.SIMULATION

        # En simulación no se puede colocar ni quitar criaturas ni cambiar semilla
        assert ctrl.place_creature("Hobbit", 5, 5) is False
        assert ctrl.remove_creature_at(1, 1) is False
        ctrl.set_seed(123)
        assert ctrl.seed == 99

        ctrl.set_speed(30)
        assert ctrl.tps == 30
        res = ctrl.step_once()
        assert res is not None
        assert res.tick == 1

        ctrl.reset_to_preparation()
        assert ctrl.mode == AppMode.PREPARATION
        assert ctrl.seed == 99
        assert ctrl.world is not None
        assert ctrl.world.tick == 0
        assert ctrl.world.total_creatures() == 1
        cell = ctrl.world.get_cell(1, 1)
        assert cell is not None and cell.creature is not None
