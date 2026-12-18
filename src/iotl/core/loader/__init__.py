"""Carga de archivos del repositorio: .te, .ob, .map, .ins."""

from iotl.core.loader.base import LoadError, LoadResult
from iotl.core.loader.creature import CreatureLoader
from iotl.core.loader.map import MapData, MapLoader, build_world
from iotl.core.loader.obj import ObjectLoader
from iotl.core.loader.repository import Repository
from iotl.core.loader.terrain import TerrainLoader

__all__ = [
    "CreatureLoader",
    "LoadError",
    "LoadResult",
    "MapData",
    "MapLoader",
    "ObjectLoader",
    "Repository",
    "TerrainLoader",
    "build_world",
]
