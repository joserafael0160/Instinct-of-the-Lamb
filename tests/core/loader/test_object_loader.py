"""Tests de ObjectLoader."""

from __future__ import annotations

from pathlib import Path

from iotl.core.loader.obj import ObjectLoader
from iotl.core.world.entities import WorldObject


class TestValid:
    def test_valid_object(self, tmp_ob: Path) -> None:
        result = ObjectLoader().load(tmp_ob)
        assert result.ok
        assert isinstance(result.item, WorldObject)
        assert result.item.name == "Rock"
        assert result.item.char == "#"
        assert result.item.resource_max == 100


class TestErrors:
    def test_missing_file(self, tmp_path: Path) -> None:
        result = ObjectLoader().load(tmp_path / "missing.ob")
        assert not result.ok

    def test_missing_key(self, tmp_path: Path) -> None:
        p = tmp_path / "bad.ob"
        p.write_text("object Rock\nchar #\n", encoding="utf-8")
        result = ObjectLoader().load(p)
        assert not result.ok
        assert any("resource_max" in e.message for e in result.errors)

    def test_invalid_values(self, tmp_path: Path) -> None:
        p = tmp_path / "bad.ob"
        p.write_text("object Rock\nchar ##\nresource_max 0\n", encoding="utf-8")
        result = ObjectLoader().load(p)
        assert not result.ok
        assert len(result.errors) == 2

    def test_non_int_resource_max(self, tmp_path: Path) -> None:
        p = tmp_path / "bad.ob"
        p.write_text("object Rock\nchar #\nresource_max abc\n", encoding="utf-8")
        result = ObjectLoader().load(p)
        assert not result.ok
        assert any("entero" in e.message for e in result.errors)
