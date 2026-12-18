"""Tests del Repository."""

from __future__ import annotations

from pathlib import Path

import pytest

from iotl.core.catalogs import Catalogs
from iotl.core.loader.base import LoadError
from iotl.core.loader.repository import Repository


def write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


class TestLoadAll:
    def test_loads_everything_and_creates_world(self, tmp_path: Path, catalogs: Catalogs) -> None:
        write(
            tmp_path / "terrains" / "grass.te",
            "terrain Grass\nchar .\nresource_max 100\nregen 2\n",
        )
        write(
            tmp_path / "objects" / "rock.ob",
            "object Rock\nchar #\nresource_max 100\n",
        )
        write(
            tmp_path / "maps" / "plain.map",
            "Plain\n. .\n. #\n",
        )
        write(
            tmp_path / "creatures" / "uruk.ins",
            "creature Uruk\nfaction isengard\nhealth 80\nvision 6\nlifespan 400\nstart:\nwait(1)\n",
        )

        repo = Repository(catalogs)
        repo.load_all(tmp_path)
        assert "Grass" in repo.terrains
        assert "Rock" in repo.objects
        assert "Plain" in repo.maps
        assert "Uruk" in repo.species
        assert repo.errors == []

        world = repo.create_world("Plain", seed=7)
        assert (world.width, world.height) == (2, 2)
        cell_obj = world.get_cell(1, 1)
        assert cell_obj is not None
        assert cell_obj.terrain.name == "Grass"
        assert cell_obj.object is not None
        assert cell_obj.object.name == "Rock"

    def test_rejects_map_with_unknown_char_and_reports_line(
        self, tmp_path: Path, catalogs: Catalogs
    ) -> None:
        write(
            tmp_path / "terrains" / "grass.te",
            "terrain Grass\nchar .\nresource_max 100\nregen 2\n",
        )
        write(
            tmp_path / "maps" / "bad.map",
            "Bad\n. .\n. @\n",
        )
        write(
            tmp_path / "maps" / "good.map",
            "Good\n. .\n. .\n",
        )

        repo = Repository(catalogs)
        repo.load_all(tmp_path)
        assert "Bad" not in repo.maps
        assert "Good" in repo.maps
        assert any("@" in e.message and e.line == 3 for e in repo.errors)

    def test_rejects_duplicate_char_between_terrain_and_object(
        self, tmp_path: Path, catalogs: Catalogs
    ) -> None:
        write(
            tmp_path / "terrains" / "grass.te",
            "terrain Grass\nchar .\nresource_max 100\nregen 2\n",
        )
        write(
            tmp_path / "objects" / "pebble.ob",
            "object Pebble\nchar .\nresource_max 10\n",
        )

        repo = Repository(catalogs)
        repo.load_all(tmp_path)
        assert "Grass" in repo.terrains
        assert "Pebble" not in repo.objects
        assert any("carácter" in e.message.lower() for e in repo.errors)

    def test_partial_failure_continues(self, tmp_path: Path, catalogs: Catalogs) -> None:
        write(
            tmp_path / "terrains" / "grass.te",
            "terrain Grass\nchar .\nresource_max 100\nregen 2\n",
        )
        write(tmp_path / "terrains" / "bad.te", "not valid content")

        repo = Repository(catalogs)
        repo.load_all(tmp_path)
        assert "Grass" in repo.terrains
        assert len(repo.errors) > 0
        assert "bad.te" in str(repo.errors[0])

    def test_missing_directories_ok(self, tmp_path: Path, catalogs: Catalogs) -> None:
        repo = Repository(catalogs)
        repo.load_all(tmp_path)
        assert repo.terrains == {}
        assert repo.errors == []

    def test_create_world_errors(self, tmp_path: Path, catalogs: Catalogs) -> None:
        repo = Repository(catalogs)
        with pytest.raises(KeyError):
            repo.create_world("Missing")

    def test_load_error_str(self) -> None:
        err = LoadError("a.te", 4, "fallo")
        assert str(err) == "a.te:4: fallo"
