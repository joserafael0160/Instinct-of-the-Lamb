"""Punto de entrada de la aplicación gráfica PySide6."""

from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication

from iotl.core.catalogs import build_base_catalogs
from iotl.core.loader import Repository
from iotl.ui.controller import SimulationController
from iotl.ui.dialogs import LoadErrorsDialog
from iotl.ui.main_window import MainWindow


def create_main_window(data_dir: Path = Path("data")) -> tuple[MainWindow, Repository]:
    """Carga el repositorio y construye la ventana principal lista para mostrar."""
    catalogs = build_base_catalogs()
    repo = Repository(catalogs)
    repo.load_all(data_dir)
    controller = SimulationController(repo=repo, catalogs=catalogs)
    window = MainWindow(controller)
    return window, repo


def main(data_dir: Path = Path("data")) -> int:  # pragma: no cover
    app = QApplication(sys.argv)
    window, repo = create_main_window(data_dir)
    window.show()
    if repo.errors:
        LoadErrorsDialog(repo, window).exec()
    return app.exec()


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
