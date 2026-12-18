"""Ventana principal de Instinct of the Lamb (modos Preparación y Simulación)."""

from __future__ import annotations

from collections import Counter

from PySide6.QtCore import Qt, Slot
from PySide6.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListView,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from iotl.core.loader import Repository
from iotl.ui.canvas import WorldCanvas
from iotl.ui.controller import SPEED_OPTIONS, AppMode, SimulationController
from iotl.ui.dialogs import LoadErrorsDialog
from iotl.ui.log_model import LogFilterProxyModel, LogListModel

_APP_QSS = """
QMainWindow, QWidget {
    background-color: #111827;
    color: #e5e7eb;
    font-family: "Segoe UI", sans-serif;
    font-size: 13px;
}
QGroupBox {
    border: 1px solid #374151;
    border-radius: 6px;
    margin-top: 8px;
    padding-top: 10px;
    font-weight: bold;
    color: #93c5fd;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 10px;
    padding: 0 4px;
}
QPushButton {
    background-color: #1f2937;
    border: 1px solid #4b5563;
    border-radius: 4px;
    padding: 5px 10px;
    color: #f3f4f6;
}
QPushButton:hover { background-color: #374151; }
QPushButton:disabled { color: #6b7280; background-color: #111827; }
QPushButton:checked {
    background-color: #2563eb;
    border-color: #60a5fa;
    color: #ffffff;
}
QComboBox, QSpinBox, QLineEdit, QListWidget, QListView {
    background-color: #1f2937;
    border: 1px solid #374151;
    border-radius: 4px;
    padding: 4px;
}
"""


class MainWindow(QMainWindow):
    """Ventana principal: Preparación <-> Simulación."""

    def __init__(self, controller: SimulationController, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.controller = controller
        self.setWindowTitle("Instinct of the Lamb")
        self.resize(1180, 760)
        self.setStyleSheet(_APP_QSS)

        self.log_model = LogListModel()
        self.log_proxy = LogFilterProxyModel()
        self.log_proxy.setSourceModel(self.log_model)

        self._build_ui()
        self._connect_signals()
        self._load_initial_state()

    # --- Construcción de UI ---

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        root_layout = QVBoxLayout(central)
        root_layout.setContentsMargins(10, 8, 10, 8)
        root_layout.setSpacing(8)

        # Barra superior
        header = QHBoxLayout()
        self.mode_label = QLabel("MODO: PREPARACIÓN")
        self.mode_label.setStyleSheet("font-weight: bold; color: #38bdf8; font-size: 14px;")
        self.tick_label = QLabel("Tick: 0")
        self.alive_label = QLabel("Vivas: 0")
        self.errors_btn = QPushButton(f"Errores de carga ({len(self.controller.repo.errors)})")
        header.addWidget(self.mode_label)
        header.addStretch()
        header.addWidget(self.tick_label)
        header.addSpacing(14)
        header.addWidget(self.alive_label)
        header.addSpacing(14)
        header.addWidget(self.errors_btn)
        root_layout.addLayout(header)

        # Splitter principal (arriba: panel izq + centro/der; abajo: logs)
        v_split = QSplitter(Qt.Orientation.Vertical)
        top_widget = QWidget()
        top_layout = QHBoxLayout(top_widget)
        top_layout.setContentsMargins(0, 0, 0, 0)

        # Panel izquierdo
        left_panel = QWidget()
        left_panel.setFixedWidth(290)
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)

        self.prep_group = QGroupBox("Preparación")
        prep_layout = QVBoxLayout(self.prep_group)

        prep_layout.addWidget(QLabel("Mapa:"))
        self.map_combo = QComboBox()
        prep_layout.addWidget(self.map_combo)

        seed_row = QHBoxLayout()
        seed_row.addWidget(QLabel("Semilla:"))
        self.seed_spin = QSpinBox()
        self.seed_spin.setRange(0, 999_999_999)
        self.seed_spin.setValue(self.controller.seed)
        seed_row.addWidget(self.seed_spin)
        prep_layout.addLayout(seed_row)

        prep_layout.addWidget(QLabel("Especie a colocar (clic izq. coloca / der. quita):"))
        self.species_list = QListWidget()
        prep_layout.addWidget(self.species_list)

        self.species_info_label = QLabel("Selecciona una especie")
        self.species_info_label.setWordWrap(True)
        self.species_info_label.setStyleSheet("color: #9ca3af; font-size: 12px;")
        prep_layout.addWidget(self.species_info_label)

        btn_row = QHBoxLayout()
        self.undo_btn = QPushButton("Deshacer")
        self.clear_btn = QPushButton("Limpiar")
        btn_row.addWidget(self.undo_btn)
        btn_row.addWidget(self.clear_btn)
        prep_layout.addLayout(btn_row)

        self.start_btn = QPushButton("▶ Empezar simulación")
        self.start_btn.setStyleSheet(
            "background-color: #16a34a; border-color: #22c55e; font-weight: bold; padding: 8px;"
        )
        prep_layout.addWidget(self.start_btn)
        left_layout.addWidget(self.prep_group)

        # Panel resumen / población e info de celda
        self.stats_group = QGroupBox("Estado del mundo")
        stats_layout = QVBoxLayout(self.stats_group)
        self.population_list = QListWidget()
        self.cell_info_label = QLabel("Clic en una casilla para ver detalles")
        self.cell_info_label.setWordWrap(True)
        self.cell_info_label.setStyleSheet("color: #cbd5e1; font-size: 12px;")
        stats_layout.addWidget(self.population_list)
        stats_layout.addWidget(self.cell_info_label)
        left_layout.addWidget(self.stats_group)

        top_layout.addWidget(left_panel)

        # Centro: controles de tiempo + canvas
        center_panel = QWidget()
        center_layout = QVBoxLayout(center_panel)
        center_layout.setContentsMargins(0, 0, 0, 0)

        controls = QHBoxLayout()
        self.play_btn = QPushButton("▶ Play")
        self.step_btn = QPushButton("⏭ 1 Tick")
        controls.addWidget(self.play_btn)
        controls.addWidget(self.step_btn)
        controls.addSpacing(12)
        controls.addWidget(QLabel("Velocidad:"))

        self.speed_group = QButtonGroup(self)
        self.speed_buttons: dict[int, QPushButton] = {}
        for tps in SPEED_OPTIONS:
            btn = QPushButton(f"{tps} TPS")
            btn.setCheckable(True)
            if tps == self.controller.tps:
                btn.setChecked(True)
            self.speed_group.addButton(btn, tps)
            self.speed_buttons[tps] = btn
            controls.addWidget(btn)

        controls.addStretch()
        self.reset_btn = QPushButton("🔄 Reiniciar")
        controls.addWidget(self.reset_btn)
        center_layout.addLayout(controls)

        self.canvas = WorldCanvas()
        center_layout.addWidget(self.canvas, stretch=1)
        top_layout.addWidget(center_panel, stretch=1)

        v_split.addWidget(top_widget)

        # Panel inferior: Logs
        log_group = QGroupBox("Registro (Logs)")
        log_layout = QVBoxLayout(log_group)
        filter_row = QHBoxLayout()
        filter_row.addWidget(QLabel("Filtro:"))
        self.log_filter_combo = QComboBox()
        self.log_filter_combo.addItem("Todos", "all")
        self.log_filter_combo.addItem("Errores", "errors")
        self.log_filter_combo.addItem("Muertes", "death")
        self.log_filter_combo.addItem("Acciones", "action")
        filter_row.addWidget(self.log_filter_combo)

        self.log_search = QLineEdit()
        self.log_search.setPlaceholderText("Buscar en logs...")
        filter_row.addWidget(self.log_search, stretch=1)
        log_layout.addLayout(filter_row)

        self.log_view = QListView()
        self.log_view.setModel(self.log_proxy)
        log_layout.addWidget(self.log_view)
        v_split.addWidget(log_group)
        v_split.setSizes([540, 200])

        root_layout.addWidget(v_split, stretch=1)

        self.statusBar().showMessage("Listo")

    def _connect_signals(self) -> None:
        self.errors_btn.clicked.connect(self._show_load_errors)
        self.map_combo.currentTextChanged.connect(self.controller.select_map)
        self.seed_spin.valueChanged.connect(self.controller.set_seed)
        self.species_list.currentItemChanged.connect(self._on_species_selected)
        self.undo_btn.clicked.connect(self.controller.undo_last_placement)
        self.clear_btn.clicked.connect(self.controller.clear_placements)
        self.start_btn.clicked.connect(self.controller.start_simulation)

        self.play_btn.clicked.connect(self.controller.toggle_play)
        self.step_btn.clicked.connect(self.controller.step_once)
        self.speed_group.idClicked.connect(self.controller.set_speed)
        self.reset_btn.clicked.connect(self._on_reset_clicked)

        self.canvas.cell_clicked.connect(self._on_cell_clicked)
        self.canvas.cell_right_clicked.connect(self._on_cell_right_clicked)

        self.log_filter_combo.currentIndexChanged.connect(self._on_log_filter_changed)
        self.log_search.textChanged.connect(self.log_proxy.set_search_text)

        self.controller.world_changed.connect(self._refresh_world_view)
        self.controller.mode_changed.connect(self._on_mode_changed)
        self.controller.tick_updated.connect(self._on_tick_updated)
        self.controller.running_changed.connect(self._on_running_changed)
        self.controller.logs_added.connect(self._on_logs_added)
        self.controller.status_message.connect(self.statusBar().showMessage)

    def _load_initial_state(self) -> None:
        repo: Repository = self.controller.repo
        for map_name in repo.maps:
            self.map_combo.addItem(map_name)
        for sp_name in repo.species:
            self.species_list.addItem(sp_name)
        if self.species_list.count() > 0:
            self.species_list.setCurrentRow(0)

        # Registrar errores de carga iniciales en el log
        if repo.errors:
            self.log_model.append_lines([f"[ERROR CARGA] {err}" for err in repo.errors])
        self.log_model.append_lines(
            [
                f"[Info] Cargados {len(repo.terrains)} terrenos, {len(repo.objects)} objetos, "
                f"{len(repo.maps)} mapas, {len(repo.species)} especies"
            ]
        )

        self._on_mode_changed(self.controller.mode.value)
        self._refresh_world_view()

    # --- Slots ---

    @Slot()
    def _show_load_errors(self) -> None:
        dlg = LoadErrorsDialog(self.controller.repo, self)
        dlg.exec()

    @Slot(QListWidgetItem, QListWidgetItem)
    def _on_species_selected(
        self, current: QListWidgetItem | None, _previous: QListWidgetItem | None
    ) -> None:
        if current is None:
            self.species_info_label.setText("Sin especie seleccionada")
            return
        sp = self.controller.repo.species.get(current.text())
        if sp is None:
            return
        h = sp.header
        self.species_info_label.setText(
            f"Facción: {h.faction} | Vida: {h.health} | Visión: {h.vision} | Edad máx: {h.lifespan}"
        )

    @Slot(int, int)
    def _on_cell_clicked(self, x: int, y: int) -> None:
        if self.controller.mode == AppMode.PREPARATION:
            item = self.species_list.currentItem()
            if item is not None:
                self.controller.place_creature(item.text(), x, y)
        self._update_cell_info(x, y)

    @Slot(int, int)
    def _on_cell_right_clicked(self, x: int, y: int) -> None:
        if self.controller.mode == AppMode.PREPARATION:
            self.controller.remove_creature_at(x, y)
            self._update_cell_info(x, y)

    @Slot()
    def _on_reset_clicked(self) -> None:
        if self.controller.mode != AppMode.SIMULATION:
            return
        answer = QMessageBox.question(
            self,
            "Reiniciar simulación",
            "Se perderá el avance actual y se volverá a Preparación "
            "conservando mapa, colocaciones y semilla. ¿Continuar?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if answer == QMessageBox.StandardButton.Yes:
            self.controller.reset_to_preparation()

    @Slot()
    def _refresh_world_view(self) -> None:
        world = self.controller.world
        self.canvas.set_world(world)
        self.population_list.clear()
        if world is None:
            return
        counts = Counter(f"{c.name} ({c.faction})" for c in world.creatures())
        for label, count in sorted(counts.items()):
            self.population_list.addItem(f"{label}: {count}")

    @Slot(str)
    def _on_mode_changed(self, mode_value: str) -> None:
        is_prep = mode_value == AppMode.PREPARATION.value
        self.mode_label.setText("MODO: PREPARACIÓN" if is_prep else "MODO: SIMULACIÓN")

        # Controles de preparación solo activos en Preparación (sección 4.1.3)
        self.map_combo.setEnabled(is_prep)
        self.seed_spin.setEnabled(is_prep)
        self.species_list.setEnabled(is_prep)
        self.undo_btn.setEnabled(is_prep)
        self.clear_btn.setEnabled(is_prep)
        self.start_btn.setEnabled(is_prep and self.controller.selected_map is not None)

        # Controles de tiempo solo activos en Simulación
        self.play_btn.setEnabled(not is_prep)
        self.step_btn.setEnabled(not is_prep)
        self.reset_btn.setEnabled(not is_prep)
        for btn in self.speed_buttons.values():
            btn.setEnabled(not is_prep)

    @Slot(int, int)
    def _on_tick_updated(self, tick: int, alive: int) -> None:
        self.tick_label.setText(f"Tick: {tick}")
        self.alive_label.setText(f"Vivas: {alive}")

    @Slot(bool)
    def _on_running_changed(self, running: bool) -> None:
        self.play_btn.setText("⏸ Pausa" if running else "▶ Play")

    @Slot(list)
    def _on_logs_added(self, lines: list[str]) -> None:
        self.log_model.append_lines(lines)
        self.log_view.scrollToBottom()

    @Slot(int)
    def _on_log_filter_changed(self, _index: int) -> None:
        cat = str(self.log_filter_combo.currentData())
        self.log_proxy.set_category_filter(cat)

    def _update_cell_info(self, x: int, y: int) -> None:
        world = self.controller.world
        if world is None:
            return
        cell = world.get_cell(x, y)
        if cell is None:
            return
        lines = [
            f"Celda ({x}, {y})",
            f"Terreno: {cell.terrain.name} ({cell.terrain.reserve}/{cell.terrain.resource_max})",
        ]
        if cell.object is not None:
            lines.append(
                f"Objeto: {cell.object.name} ({cell.object.reserve}/{cell.object.resource_max})"
            )
        if cell.creature is not None:
            c = cell.creature
            lines.append(
                f"Criatura: {c.name} [{c.faction}] | HP: {c.health} | Edad: {c.age}/{c.lifespan}"
            )
        self.cell_info_label.setText("\n".join(lines))
