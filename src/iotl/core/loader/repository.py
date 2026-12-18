"""Repository: carga completa de un directorio de datos."""

from __future__ import annotations

from pathlib import Path

from iotl.core.ast.species import Species
from iotl.core.catalogs import Catalogs
from iotl.core.loader.base import LoadError
from iotl.core.loader.creature import CreatureLoader
from iotl.core.loader.map import MapData, MapLoader, build_world
from iotl.core.loader.obj import ObjectLoader
from iotl.core.loader.terrain import TerrainLoader
from iotl.core.world.entities import Terrain, WorldObject
from iotl.core.world.world import World


class Repository:
    """Carga los archivos del repositorio y acumula errores.

    Tras cargar, expone:
    - terrains: dict[nombre -> Terrain]
    - objects: dict[nombre -> WorldObject]
    - maps: dict[nombre -> MapData]
    - species: dict[nombre -> Species]
    - errors: list[LoadError]

    Un archivo que falla no detiene la carga: se acumula el error y se sigue.
    """

    def __init__(self, catalogs: Catalogs) -> None:
        self.catalogs = catalogs
        self.terrains: dict[str, Terrain] = {}
        self.objects: dict[str, WorldObject] = {}
        self.maps: dict[str, MapData] = {}
        self.species: dict[str, Species] = {}
        self.errors: list[LoadError] = []
        self._terrains_by_char: dict[str, Terrain] = {}
        self._objects_by_char: dict[str, WorldObject] = {}

    @property
    def default_terrain(self) -> Terrain | None:
        """Primer terreno declarado (sección 3.3)."""
        return next(iter(self.terrains.values()), None)

    def load_all(self, base_dir: Path) -> None:
        """Carga terrains/, objects/, maps/, creatures/ en ese orden."""
        self._load_terrains(base_dir / "terrains")
        self._load_objects(base_dir / "objects")
        self._load_maps(base_dir / "maps")
        self._load_creatures(base_dir / "creatures")

    def create_world(self, map_name: str, seed: int | None = None) -> World:
        """Instancia un World a partir de un mapa cargado."""
        if map_name not in self.maps:
            raise KeyError(f"Mapa no encontrado: '{map_name}'")
        default = self.default_terrain
        if default is None:
            raise ValueError("No hay ningún terreno cargado para instanciar el mapa")
        return build_world(
            map_data=self.maps[map_name],
            terrains_by_char=self._terrains_by_char,
            objects_by_char=self._objects_by_char,
            default_terrain=default,
            seed=seed,
        )

    # --- Cada tipo ---

    def _char_conflict(self, char: str) -> str | None:
        if char in self._terrains_by_char:
            return f"terreno '{self._terrains_by_char[char].name}'"
        if char in self._objects_by_char:
            return f"objeto '{self._objects_by_char[char].name}'"
        return None

    def _load_terrains(self, dir_path: Path) -> None:
        loader = TerrainLoader()
        for path in _iter_files(dir_path, ".te"):
            result = loader.load(path)
            if not result.ok:
                self.errors.extend(result.errors)
                continue
            terrain = result.item
            assert terrain is not None
            if terrain.name in self.terrains:
                self.errors.append(LoadError(str(path), 0, f"Terreno duplicado: '{terrain.name}'"))
                continue
            conflict = self._char_conflict(terrain.char)
            if conflict is not None:
                self.errors.append(
                    LoadError(
                        str(path),
                        0,
                        f"El carácter {terrain.char!r} ya está usado por {conflict}",
                    )
                )
                continue
            self.terrains[terrain.name] = terrain
            self._terrains_by_char[terrain.char] = terrain

    def _load_objects(self, dir_path: Path) -> None:
        loader = ObjectLoader()
        for path in _iter_files(dir_path, ".ob"):
            result = loader.load(path)
            if not result.ok:
                self.errors.extend(result.errors)
                continue
            obj = result.item
            assert obj is not None
            if obj.name in self.objects:
                self.errors.append(LoadError(str(path), 0, f"Objeto duplicado: '{obj.name}'"))
                continue
            conflict = self._char_conflict(obj.char)
            if conflict is not None:
                self.errors.append(
                    LoadError(
                        str(path),
                        0,
                        f"El carácter {obj.char!r} ya está usado por {conflict}",
                    )
                )
                continue
            self.objects[obj.name] = obj
            self._objects_by_char[obj.char] = obj

    def _load_maps(self, dir_path: Path) -> None:
        loader = MapLoader()
        for path in _iter_files(dir_path, ".map"):
            result = loader.load(path)
            if not result.ok:
                self.errors.extend(result.errors)
                continue
            md = result.item
            assert md is not None
            if md.name in self.maps:
                self.errors.append(LoadError(str(path), 0, f"Mapa duplicado: '{md.name}'"))
                continue
            if self.default_terrain is None:
                self.errors.append(
                    LoadError(str(path), 0, "No hay ningún terreno declarado para cargar mapas")
                )
                continue
            map_errors = self._validate_map_chars(path, md)
            if map_errors:
                self.errors.extend(map_errors)
                continue
            self.maps[md.name] = md

    def _validate_map_chars(self, path: Path, md: MapData) -> list[LoadError]:
        known = set(self._terrains_by_char) | set(self._objects_by_char)
        errors: list[LoadError] = []
        row_lines = md.row_lines or tuple(range(2, len(md.rows) + 2))
        for line_no, row in zip(row_lines, md.rows, strict=True):
            for ch in row:
                if ch not in known:
                    errors.append(
                        LoadError(
                            str(path),
                            line_no,
                            f"Carácter de mapa desconocido: {ch!r}",
                        )
                    )
        return errors

    def _load_creatures(self, dir_path: Path) -> None:
        loader = CreatureLoader(self.catalogs)
        for path in _iter_files(dir_path, ".ins"):
            result = loader.load(path)
            if not result.ok:
                self.errors.extend(result.errors)
                continue
            sp = result.item
            assert sp is not None
            name = sp.header.creature
            if name in self.species:
                self.errors.append(LoadError(str(path), 0, f"Especie duplicada: '{name}'"))
            else:
                self.species[name] = sp


def _iter_files(dir_path: Path, suffix: str) -> list[Path]:
    if not dir_path.is_dir():
        return []
    return sorted(p for p in dir_path.iterdir() if p.suffix == suffix and p.is_file())
