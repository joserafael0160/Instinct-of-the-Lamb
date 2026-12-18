"""Diálogos de la aplicación base: errores de carga."""

from __future__ import annotations

from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QLabel,
    QListWidget,
    QVBoxLayout,
    QWidget,
)

from iotl.core.loader import LoadError, Repository


class LoadErrorsDialog(QDialog):
    """Muestra el resumen de carga y los errores no fatales al arrancar."""

    def __init__(self, repo: Repository, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Resumen de carga del repositorio")
        self.resize(620, 380)

        layout = QVBoxLayout(self)

        summary = QLabel(
            f"Terrenos: {len(repo.terrains)} | "
            f"Objetos: {len(repo.objects)} | "
            f"Mapas: {len(repo.maps)} | "
            f"Especies: {len(repo.species)} | "
            f"Errores: {len(repo.errors)}"
        )
        summary.setWordWrap(True)
        layout.addWidget(summary)

        error_list = QListWidget()
        if repo.errors:
            for err in repo.errors:
                error_list.addItem(self._format_error(err))
        else:
            error_list.addItem("Todos los archivos se cargaron sin errores.")
        layout.addWidget(error_list)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok)
        buttons.accepted.connect(self.accept)
        layout.addWidget(buttons)

    @staticmethod
    def _format_error(err: LoadError) -> str:
        return f"{err.file} (línea {err.line}): {err.message}"
