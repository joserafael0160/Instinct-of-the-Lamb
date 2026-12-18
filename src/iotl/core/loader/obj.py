"""Loader de archivos .ob (objetos)."""

from __future__ import annotations

from pathlib import Path

from iotl.core.loader.base import LoadError, LoadResult
from iotl.core.loader.terrain import _parse_kv_line
from iotl.core.world.entities import WorldObject

_REQUIRED_KEYS = frozenset({"object", "char", "resource_max"})


class ObjectLoader:
    """Parsea un archivo .ob con la forma:

    object Rock
    char #
    resource_max 100
    """

    def load(self, path: Path) -> LoadResult[WorldObject]:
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
            if key == "resource_max":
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
        if resource_max <= 0:
            errors.append(
                LoadError(str(path), key_lines["resource_max"], "'resource_max' debe ser > 0")
            )
        if errors:
            return LoadResult(errors=errors)

        obj = WorldObject(
            x=0,
            y=0,
            name=str(values["object"]),
            char=char,
            resource_max=resource_max,
            reserve=resource_max,
        )
        return LoadResult(item=obj)
