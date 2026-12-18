"""Tests de integración UI con pytest-qt para MainWindow y LoadErrorsDialog."""

from __future__ import annotations

from pathlib import Path

import pytest
from PySide6.QtCore import QPoint, Qt
from pytestqt.qtbot import QtBot

from iotl.ui.app import create_main_window
from iotl.ui.controller import AppMode
from iotl.ui.dialogs import LoadErrorsDialog

pytestmark = pytest.mark.ui
PROJECT_DATA = Path(__file__).resolve().parent.parent.parent / "data"


def test_main_window_loads_and_runs_simulation(qtbot: QtBot) -> None:
    window, repo = create_main_window(PROJECT_DATA)
    qtbot.addWidget(window)
    window.show()

    assert len(repo.maps) >= 1
    assert len(repo.species) >= 4
    assert window.controller.mode == AppMode.PREPARATION
    assert window.start_btn.isEnabled()
    assert not window.play_btn.isEnabled()

    # Colocar criatura vía controlador (o clic) y arrancar simulación
    assert window.controller.place_creature("Uruk", 1, 1)
    assert window.alive_label.text() == "Vivas: 1"

    qtbot.mouseClick(window.start_btn, Qt.MouseButton.LeftButton)
    assert window.controller.mode == AppMode.SIMULATION
    window.controller.pause()

    assert not window.map_combo.isEnabled()
    assert window.step_btn.isEnabled()

    # Avanzar 1 tick manualmente y cambiar velocidad a 30 TPS
    qtbot.mouseClick(window.step_btn, Qt.MouseButton.LeftButton)
    assert window.tick_label.text() == "Tick: 1"
    qtbot.mouseClick(window.speed_buttons[30], Qt.MouseButton.LeftButton)
    assert window.controller.tps == 30

    # Simular clic en canvas para inspeccionar celda
    metrics = window.canvas._grid_metrics()
    assert metrics is not None
    ox, oy, cs = metrics
    qtbot.mouseClick(
        window.canvas,
        Qt.MouseButton.LeftButton,
        pos=QPoint(int(ox + cs * 0.5), int(oy + cs * 0.5)),
    )
    assert "Celda (0, 0)" in window.cell_info_label.text()


def test_load_errors_dialog_shows_broken_files(qtbot: QtBot, tmp_path: Path) -> None:
    (tmp_path / "terrains").mkdir()
    (tmp_path / "maps").mkdir()
    (tmp_path / "creatures").mkdir()
    (tmp_path / "terrains" / "grass.te").write_text(
        "terrain Grass\nchar .\nresource_max 100\nregen 2\n", encoding="utf-8"
    )
    (tmp_path / "maps" / "tiny.map").write_text("Tiny\n...\n...\n", encoding="utf-8")
    (tmp_path / "creatures" / "bad.ins").write_text("creature Bad\nbroken\n", encoding="utf-8")

    window, repo = create_main_window(tmp_path)
    qtbot.addWidget(window)
    assert len(repo.errors) >= 1

    dlg = LoadErrorsDialog(repo, window)
    qtbot.addWidget(dlg)
    assert "Errores: 1" in dlg.findChild(type(window.tick_label)).text()  # type: ignore[union-attr]
