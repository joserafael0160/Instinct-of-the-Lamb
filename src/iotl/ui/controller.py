"""Controlador de sesión: conecta la UI PySide6 con Repository, World y Simulator."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from PySide6.QtCore import QObject, QTimer, Signal, Slot

from iotl.core.ast.species import Species
from iotl.core.catalogs import Catalogs
from iotl.core.loader import Repository
from iotl.core.simulation import Simulator, TickResult
from iotl.core.world.world import World

SPEED_OPTIONS: tuple[int, ...] = (2, 10, 30)


class AppMode(StrEnum):
    """Modos explícitos de la aplicación (sección 4.1)."""

    PREPARATION = "preparation"
    SIMULATION = "simulation"


@dataclass(frozen=True, slots=True)
class PlacementRecord:
    """Colocación inicial recordada para poder reiniciar con el mismo escenario."""

    species_name: str
    faction: str
    x: int
    y: int


class SimulationController(QObject):
    """Controla preparación, ejecución por ticks, velocidades y reinicio."""

    world_changed = Signal()
    mode_changed = Signal(str)
    logs_added = Signal(list)
    tick_updated = Signal(int, int)
    running_changed = Signal(bool)
    status_message = Signal(str)

    def __init__(
        self,
        repo: Repository,
        catalogs: Catalogs,
        seed: int = 42,
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self.repo = repo
        self.catalogs = catalogs
        self.seed = seed
        self.mode = AppMode.PREPARATION
        self.tps: int = SPEED_OPTIONS[0]
        self.selected_map: str | None = next(iter(repo.maps), None)
        self.placements: list[PlacementRecord] = []
        self.world: World | None = None
        self.simulator: Simulator | None = None
        self._last_log_idx = 0

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._on_timer_tick)

        if self.selected_map is not None:
            self._rebuild_preview_world()

    @property
    def is_running(self) -> bool:
        return self._timer.isActive()

    # --- Preparación ---

    @Slot(str)
    def select_map(self, map_name: str) -> None:
        if self.mode != AppMode.PREPARATION:
            return
        if map_name not in self.repo.maps:
            return
        self.selected_map = map_name
        self.placements.clear()
        self._rebuild_preview_world()
        self.status_message.emit(f"Mapa seleccionado: {map_name}")

    @Slot(int)
    def set_seed(self, seed: int) -> None:
        if self.mode != AppMode.PREPARATION:
            return
        self.seed = seed
        self._rebuild_preview_world()
        self.status_message.emit(f"Semilla fijada en {seed}")

    def place_creature(
        self,
        species_name: str,
        x: int,
        y: int,
        faction: str | None = None,
    ) -> bool:
        """Coloca una criatura en preparación. Devuelve True si se colocó."""
        if self.mode != AppMode.PREPARATION or self.world is None:
            return False
        species = self.repo.species.get(species_name)
        if species is None:
            return False
        cell = self.world.get_cell(x, y)
        if cell is None or not cell.is_empty():
            self.status_message.emit(
                f"No se puede colocar en ({x}, {y}): casilla ocupada o inválida"
            )
            return False

        resolved_faction = faction or species.header.faction
        self.world.spawn_creature(species=species, faction=resolved_faction, x=x, y=y)
        self.placements.append(
            PlacementRecord(species_name=species_name, faction=resolved_faction, x=x, y=y)
        )
        self.world_changed.emit()
        self.tick_updated.emit(0, self.world.total_creatures())
        self.status_message.emit(f"Colocado {species_name} ({resolved_faction}) en ({x}, {y})")
        return True

    def remove_creature_at(self, x: int, y: int) -> bool:
        """Quita una criatura colocada en preparación."""
        if self.mode != AppMode.PREPARATION or self.world is None:
            return False
        cell = self.world.get_cell(x, y)
        if cell is None or cell.creature is None:
            return False
        removed = cell.remove_creature()
        self.placements = [p for p in self.placements if not (p.x == x and p.y == y)]
        self.world_changed.emit()
        self.tick_updated.emit(0, self.world.total_creatures())
        if removed is not None:
            self.status_message.emit(f"Quitado {removed.name} de ({x}, {y})")
        return True

    @Slot()
    def undo_last_placement(self) -> bool:
        if self.mode != AppMode.PREPARATION or not self.placements:
            return False
        last = self.placements.pop()
        self._rebuild_preview_world()
        self.status_message.emit(
            f"Deshecha colocación de {last.species_name} en ({last.x}, {last.y})"
        )
        return True

    @Slot()
    def clear_placements(self) -> None:
        if self.mode != AppMode.PREPARATION:
            return
        self.placements.clear()
        self._rebuild_preview_world()
        self.status_message.emit("Colocaciones limpiadas")

    # --- Transiciones de modo ---

    @Slot()
    def start_simulation(self) -> bool:
        """Inicia la simulación desde el escenario preparado."""
        if self.mode != AppMode.PREPARATION or self.selected_map is None:
            return False
        world = self._build_world_from_placements()
        if world is None:
            return False
        self.world = world
        self.simulator = Simulator(world, self.catalogs)
        self._last_log_idx = 0
        self.mode = AppMode.SIMULATION
        self.mode_changed.emit(self.mode.value)
        self.world_changed.emit()
        self.tick_updated.emit(world.tick, world.total_creatures())
        self.logs_added.emit(
            [f"[Info] Simulación iniciada: mapa '{self.selected_map}', semilla {self.seed}"]
        )
        self.play()
        return True

    @Slot()
    def reset_to_preparation(self) -> None:
        """Detiene la simulación y vuelve a preparación conservando semilla y colocaciones."""
        self.pause()
        self.simulator = None
        self.mode = AppMode.PREPARATION
        self._rebuild_preview_world()
        self.mode_changed.emit(self.mode.value)
        self.logs_added.emit(["[Info] Simulación reiniciada a preparación"])
        self.status_message.emit("Vuelta a preparación (semilla y colocaciones conservadas)")

    # --- Controles de tiempo ---

    @Slot()
    def play(self) -> None:
        if self.mode != AppMode.SIMULATION:
            return
        interval_ms = max(1, round(1000 / self.tps))
        self._timer.start(interval_ms)
        self.running_changed.emit(True)

    @Slot()
    def pause(self) -> None:
        if self._timer.isActive():
            self._timer.stop()
        self.running_changed.emit(False)

    @Slot()
    def toggle_play(self) -> None:
        if self.is_running:
            self.pause()
        else:
            self.play()

    @Slot(int)
    def set_speed(self, tps: int) -> None:
        if tps <= 0:
            return
        self.tps = tps
        if self._timer.isActive():
            self._timer.setInterval(max(1, round(1000 / self.tps)))
        self.status_message.emit(f"Velocidad: {tps} ticks/s")

    @Slot()
    def step_once(self) -> TickResult | None:
        if self.mode != AppMode.SIMULATION or self.simulator is None or self.world is None:
            return None
        result = self.simulator.step()
        new_logs = self.world.log[self._last_log_idx :]
        self._last_log_idx = len(self.world.log)
        if new_logs:
            self.logs_added.emit(new_logs)
        self.world_changed.emit()
        self.tick_updated.emit(result.tick, result.alive_count)
        return result

    @Slot()
    def _on_timer_tick(self) -> None:
        self.step_once()

    # --- Internos ---

    def _rebuild_preview_world(self) -> None:
        world = self._build_world_from_placements()
        self.world = world
        self.world_changed.emit()
        alive = world.total_creatures() if world is not None else 0
        self.tick_updated.emit(0, alive)

    def _build_world_from_placements(self) -> World | None:
        if self.selected_map is None or self.selected_map not in self.repo.maps:
            return None
        world = self.repo.create_world(self.selected_map, seed=self.seed)
        valid_placements: list[PlacementRecord] = []
        for p in self.placements:
            species: Species | None = self.repo.species.get(p.species_name)
            if species is None:
                continue
            cell = world.get_cell(p.x, p.y)
            if cell is not None and cell.is_empty():
                world.spawn_creature(species=species, faction=p.faction, x=p.x, y=p.y)
                valid_placements.append(p)
        self.placements = valid_placements
        return world
