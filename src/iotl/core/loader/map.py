"""Loader de archivos .map (mapas) y construcción de World."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from iotl.core.loader.base import LoadError, LoadResult
from iotl.core.world.entities import Terrain, WorldObject
from iotl.core.world.world import World


@dataclass(frozen=True)
class MapData:
    """Representación intermedia de un mapa: nombre + grid de chars + líneas."""

    name: str
    rows: list[list[str]]
    row_lines: tuple[int, ...] = ()

    @property
    def width(self) -> int:
        return len(self.rows[0]) if self.rows else 0

    @property
    def height(self) -> int:
        return len(self.rows)


class MapLoader:
    """Parsea un archivo .map con la forma:

        Plain with rocks
        . . . . . . . . . .
        . . . . . . . . . .
        . . . # . . . . . .
        . . . . . . . . . .

    La primera línea no vacía es el nombre. Las siguientes son filas.
    Cada fila puede venir con espacios entre chars o sin ellos.
    """

    def load(self, path: Path) -> LoadResult[MapData]:
        errors: list[LoadError] = []
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except OSError as e:
            errors.append(LoadError(str(path), 0, f"No se pudo leer: {e}"))
            return LoadResult(errors=errors)

        non_empty = [(i + 1, ln) for i, ln in enumerate(lines) if ln.strip()]
        if not non_empty:
            errors.append(LoadError(str(path), 0, "Archivo vacío"))
            return LoadResult(errors=errors)

        _, name_line = non_empty[0]
        name = name_line.strip()

        rows: list[list[str]] = []
        row_lines: list[int] = []
        for line_no, raw in non_empty[1:]:
            row = self._parse_row(raw)
            if row is None:
                errors.append(LoadError(str(path), line_no, f"Fila inválida: {raw!r}"))
                continue
            rows.append(row)
            row_lines.append(line_no)

        if errors:
            return LoadResult(errors=errors)

        if not rows:
            errors.append(LoadError(str(path), 0, "Mapa sin filas"))
            return LoadResult(errors=errors)

        width = len(rows[0])
        for line_no, row in zip(row_lines, rows, strict=True):
            if len(row) != width:
                errors.append(
                    LoadError(
                        str(path),
                        line_no,
                        f"Fila de longitud {len(row)}, se esperaba {width}",
                    )
                )
        if errors:
            return LoadResult(errors=errors)

        return LoadResult(item=MapData(name=name, rows=rows, row_lines=tuple(row_lines)))

    @staticmethod
    def _parse_row(raw: str) -> list[str] | None:
        """Una fila puede venir con espacios o sin ellos."""
        stripped = raw.strip()
        if not stripped:
            return None
        tokens = stripped.split() if " " in stripped or "\t" in stripped else list(stripped)
        for t in tokens:
            if len(t) != 1:
                return None
        return tokens


def build_world(
    map_data: MapData,
    terrains_by_char: dict[str, Terrain],
    objects_by_char: dict[str, WorldObject],
    default_terrain: Terrain,
    seed: int | None = None,
) -> World:
    """Construye un World completo a partir de un MapData validado.

    Regla (sección 3.3): si un carácter pertenece a un objeto, la celda lleva
    ese objeto sobre el primer terreno declarado (default_terrain).
    """
    world = World(
        width=map_data.width,
        height=map_data.height,
        default_terrain=default_terrain,
        seed=seed,
    )
    for y, row in enumerate(map_data.rows):
        for x, ch in enumerate(row):
            cell = world.get_cell(x, y)
            assert cell is not None
            if ch in terrains_by_char:
                tmpl = terrains_by_char[ch]
                cell.terrain = Terrain(
                    x=x,
                    y=y,
                    name=tmpl.name,
                    char=tmpl.char,
                    resource_max=tmpl.resource_max,
                    regen=tmpl.regen,
                    reserve=tmpl.resource_max,
                )
            elif ch in objects_by_char:
                obj_tmpl = objects_by_char[ch]
                world.place_object(
                    WorldObject(
                        x=x,
                        y=y,
                        name=obj_tmpl.name,
                        char=obj_tmpl.char,
                        resource_max=obj_tmpl.resource_max,
                        reserve=obj_tmpl.resource_max,
                    )
                )
            else:
                raise ValueError(f"Carácter de mapa no registrado: {ch!r} en ({x}, {y})")
    return world
