"""Loader de archivos .ins (especies)."""

from __future__ import annotations

from pathlib import Path

from iotl.core.ast.species import Species
from iotl.core.catalogs import Catalogs
from iotl.core.errors import InstinctError
from iotl.core.loader.base import LoadError, LoadResult
from iotl.core.parser.program import ProgramParser
from iotl.core.semantic import check_semantics


class CreatureLoader:
    """Carga un .ins, lo parsea y lo valida semánticamente."""

    def __init__(self, catalogs: Catalogs) -> None:
        self.catalogs = catalogs

    def load(self, path: Path) -> LoadResult[Species]:
        try:
            source = path.read_text(encoding="utf-8")
        except OSError as e:
            return LoadResult(errors=[LoadError(str(path), 0, f"No se pudo leer: {e}")])

        try:
            species = ProgramParser(source, self.catalogs).parse()
        except InstinctError as e:
            return LoadResult(errors=[LoadError(str(path), e.line, e.message)])

        semantic_errors = check_semantics(species, self.catalogs)
        if semantic_errors:
            return LoadResult(
                errors=[LoadError(str(path), err.line, err.message) for err in semantic_errors]
            )

        return LoadResult(item=species)
