"""Modelo y proxy de filtrado para el registro (logs) en PySide6."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass

from PySide6.QtCore import (
    QAbstractListModel,
    QModelIndex,
    QPersistentModelIndex,
    QSortFilterProxyModel,
    Qt,
)
from PySide6.QtGui import QColor


@dataclass(frozen=True, slots=True)
class LogEntry:
    """Entrada individual del log con categoría para color y filtrado."""

    text: str
    category: str


def classify_log(text: str) -> str:
    """Clasifica una línea de log según su contenido."""
    if text.startswith("[ERROR CARGA]"):
        return "load_error"
    if "ERROR (ictus)" in text:
        return "runtime_error"
    if "murió" in text or "mató" in text or "consumió" in text:
        return "death"
    if "rugió:" in text or "dijo:" in text or "atacó" in text or "creó cría" in text:
        return "action"
    return "info"


_CATEGORY_COLORS: dict[str, QColor] = {
    "load_error": QColor("#f87171"),
    "runtime_error": QColor("#fb7185"),
    "death": QColor("#fbbf24"),
    "action": QColor("#93c5fd"),
    "info": QColor("#cbd5e1"),
}


class LogListModel(QAbstractListModel):
    """Modelo acotado para mostrar logs sin degradar rendimiento."""

    def __init__(self, max_entries: int = 5000, parent: QAbstractListModel | None = None) -> None:
        super().__init__(parent)
        self._entries: deque[LogEntry] = deque(maxlen=max_entries)

    def append_lines(self, lines: list[str]) -> None:
        if not lines:
            return
        new_entries = [LogEntry(text=ln, category=classify_log(ln)) for ln in lines]
        # Si el deque va a truncar por maxlen, reseteamos limpio; si no, inserción incremental
        if self._entries.maxlen is not None and len(self._entries) + len(new_entries) > (
            self._entries.maxlen
        ):
            self.beginResetModel()
            self._entries.extend(new_entries)
            self.endResetModel()
            return

        start = len(self._entries)
        end = start + len(new_entries) - 1
        self.beginInsertRows(QModelIndex(), start, end)
        self._entries.extend(new_entries)
        self.endInsertRows()

    def clear(self) -> None:
        self.beginResetModel()
        self._entries.clear()
        self.endResetModel()

    def entry_at(self, row: int) -> LogEntry:
        return self._entries[row]

    def rowCount(  # noqa: N802
        self,
        parent: QModelIndex | QPersistentModelIndex | None = None,
    ) -> int:
        if parent is not None and parent.isValid():
            return 0
        return len(self._entries)

    def data(
        self,
        index: QModelIndex | QPersistentModelIndex,
        role: int = Qt.ItemDataRole.DisplayRole,
    ) -> object:
        if not index.isValid():
            return None
        row = index.row()
        if row < 0 or row >= len(self._entries):
            return None
        entry = self._entries[row]
        if role == Qt.ItemDataRole.DisplayRole:
            return entry.text
        if role == Qt.ItemDataRole.ForegroundRole:
            return _CATEGORY_COLORS.get(entry.category, _CATEGORY_COLORS["info"])
        return None


class LogFilterProxyModel(QSortFilterProxyModel):
    """Filtra logs por categoría y texto de búsqueda."""

    def __init__(self, parent: QSortFilterProxyModel | None = None) -> None:
        super().__init__(parent)
        self._category_filter = "all"
        self._search_text = ""

    def set_category_filter(self, category: str) -> None:
        self._category_filter = category
        self.invalidateFilter()

    def set_search_text(self, text: str) -> None:
        self._search_text = text.strip().lower()
        self.invalidateFilter()

    def filterAcceptsRow(  # noqa: N802
        self,
        source_row: int,
        source_parent: QModelIndex | QPersistentModelIndex,
    ) -> bool:
        model = self.sourceModel()
        if not isinstance(model, LogListModel):
            return True
        entry = model.entry_at(source_row)
        if self._category_filter == "errors":
            if entry.category not in ("load_error", "runtime_error"):
                return False
        elif self._category_filter != "all" and entry.category != self._category_filter:
            return False

        return not (self._search_text and self._search_text not in entry.text.lower())
