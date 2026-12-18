"""Base del loader: errores y resultado genérico de carga."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class LoadError:
    """Un error de carga con su archivo y línea."""

    file: str
    line: int
    message: str

    def __str__(self) -> str:
        return f"{self.file}:{self.line}: {self.message}"


@dataclass
class LoadResult[T]:
    """Resultado de cargar un archivo: éxito (item) o errores."""

    item: T | None = None
    errors: list[LoadError] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return self.item is not None and not self.errors
