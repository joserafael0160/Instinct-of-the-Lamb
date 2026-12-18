"""Tests de CreatureLoader."""

from __future__ import annotations

from pathlib import Path

from iotl.core.catalogs import Catalogs
from iotl.core.loader.creature import CreatureLoader


class TestValid:
    def test_valid_ins(self, tmp_ins: Path, catalogs: Catalogs) -> None:
        result = CreatureLoader(catalogs).load(tmp_ins)
        assert result.ok
        assert result.item is not None
        assert result.item.header.creature == "Uruk"
        assert result.item.header.faction == "isengard"


class TestErrors:
    def test_missing_file(self, tmp_path: Path, catalogs: Catalogs) -> None:
        result = CreatureLoader(catalogs).load(tmp_path / "missing.ins")
        assert not result.ok

    def test_parse_error(self, tmp_path: Path, catalogs: Catalogs) -> None:
        p = tmp_path / "bad_parse.ins"
        p.write_text("not a header\n", encoding="utf-8")
        result = CreatureLoader(catalogs).load(p)
        assert not result.ok

    def test_semantic_error(self, tmp_path: Path, catalogs: Catalogs) -> None:
        p = tmp_path / "bad.ins"
        p.write_text(
            "creature X\nfaction Y\nhealth 10\nvision 3\nlifespan 100\nstart:\ngoto nowhere\n",
            encoding="utf-8",
        )
        result = CreatureLoader(catalogs).load(p)
        assert not result.ok
        assert any("inexistente" in e.message for e in result.errors)
