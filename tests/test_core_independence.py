"""Verifica que el núcleo no dependa de PySide6.

Este test es la garantía de que la simulación puede correr sin UI,
requisito del enunciado ("Al simulador le da igual si hay o no interfaz").
"""

from __future__ import annotations

from pathlib import Path

import pytest

CORE_DIR = Path(__file__).resolve().parent.parent / "src" / "iotl" / "core"


def test_core_dir_exists() -> None:
    assert CORE_DIR.is_dir(), f"No existe {CORE_DIR}"


@pytest.mark.parametrize(
    "py_file",
    sorted(CORE_DIR.rglob("*.py")) if CORE_DIR.is_dir() else [],
    ids=lambda p: str(p.relative_to(CORE_DIR)),
)
def test_core_file_does_not_import_pyside(py_file: Path) -> None:
    content = py_file.read_text(encoding="utf-8")
    assert "PySide6" not in content, f"{py_file} importa PySide6"
    assert "from PySide" not in content, f"{py_file} importa PySide"
