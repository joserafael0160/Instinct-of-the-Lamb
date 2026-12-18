"""Acciones del mundo: apply_* aplican los efectos al World y al Creature.

Cada función recibe argumentos **ya evaluados** (por el intérprete), y
valida su tipo y rango. Los errores de validación son InstinctRuntimeError
(con línea y columna) que el simulador capturará para matar a la criatura.

Reglas del enunciado (sección 2.4 + 3.4):
- attack/consume: cuerpo a cuerpo, dx,dy ∈ {-1,0,1}. (0,0) apunta al terreno propio.
- consume además cura heal.
- move: avanza hasta speed casillas, se detiene antes de casilla no pisable.
- reproduce: requiere target solo terreno y madre con > health.
- roar/say: registran en el log (y roar en el buffer de rugidos del tick).
- wait: valida entero; el sueño lo maneja el Interpreter.
"""

from __future__ import annotations

from iotl.core.errors import InstinctRuntimeError
from iotl.core.world.entities import Creature
from iotl.core.world.world import World


def _validate_direction(dx: int | str, dy: int | str, line: int, column: int) -> tuple[int, int]:
    if not isinstance(dx, int) or not isinstance(dy, int):
        raise InstinctRuntimeError("dx y dy deben ser enteros", line, column)
    if dx not in (-1, 0, 1) or dy not in (-1, 0, 1):
        raise InstinctRuntimeError(
            f"dx y dy deben estar en {{-1, 0, 1}}, recibió ({dx}, {dy})",
            line,
            column,
        )
    return dx, dy


def _validate_int(value: int | str, name: str, line: int, column: int) -> int:
    if not isinstance(value, int):
        raise InstinctRuntimeError(f"{name} debe ser entero", line, column)
    return value


def apply_attack(
    world: World,
    actor: Creature,
    dx: int | str,
    dy: int | str,
    damage: int | str,
    line: int,
    column: int,
) -> None:
    dx, dy = _validate_direction(dx, dy, line, column)
    damage = _validate_int(damage, "damage", line, column)

    if dx == 0 and dy == 0:
        own_cell = world.get_cell(actor.x, actor.y)
        if own_cell is not None:
            own_cell.terrain.reserve = max(0, own_cell.terrain.reserve - damage)
        return

    tx, ty = actor.x + dx, actor.y + dy
    cell = world.get_cell(tx, ty)
    if cell is None:
        return  # fuera del mapa: no hace nada

    if cell.creature is not None:
        cell.creature.health -= damage
        if cell.creature.health <= 0:
            world.add_log(
                f"{actor.name} ({actor.x},{actor.y}) mató a {cell.creature.name} ({tx},{ty})"
            )
            world.remove_creature(cell.creature)
        else:
            world.add_log(f"{actor.name} atacó a {cell.creature.name}: -{damage} HP")
    elif cell.object is not None:
        cell.object.reserve -= damage
        if cell.object.is_depleted():
            world.add_log(f"{actor.name} destruyó {cell.object.name}")
            cell.remove_object()
    else:
        cell.terrain.reserve = max(0, cell.terrain.reserve - damage)


def apply_consume(
    world: World,
    actor: Creature,
    dx: int | str,
    dy: int | str,
    damage: int | str,
    heal: int | str,
    line: int,
    column: int,
) -> None:
    dx, dy = _validate_direction(dx, dy, line, column)
    damage = _validate_int(damage, "damage", line, column)
    heal = _validate_int(heal, "heal", line, column)

    if dx == 0 and dy == 0:
        own_cell = world.get_cell(actor.x, actor.y)
        if own_cell is not None:
            own_cell.terrain.reserve = max(0, own_cell.terrain.reserve - damage)
        actor.health += heal
        return

    tx, ty = actor.x + dx, actor.y + dy
    cell = world.get_cell(tx, ty)
    if cell is None:
        actor.health += heal
        return

    if cell.creature is not None:
        cell.creature.health -= damage
        if cell.creature.health <= 0:
            world.add_log(
                f"{actor.name} ({actor.x},{actor.y}) consumió a {cell.creature.name} ({tx},{ty})"
            )
            world.remove_creature(cell.creature)
    elif cell.object is not None:
        cell.object.reserve -= damage
        if cell.object.is_depleted():
            world.add_log(f"{actor.name} agotó {cell.object.name}")
            cell.remove_object()
    else:
        cell.terrain.reserve = max(0, cell.terrain.reserve - damage)

    actor.health += heal


def apply_move(
    world: World,
    actor: Creature,
    dx: int | str,
    dy: int | str,
    speed: int | str,
    line: int,
    column: int,
) -> None:
    dx, dy = _validate_direction(dx, dy, line, column)
    speed = _validate_int(speed, "speed", line, column)

    if dx == 0 and dy == 0:
        return

    steps = 0
    while steps < speed:
        nx, ny = actor.x + dx, actor.y + dy
        if not world.in_bounds(nx, ny):
            break
        target_cell = world.get_cell(nx, ny)
        assert target_cell is not None
        if not target_cell.is_walkable():
            break

        current_cell = world.get_cell(actor.x, actor.y)
        assert current_cell is not None
        current_cell.remove_creature()
        actor.x = nx
        actor.y = ny
        target_cell.place_creature(actor)
        steps += 1


def apply_reproduce(
    world: World,
    actor: Creature,
    dx: int | str,
    dy: int | str,
    health: int | str,
    line: int,
    column: int,
) -> None:
    dx, dy = _validate_direction(dx, dy, line, column)
    health = _validate_int(health, "health", line, column)

    if health <= 0 or actor.health <= health:
        return  # aborto natural

    tx, ty = actor.x + dx, actor.y + dy
    if not world.in_bounds(tx, ty):
        return
    target_cell = world.get_cell(tx, ty)
    assert target_cell is not None
    if not target_cell.is_empty():
        return

    world.spawn_creature(
        species=actor.species,
        faction=actor.faction,
        x=tx,
        y=ty,
        health=health,
    )
    actor.health -= health
    world.add_log(f"{actor.name} ({actor.x},{actor.y}) creó cría en ({tx},{ty}) con {health} HP")


def apply_roar(
    world: World,
    actor: Creature,
    value: int | str,
    line: int,
    column: int,
) -> None:
    text = str(value)
    world.record_roar(actor.x, actor.y, text)
    world.add_log(f"{actor.name} rugió: {value!r}")


def apply_say(
    world: World,
    actor: Creature,
    value: int | str,
    line: int,
    column: int,
) -> None:
    world.add_log(f"{actor.name} dijo: {value!r}")


def apply_wait(
    world: World,
    actor: Creature,
    n: int | str,
    line: int,
    column: int,
) -> None:
    _validate_int(n, "n", line, column)
