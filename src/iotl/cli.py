"""CLI para ejecutar simulaciones completas desde la terminal (sin UI)."""

from __future__ import annotations

import argparse
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from iotl.core.catalogs import build_base_catalogs
from iotl.core.loader import Repository
from iotl.core.simulation import Simulator
from iotl.core.world.world import World


@dataclass(frozen=True, slots=True)
class SpawnSpec:
    """Especificación de colocación inicial: especie, coordenadas y facción opcional."""

    species: str
    x: int
    y: int
    faction: str | None = None


def parse_spawn_spec(raw: str) -> SpawnSpec:
    """Parsea 'Especie:x:y' o 'Especie:x:y:faccion'."""
    parts = raw.split(":")
    if len(parts) not in (3, 4) or not parts[0]:
        raise ValueError(
            f"Formato inválido en --spawn {raw!r}. Usa 'Especie:x:y' o 'Especie:x:y:faccion'."
        )
    try:
        x = int(parts[1])
        y = int(parts[2])
    except ValueError as e:
        raise ValueError(
            f"Coordenadas inválidas en --spawn {raw!r}: x e y deben ser enteros."
        ) from e

    faction = parts[3] if len(parts) == 4 and parts[3] else None
    return SpawnSpec(species=parts[0], x=x, y=y, faction=faction)


def render_world(world: World) -> str:
    """Renderiza el estado actual del mapa en formato ASCII."""
    rows: list[str] = []
    for y in range(world.height):
        chars: list[str] = []
        for x in range(world.width):
            cell = world.cells[y][x]
            if cell.creature is not None:
                chars.append(cell.creature.name[0].upper())
            elif cell.object is not None:
                chars.append(cell.object.char)
            else:
                chars.append(cell.terrain.char)
        rows.append(" ".join(chars))
    return "\n".join(rows)


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="iotl",
        description="Simulador de Instinct desde la terminal.",
    )
    parser.add_argument(
        "--data",
        type=Path,
        default=Path("data"),
        help="Directorio del repositorio con terrains/, objects/, maps/ y creatures/.",
    )
    parser.add_argument(
        "--map",
        dest="map_name",
        default=None,
        help="Nombre del mapa a usar (por defecto, el primero cargado).",
    )
    parser.add_argument(
        "--spawn",
        action="append",
        default=[],
        help="Coloca una criatura: Especie:x:y o Especie:x:y:faccion (repetible).",
    )
    parser.add_argument(
        "--ticks",
        type=int,
        default=20,
        help="Número de ticks a simular.",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Semilla aleatoria de la simulación.",
    )
    parser.add_argument(
        "--render-each",
        action="store_true",
        help="Muestra el mapa en cada tick.",
    )
    parser.add_argument(
        "--show-logs",
        action="store_true",
        help="Muestra todos los logs generados durante la simulación.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)

    if args.ticks < 0:
        print(f"Error: --ticks debe ser >= 0, se recibió {args.ticks}")
        return 1

    catalogs = build_base_catalogs()
    repo = Repository(catalogs)
    repo.load_all(args.data)

    for err in repo.errors:
        print(f"[ERROR CARGA] {err}")

    if not repo.maps:
        print("Error: no se cargó ningún mapa válido.")
        return 1

    map_name = args.map_name if args.map_name is not None else next(iter(repo.maps))
    if map_name not in repo.maps:
        available = ", ".join(sorted(repo.maps))
        print(f"Error: mapa {map_name!r} no encontrado. Disponibles: {available}")
        return 1

    world = repo.create_world(map_name, seed=args.seed)

    for raw_spawn in args.spawn:
        try:
            spec = parse_spawn_spec(raw_spawn)
        except ValueError as e:
            print(f"Error: {e}")
            return 1
        if spec.species not in repo.species:
            available = ", ".join(sorted(repo.species))
            print(f"Error: especie {spec.species!r} no encontrada. Disponibles: {available}")
            return 1
        species = repo.species[spec.species]
        faction = spec.faction or species.header.faction
        try:
            world.spawn_creature(species=species, faction=faction, x=spec.x, y=spec.y)
        except ValueError as e:
            print(f"Error al colocar {spec.species} en ({spec.x}, {spec.y}): {e}")
            return 1

    print(
        f"Mapa: {map_name} ({world.width}x{world.height}) | "
        f"Criaturas iniciales: {world.total_creatures()} | Semilla: {args.seed}"
    )
    print(render_world(world))

    sim = Simulator(world, catalogs)
    for _ in range(args.ticks):
        res = sim.step()
        if args.render_each:
            print(f"\n--- Tick {res.tick} (vivas: {res.alive_count}) ---")
            print(render_world(world))

    print(f"\n=== Estado final tras {world.tick} ticks ===")
    print(render_world(world))
    counts = Counter(f"{c.name} ({c.faction})" for c in world.creatures())
    summary = ", ".join(f"{k}: {v}" for k, v in sorted(counts.items())) or "ninguna"
    print(f"Vivas ({world.total_creatures()}): {summary}")

    if args.show_logs:
        print("\n=== Logs ===")
        for line in world.log:
            print(line)

    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
