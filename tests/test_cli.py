"""Tests del CLI (simulación completa desde terminal, sin UI)."""

from __future__ import annotations

from pathlib import Path

import pytest

from iotl.cli import main, parse_spawn_spec

PROJECT_DATA = Path(__file__).resolve().parent.parent / "data"


class TestSpawnSpec:
    def test_parse_basic(self) -> None:
        spec = parse_spawn_spec("Uruk:2:3")
        assert spec.species == "Uruk"
        assert (spec.x, spec.y) == (2, 3)
        assert spec.faction is None

    def test_parse_with_faction(self) -> None:
        spec = parse_spawn_spec("Hobbit:1:4:rebels")
        assert spec.faction == "rebels"

    @pytest.mark.parametrize("bad", ["", "Uruk", "Uruk:1", "Uruk:a:1", ":1:2", "a:1:2:3:4"])
    def test_parse_invalid(self, bad: str) -> None:
        with pytest.raises(ValueError):
            parse_spawn_spec(bad)


class TestCLIRun:
    def test_runs_with_project_data_dir(self, capsys: pytest.CaptureFixture[str]) -> None:
        code = main(
            [
                "--data",
                str(PROJECT_DATA),
                "--spawn",
                "Uruk:1:1",
                "--spawn",
                "Hobbit:15:5",
                "--spawn",
                "Ent:6:2",
                "--spawn",
                "Dwarf:9:2",
                "--ticks",
                "25",
                "--seed",
                "42",
                "--show-logs",
            ]
        )
        assert code == 0
        out = capsys.readouterr().out
        assert "Plain with rocks" in out
        assert "Estado final tras 25 ticks" in out
        assert "=== Logs ===" in out

    def test_render_each_and_custom_map(self, capsys: pytest.CaptureFixture[str]) -> None:
        code = main(
            [
                "--data",
                str(PROJECT_DATA),
                "--map",
                "Plain with rocks",
                "--spawn",
                "Hobbit:10:4:shire",
                "--ticks",
                "3",
                "--render-each",
            ]
        )
        assert code == 0
        out = capsys.readouterr().out
        assert "--- Tick 1" in out
        assert "--- Tick 3" in out

    def test_continues_when_some_files_have_load_errors(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        (tmp_path / "terrains").mkdir()
        (tmp_path / "maps").mkdir()
        (tmp_path / "creatures").mkdir()
        (tmp_path / "terrains" / "grass.te").write_text(
            "terrain Grass\nchar .\nresource_max 100\nregen 2\n", encoding="utf-8"
        )
        (tmp_path / "maps" / "tiny.map").write_text("Tiny\n...\n...\n", encoding="utf-8")
        (tmp_path / "creatures" / "good.ins").write_text(
            "creature Good\nfaction g\nhealth 20\nvision 2\nlifespan 50\nstart:\nwait(1)\n",
            encoding="utf-8",
        )
        (tmp_path / "creatures" / "broken.ins").write_text(
            "creature Broken\nfaction b\nhealth 20\nvision 2\nlifespan 50\nstart:\ngoto missing\n",
            encoding="utf-8",
        )

        code = main(["--data", str(tmp_path), "--spawn", "Good:0:0", "--ticks", "2"])
        assert code == 0
        out = capsys.readouterr().out
        assert "[ERROR CARGA]" in out
        assert "Good (g): 1" in out


class TestCLIErrors:
    def test_negative_ticks(self) -> None:
        assert main(["--data", str(PROJECT_DATA), "--ticks", "-1"]) == 1

    def test_no_maps_loaded(self, tmp_path: Path) -> None:
        assert main(["--data", str(tmp_path)]) == 1

    def test_unknown_map(self) -> None:
        assert main(["--data", str(PROJECT_DATA), "--map", "Mordor"]) == 1

    def test_invalid_spawn_format(self) -> None:
        assert main(["--data", str(PROJECT_DATA), "--spawn", "bad"]) == 1

    def test_unknown_species(self) -> None:
        assert main(["--data", str(PROJECT_DATA), "--spawn", "Dragon:0:0"]) == 1

    def test_spawn_on_rock_fails_gracefully(self) -> None:
        assert main(["--data", str(PROJECT_DATA), "--spawn", "Uruk:3:1"]) == 1
