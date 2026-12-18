"""Sensores del mundo: cálculo de percepciones y funciones see(x, y) / name(x, y).

Reglas del enunciado (sección 2.6):
- Distancia Chebyshev: max(|dx|, |dy|). Las 8 casillas vecinas están a distancia 1.
- Desempate determinista: orden fijo por fila (y) y columna (x) ascendente.
- En see(x, y), NONE (fuera de visión) se comprueba ANTES que borde del mapa (OBJECT).
- name(x, y) devuelve "" si está fuera de visión o fuera del mapa.
- total_creatures, total_allies y total_enemies excluyen a la propia criatura.
- roars_near y last_roar leen los rugidos del tick anterior dentro del radio de visión.
"""

from __future__ import annotations

from iotl.core.catalogs import Catalogs
from iotl.core.errors import InstinctRuntimeError
from iotl.core.world.entities import Creature
from iotl.core.world.world import World


def _chebyshev(x1: int, y1: int, x2: int, y2: int) -> int:
    return max(abs(x1 - x2), abs(y1 - y2))


def _sign(delta: int) -> int:
    return (delta > 0) - (delta < 0)


def sense_self(world: World, actor: Creature) -> dict[str, int | str]:
    """Percepciones sobre la propia criatura."""
    cell = world.get_cell(actor.x, actor.y)
    terrain_name = cell.terrain.name if cell is not None else ""
    terrain_reserve = cell.terrain.reserve if cell is not None else 0
    return {
        "health": actor.health,
        "age": actor.age,
        "lifespan": actor.lifespan,
        "vision": actor.vision,
        "species": actor.name,
        "faction": actor.faction,
        "x": actor.x,
        "y": actor.y,
        "terrain_here": terrain_name,
        "reserve_here": terrain_reserve,
    }


def sense_world(world: World, actor: Creature) -> dict[str, int | str]:
    """Percepciones globales del mundo (salvo 'random', que se lee al vuelo)."""
    total_creatures = 0
    total_allies = 0
    total_enemies = 0
    for other in world.creatures():
        if other is actor:
            continue
        total_creatures += 1
        if other.faction == actor.faction:
            total_allies += 1
        else:
            total_enemies += 1

    return {
        "width": world.width,
        "height": world.height,
        "tick": world.tick,
        "total_creatures": total_creatures,
        "total_allies": total_allies,
        "total_enemies": total_enemies,
    }


def sense_nearby(world: World, actor: Creature) -> dict[str, int | str]:
    """Percepciones dentro del radio de visión + rugidos del tick anterior."""
    v = actor.vision
    allies_near = 0
    enemies_near = 0
    objects_near = 0

    best_enemy: tuple[int, int, int] | None = None
    best_ally: tuple[int, int, int] | None = None
    best_object: tuple[int, int, int] | None = None

    y_min = max(0, actor.y - v)
    y_max = min(world.height - 1, actor.y + v)
    x_min = max(0, actor.x - v)
    x_max = min(world.width - 1, actor.x + v)

    for ty in range(y_min, y_max + 1):
        for tx in range(x_min, x_max + 1):
            if tx == actor.x and ty == actor.y:
                continue
            dist = _chebyshev(actor.x, actor.y, tx, ty)
            dx_dir = _sign(tx - actor.x)
            dy_dir = _sign(ty - actor.y)
            cell = world.cells[ty][tx]

            if cell.creature is not None:
                if cell.creature.faction == actor.faction:
                    allies_near += 1
                    if best_ally is None or dist < best_ally[0]:
                        best_ally = (dist, dx_dir, dy_dir)
                else:
                    enemies_near += 1
                    if best_enemy is None or dist < best_enemy[0]:
                        best_enemy = (dist, dx_dir, dy_dir)
            elif cell.object is not None:
                objects_near += 1
                if best_object is None or dist < best_object[0]:
                    best_object = (dist, dx_dir, dy_dir)

    enemy_dist, enemy_dx, enemy_dy = best_enemy if best_enemy is not None else (-1, 0, 0)
    ally_dist, ally_dx, ally_dy = best_ally if best_ally is not None else (-1, 0, 0)
    object_dist, object_dx, object_dy = best_object if best_object is not None else (-1, 0, 0)

    roars_near = 0
    last_roar = ""
    for roar in world.previous_roars:
        if _chebyshev(actor.x, actor.y, roar.x, roar.y) <= v:
            roars_near += 1
            last_roar = roar.text

    return {
        "allies_near": allies_near,
        "enemies_near": enemies_near,
        "objects_near": objects_near,
        "enemy_dist": enemy_dist,
        "enemy_dx": enemy_dx,
        "enemy_dy": enemy_dy,
        "ally_dist": ally_dist,
        "ally_dx": ally_dx,
        "ally_dy": ally_dy,
        "object_dist": object_dist,
        "object_dx": object_dx,
        "object_dy": object_dy,
        "roars_near": roars_near,
        "last_roar": last_roar,
    }


def sense_all_base(world: World, actor: Creature) -> dict[str, int | str]:
    """Snapshot completo de las 30 percepciones base deterministas."""
    perceptions: dict[str, int | str] = {}
    perceptions.update(sense_self(world, actor))
    perceptions.update(sense_world(world, actor))
    perceptions.update(sense_nearby(world, actor))
    return perceptions


def eval_see(
    world: World,
    actor: Creature,
    args: list[int | str],
    catalogs: Catalogs,
) -> int:
    """Implementación de see(x, y)."""
    if len(args) != 2:
        raise InstinctRuntimeError(f"see espera 2 argumentos, recibió {len(args)}", 0, 0)
    tx, ty = args
    if not isinstance(tx, int) or not isinstance(ty, int):
        raise InstinctRuntimeError("see(x, y) requiere coordenadas enteras", 0, 0)

    # 1. Radio de visión ANTES que bordes del mapa
    if _chebyshev(actor.x, actor.y, tx, ty) > actor.vision:
        return catalogs.constants.get("NONE")

    # 2. Fuera del mapa -> muro indestructible (OBJECT)
    cell = world.get_cell(tx, ty)
    if cell is None:
        return catalogs.constants.get("OBJECT")

    # 3. Propia casilla -> ALLY
    if tx == actor.x and ty == actor.y:
        return catalogs.constants.get("ALLY")

    # 4. Contenido
    if cell.creature is not None:
        if cell.creature.faction == actor.faction:
            return catalogs.constants.get("ALLY")
        return catalogs.constants.get("ENEMY")

    if cell.object is not None:
        return catalogs.constants.get("OBJECT")

    return catalogs.constants.get("GROUND")


def eval_name(world: World, actor: Creature, args: list[int | str]) -> str:
    """Implementación de name(x, y)."""
    if len(args) != 2:
        raise InstinctRuntimeError(f"name espera 2 argumentos, recibió {len(args)}", 0, 0)
    tx, ty = args
    if not isinstance(tx, int) or not isinstance(ty, int):
        raise InstinctRuntimeError("name(x, y) requiere coordenadas enteras", 0, 0)

    if _chebyshev(actor.x, actor.y, tx, ty) > actor.vision:
        return ""

    cell = world.get_cell(tx, ty)
    if cell is None:
        return ""

    if cell.creature is not None:
        return cell.creature.name
    if cell.object is not None:
        return cell.object.name
    return cell.terrain.name
