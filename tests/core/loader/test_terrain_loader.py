"""Tests de TerrainLoader."""

from __future__ import annotations

from pathlib import Path

from iotl.core.loader.terrain import TerrainLoader
from iotl.core.world.entities import Terrain


class TestValid:
    def test_valid_terrain(self, tmp_te: Path) -> None:
        result = TerrainLoader().load(tmp_te)
        assert result.ok
        assert isinstance(result.item, Terrain)
        assert result.item.name == "Grass"
        assert result.item.char == "."
        assert result.item.resource_max == 100
        assert result.item.regen == 2
        assert result.item.reserve == 100


class TestErrors:
    def test_missing_file(self, tmp_path: Path) -> None:
        result = TerrainLoader().load(tmp_path / "nope.te")
        assert not result.ok

    def test_missing_key(self, tmp_path: Path) -> None:
        p = tmp_path / "bad.te"
        p.write_text("terrain Grass\nchar .\nresource_max 100\n", encoding="utf-8")
        result = TerrainLoader().load(p)
        assert not result.ok
        assert any("regen" in e.message for e in result.errors)

    def test_duplicate_key(self, tmp_path: Path) -> None:
        p = tmp_path / "bad.te"
        p.write_text(
            "terrain Grass\nchar .\nresource_max 100\nregen 2\nregen 3\n",
            encoding="utf-8",
        )
        result = TerrainLoader().load(p)
        assert not result.ok
        assert any("duplicada" in e.message.lower() for e in result.errors)

    def test_unknown_key_and_bad_line(self, tmp_path: Path) -> None:
        p = tmp_path / "bad.te"
        p.write_text(
            "terrain Grass\nchar .\nresource_max 100\nregen 2\nextra foo\njust_one_token\n",
            encoding="utf-8",
        )
        result = TerrainLoader().load(p)
        assert not result.ok
        assert len(result.errors) == 2

    def test_invalid_regen(self, tmp_path: Path) -> None:
        p = tmp_path / "bad.te"
        p.write_text(
            "terrain Grass\nchar .\nresource_max 100\nregen abc\n",
            encoding="utf-8",
        )
        result = TerrainLoader().load(p)
        assert not result.ok
        assert any("entero" in e.message for e in result.errors)

    def test_char_too_long_reports_line(self, tmp_path: Path) -> None:
        p = tmp_path / "bad.te"
        p.write_text(
            "terrain Grass\nchar ab\nresource_max 100\nregen 2\n",
            encoding="utf-8",
        )
        result = TerrainLoader().load(p)
        assert not result.ok
        assert result.errors[0].line == 2

    def test_zero_resource_max_and_negative_regen(self, tmp_path: Path) -> None:
        p = tmp_path / "bad.te"
        p.write_text(
            "terrain Grass\nchar .\nresource_max 0\nregen -1\n",
            encoding="utf-8",
        )
        result = TerrainLoader().load(p)
        assert not result.ok
        assert len(result.errors) == 2
