"""Tests de MapLoader."""

from __future__ import annotations

from pathlib import Path

from iotl.core.loader.map import MapData, MapLoader


class TestValid:
    def test_valid_map(self, tmp_map: Path) -> None:
        result = MapLoader().load(tmp_map)
        assert result.ok
        assert isinstance(result.item, MapData)
        assert result.item.name == "Plain with rocks"
        assert result.item.height == 3
        assert result.item.width == 4

    def test_map_without_spaces(self, tmp_path: Path) -> None:
        p = tmp_path / "compact.map"
        p.write_text("Compact\n....\n..#.\n....\n", encoding="utf-8")
        result = MapLoader().load(p)
        assert result.ok
        assert result.item is not None
        assert result.item.width == 4


class TestErrors:
    def test_missing_file(self, tmp_path: Path) -> None:
        result = MapLoader().load(tmp_path / "missing.map")
        assert not result.ok

    def test_uneven_rows_reports_exact_line(self, tmp_path: Path) -> None:
        p = tmp_path / "bad.map"
        p.write_text("Bad\n\n. . .\n. .\n", encoding="utf-8")
        result = MapLoader().load(p)
        assert not result.ok
        assert any("longitud" in e.message and e.line == 4 for e in result.errors)

    def test_multi_char_token_rejected(self, tmp_path: Path) -> None:
        p = tmp_path / "bad.map"
        p.write_text("Bad\n. .. .\n", encoding="utf-8")
        result = MapLoader().load(p)
        assert not result.ok

    def test_empty_file(self, tmp_path: Path) -> None:
        p = tmp_path / "empty.map"
        p.write_text("", encoding="utf-8")
        result = MapLoader().load(p)
        assert not result.ok

    def test_map_without_rows(self, tmp_path: Path) -> None:
        p = tmp_path / "only_name.map"
        p.write_text("Only Name\n", encoding="utf-8")
        result = MapLoader().load(p)
        assert not result.ok
