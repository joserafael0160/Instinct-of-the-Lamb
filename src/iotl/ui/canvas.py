"""Canvas 2D interactivo con QPainter para visualizar el World."""

from __future__ import annotations

import zlib

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QMouseEvent, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import QSizePolicy, QWidget

from iotl.core.world.entities import Creature, Terrain, WorldObject
from iotl.core.world.world import World

_KNOWN_TERRAIN_COLORS: dict[str, QColor] = {
    "Grass": QColor("#2f5d34"),
    "Water": QColor("#1e4e79"),
    "Sand": QColor("#b59b5c"),
    "Lava": QColor("#9a3412"),
}

_FACTION_PALETTE: tuple[QColor, ...] = (
    QColor("#ef4444"),  # rojo
    QColor("#3b82f6"),  # azul
    QColor("#f59e0b"),  # ámbar
    QColor("#10b981"),  # esmeralda
    QColor("#a855f7"),  # púrpura
    QColor("#ec4899"),  # rosa
    QColor("#06b6d4"),  # cian
    QColor("#f97316"),  # naranja
)


def terrain_color(terrain: Terrain) -> QColor:
    """Color determinista para cualquier terreno (conocido o definido por el usuario)."""
    base = _KNOWN_TERRAIN_COLORS.get(terrain.name)
    if base is None:
        hue = zlib.crc32(terrain.name.encode("utf-8")) % 360
        base = QColor.fromHsl(hue, 110, 82)
    ratio = terrain.reserve / terrain.resource_max if terrain.resource_max > 0 else 0.0
    ratio = max(0.25, min(1.0, 0.35 + 0.65 * ratio))
    return QColor(
        int(base.red() * ratio),
        int(base.green() * ratio),
        int(base.blue() * ratio),
    )


def faction_color(faction: str) -> QColor:
    """Color determinista para cualquier facción."""
    idx = zlib.crc32(faction.encode("utf-8")) % len(_FACTION_PALETTE)
    return _FACTION_PALETTE[idx]


class WorldCanvas(QWidget):
    """Dibuja la grilla del mundo y emite coordenadas (x, y) al hacer clic."""

    cell_clicked = Signal(int, int)
    cell_right_clicked = Signal(int, int)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._world: World | None = None
        self._selected_cell: tuple[int, int] | None = None
        self._hover_cell: tuple[int, int] | None = None
        self.setMouseTracking(True)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMinimumSize(360, 260)

    def set_world(self, world: World | None) -> None:
        self._world = world
        if world is None:
            self._selected_cell = None
        elif self._selected_cell is not None:
            sx, sy = self._selected_cell
            if not world.in_bounds(sx, sy):
                self._selected_cell = None
        self.update()

    def set_selected_cell(self, coords: tuple[int, int] | None) -> None:
        self._selected_cell = coords
        self.update()

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(720, 480)

    # --- Geometría ---

    def _grid_metrics(self) -> tuple[float, float, float] | None:
        if self._world is None or self._world.width <= 0 or self._world.height <= 0:
            return None
        pad = 12.0
        avail_w = max(1.0, self.width() - 2 * pad)
        avail_h = max(1.0, self.height() - 2 * pad)
        cell_size = min(avail_w / self._world.width, avail_h / self._world.height)
        total_w = cell_size * self._world.width
        total_h = cell_size * self._world.height
        origin_x = (self.width() - total_w) / 2.0
        origin_y = (self.height() - total_h) / 2.0
        return origin_x, origin_y, cell_size

    def cell_at_pos(self, px: float, py: float) -> tuple[int, int] | None:
        metrics = self._grid_metrics()
        if metrics is None or self._world is None:
            return None
        ox, oy, cs = metrics
        gx = int((px - ox) // cs)
        gy = int((py - oy) // cs)
        if 0 <= gx < self._world.width and 0 <= gy < self._world.height:
            return gx, gy
        return None

    # --- Eventos de ratón ---

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        pos = event.position()
        cell = self.cell_at_pos(pos.x(), pos.y())
        if cell is None:
            super().mousePressEvent(event)
            return
        if event.button() == Qt.MouseButton.LeftButton:
            self._selected_cell = cell
            self.cell_clicked.emit(cell[0], cell[1])
            self.update()
        elif event.button() == Qt.MouseButton.RightButton:
            self.cell_right_clicked.emit(cell[0], cell[1])

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        pos = event.position()
        hovered = self.cell_at_pos(pos.x(), pos.y())
        if hovered != self._hover_cell:
            self._hover_cell = hovered
            self.update()
        super().mouseMoveEvent(event)

    def leaveEvent(self, event: object) -> None:  # noqa: N802
        if self._hover_cell is not None:
            self._hover_cell = None
            self.update()

    # --- Pintado ---

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#0f172a"))

        metrics = self._grid_metrics()
        if metrics is None or self._world is None:
            painter.setPen(QColor("#94a3b8"))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "Sin mapa cargado")
            return

        ox, oy, cs = metrics
        grid_pen = QPen(QColor(15, 23, 42, 110), 1.0)

        for y in range(self._world.height):
            for x in range(self._world.width):
                cell = self._world.cells[y][x]
                rect = QRectF(ox + x * cs, oy + y * cs, cs, cs)

                painter.fillRect(rect, terrain_color(cell.terrain))
                painter.setPen(grid_pen)
                painter.drawRect(rect)

                if cell.object is not None:
                    self._draw_object(painter, rect, cell.object, cs)
                elif cell.creature is not None:
                    self._draw_creature(painter, rect, cell.creature, cs)

        if self._hover_cell is not None:
            hx, hy = self._hover_cell
            hrect = QRectF(ox + hx * cs, oy + hy * cs, cs, cs)
            painter.setPen(QPen(QColor("#e2e8f0"), 1.5))
            painter.drawRect(hrect)

        if self._selected_cell is not None:
            sx, sy = self._selected_cell
            srect = QRectF(ox + sx * cs, oy + sy * cs, cs, cs)
            painter.setPen(QPen(QColor("#facc15"), 2.0))
            painter.drawRect(srect)

    def _draw_object(self, painter: QPainter, rect: QRectF, obj: WorldObject, cs: float) -> None:
        painter.save()
        try:
            inset = max(2.0, cs * 0.14)
            box = rect.adjusted(inset, inset, -inset, -inset)
            painter.setPen(QPen(QColor("#94a3b8"), 1.2))
            painter.setBrush(QColor("#334155"))
            painter.drawRoundedRect(box, 3.0, 3.0)

            font = QFont(painter.font())
            font.setPixelSize(max(9, int(cs * 0.48)))
            font.setBold(True)
            painter.setFont(font)
            painter.setPen(QColor("#e2e8f0"))
            painter.drawText(box, Qt.AlignmentFlag.AlignCenter, obj.char)
        finally:
            painter.restore()

    def _draw_creature(
        self, painter: QPainter, rect: QRectF, creature: Creature, cs: float
    ) -> None:
        painter.save()
        try:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            color = faction_color(creature.faction)
            inset = max(2.0, cs * 0.15)
            circle = rect.adjusted(inset, inset, -inset, -inset)

            painter.setPen(QPen(QColor("#0f172a"), 1.5))
            painter.setBrush(color)
            painter.drawEllipse(circle)

            font = QFont(painter.font())
            font.setPixelSize(max(9, int(cs * 0.42)))
            font.setBold(True)
            painter.setFont(font)
            painter.setPen(QColor("#ffffff"))
            painter.drawText(circle, Qt.AlignmentFlag.AlignCenter, creature.name[0].upper())

            # Barra de vida sutil debajo
            max_hp = max(1, creature.species.header.health)
            hp_ratio = max(0.0, min(1.0, creature.health / max_hp))
            bar_h = max(2.0, cs * 0.1)
            bar_rect = QRectF(
                rect.left() + inset,
                rect.bottom() - bar_h - 1.5,
                max(2.0, (rect.width() - 2 * inset) * hp_ratio),
                bar_h,
            )
            hp_color = QColor("#22c55e") if hp_ratio > 0.5 else QColor("#f59e0b")
            if hp_ratio <= 0.25:
                hp_color = QColor("#ef4444")
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(hp_color)
            painter.drawRect(bar_rect)

            # Indicador si acaba de emitir un rugido en este tick
            if (
                any(r.x == creature.x and r.y == creature.y for r in self._world.current_roars)
                if self._world
                else False
            ):
                dot = QPointF(rect.right() - inset, rect.top() + inset)
                painter.setBrush(QColor("#fde047"))
                painter.drawEllipse(dot, max(2.0, cs * 0.1), max(2.0, cs * 0.1))
        finally:
            painter.restore()
