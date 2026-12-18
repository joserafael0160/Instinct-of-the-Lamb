"""Loader de archivos .te (terrenos)."""

from __future__ import annotations

from pathlib import Path

from iotl.core.loader.base import LoadError, LoadResult
from iotl.core.world.entities import Terrain

_REQUIRED_KEYS = frozenset({"terrain", "char", "resource_max", "regen"})


def _parse_kv_line(raw: str) -> tuple[str, str] | None:
    """Extrae (key, value) respetando comentarios '#' salvo como valor de 'char'."""
    stripped = raw.strip()
    if not stripped or stripped.startswith("#"):
        return None
    parts = stripped.split()
    if parts[0] == "char":
        if len(parts) < 2 or (len(parts) > 2 and not parts[2].startswith("#")):
            raise ValueError(stripped)
        return "char", parts[1]

    no_comment = raw.split("#", 1)[0].strip()
    kv = no_comment.split()
    if len(kv) != 2:
        raise ValueError(no_comment)
    return kv[0], kv[1]


class TerrainLoader:
    """Parsea un archivo .te con la forma:

    terrain Grass
    char .
    resource_max 100
    regen 2
    """

    def load(self, path: Path) -> LoadResult[Terrain]:
        errors: list[LoadError] = []
        values: dict[str, str | int] = {}
        key_lines: dict[str, int] = {}

        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except OSError as e:
            errors.append(LoadError(str(path), 0, f"No se pudo leer: {e}"))
            return LoadResult(errors=errors)

        for line_no, raw in enumerate(lines, start=1):
            try:
                parsed = _parse_kv_line(raw)
            except ValueError as e:
                errors.append(
                    LoadError(
                        str(path), line_no, f"Se esperaba 'key value', se encontró: {str(e)!r}"
                    )
                )
                continue
            if parsed is None:
                continue
            key, value = parsed
            if key not in _REQUIRED_KEYS:
                errors.append(LoadError(str(path), line_no, f"Clave desconocida: '{key}'"))
                continue
            if key in values:
                errors.append(LoadError(str(path), line_no, f"Clave duplicada: '{key}'"))
                continue
            key_lines[key] = line_no
            if key in ("resource_max", "regen"):
                try:
                    values[key] = int(value)
                except ValueError:
                    errors.append(
                        LoadError(
                            str(path),
                            line_no,
                            f"'{key}' debe ser entero, se encontró: {value!r}",
                        )
                    )
            else:
                values[key] = value

        missing = _REQUIRED_KEYS - set(values.keys())
        if missing:
            errors.append(LoadError(str(path), 0, f"Faltan claves: {sorted(missing)}"))
            return LoadResult(errors=errors)

        if errors:
            return LoadResult(errors=errors)

        char = str(values["char"])
        if len(char) != 1:
            errors.append(
                LoadError(
                    str(path),
                    key_lines["char"],
                    f"'char' debe ser 1 carácter, se encontró: {char!r}",
                )
            )

        resource_max = int(values["resource_max"])
        regen = int(values["regen"])
        if resource_max <= 0:
            errors.append(
                LoadError(str(path), key_lines["resource_max"], "'resource_max' debe ser > 0")
            )
        if regen < 0:
            errors.append(LoadError(str(path), key_lines["regen"], "'regen' debe ser >= 0"))
        if errors:
            return LoadResult(errors=errors)

        terrain = Terrain(
            x=0,
            y=0,
            name=str(values["terrain"]),
            char=char,
            resource_max=resource_max,
            regen=regen,
            reserve=resource_max,
        )
        return LoadResult(item=terrain)
