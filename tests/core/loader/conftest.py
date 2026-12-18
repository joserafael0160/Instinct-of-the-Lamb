"""Fixtures para tests del loader."""

from __future__ import annotations

from pathlib import Path

import pytest

from iotl.core.catalogs import Catalogs, build_base_catalogs


@pytest.fixture
def catalogs() -> Catalogs:
    return build_base_catalogs()


@pytest.fixture
def tmp_te(tmp_path: Path) -> Path:
    p = tmp_path / "grass.te"
    p.write_text(
        "terrain Grass\nchar .\nresource_max 100\nregen 2\n",
        encoding="utf-8",
    )
    return p


@pytest.fixture
def tmp_ob(tmp_path: Path) -> Path:
    p = tmp_path / "rock.ob"
    p.write_text(
        "object Rock\nchar #\nresource_max 100\n",
        encoding="utf-8",
    )
    return p


@pytest.fixture
def tmp_map(tmp_path: Path) -> Path:
    p = tmp_path / "plain.map"
    p.write_text(
        "Plain with rocks\n. . . .\n. . # .\n. . . .\n",
        encoding="utf-8",
    )
    return p


@pytest.fixture
def tmp_ins(tmp_path: Path) -> Path:
    p = tmp_path / "uruk.ins"
    p.write_text(
        "creature Uruk\nfaction isengard\nhealth 80\nvision 6\nlifespan 400\nstart:\nwait(1)\n",
        encoding="utf-8",
    )
    return p
