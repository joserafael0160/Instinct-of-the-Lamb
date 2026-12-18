"""Tests del Simulator (reglas de tick, determinismo, ictus y ejemplos del PDF)."""

from __future__ import annotations

import pytest

from iotl.core.ast.species import Species
from iotl.core.catalogs import Catalogs, build_base_catalogs
from iotl.core.parser.program import ProgramParser
from iotl.core.semantic import check_semantics
from iotl.core.simulation import SimulationExtension, Simulator
from iotl.core.world.entities import Terrain, WorldObject
from iotl.core.world.world import World


@pytest.fixture
def catalogs() -> Catalogs:
    return build_base_catalogs()


@pytest.fixture
def grass() -> Terrain:
    return Terrain(x=0, y=0, name="Grass", char=".", resource_max=100, regen=2, reserve=100)


def compile_species(source: str, catalogs: Catalogs) -> Species:
    species = ProgramParser(source, catalogs).parse()
    assert check_semantics(species, catalogs) == []
    return species


URUK_INS = """\
# uruk.ins
creature Uruk
faction isengard
health 80
vision 6
lifespan 400

start:
    if health < 20 goto flee
    if enemy_dist == 1 goto bite
    if enemy_dist > 0 goto hunt
    if health > 70 and allies_near < 2 goto breed
    if allies_near > 3 goto celebrate
wander:
    move(random % 3 - 1, random % 3 - 1, 1)
    goto start
bite:
    consume(enemy_dx, enemy_dy, 15, 15)
    goto start
hunt:
    move(enemy_dx, enemy_dy, 2)
    goto start
flee:
    move(-enemy_dx, -enemy_dy, 3)
    goto start
breed:
    if see(x, y + 1) != GROUND goto wander
    reproduce(0, 1, 30)
    goto start
celebrate:
    say("meat is back on the menu")
    roar("we are the fighting Uruk-hai")
    goto start
"""

HOBBIT_INS = """\
# hobbit.ins
creature Hobbit
faction shire
health 60
vision 5
lifespan 300

start:
    if enemy_dist >= 0 goto flee
    if health > 45 and total_allies < 20 goto breed
    if reserve_here > 0 and health < 80 goto second_breakfast
    if ally_dist > 1 goto go_ally
    wait(1)
    goto start
flee:
    say("they are taking us to Isengard")
    move(-enemy_dx, -enemy_dy, 2)
    goto start
second_breakfast:
    consume(0, 0, 10, 10)
    goto start
go_ally:
    move(ally_dx, ally_dy, 1)
    goto start
breed:
    if see(x + 1, y) == GROUND goto breed_right
    if see(x - 1, y) == GROUND goto breed_left
    wait(1)
    goto start
breed_right:
    reproduce(1, 0, 20)
    goto start
breed_left:
    reproduce(-1, 0, 20)
    goto start
"""

ENT_INS = """\
# ent.ins
creature Ent
faction fangorn
health 150
vision 4
lifespan 1000

start:
    home_x = x
    home_y = y
watch:
    if enemy_dist == 1 goto hit
    if enemies_near > 0 and roars_near == 0 goto warn
    if x != home_x or y != home_y goto go_home
    if health < 150 goto roots
    wait(1)
    goto watch
hit:
    attack(enemy_dx, enemy_dy, 12)
    goto watch
warn:
    roar("hoom, hom, do not be hasty")
    goto watch
roots:
    consume(0, 0, 3, 3)
    goto watch
go_home:
    dx = (home_x > x) - (home_x < x)
    dy = (home_y > y) - (home_y < y)
    move(dx, dy, 1)
    goto watch
"""

DWARF_INS = """\
# dwarf.ins
creature Dwarf
faction erebor
health 100
vision 3
lifespan 600

start:
    if last_roar == "khazad ai-menu" goto rescue
    if object_dist == 1 and health < 100 goto mine
    dx = random % 3 - 1
    dy = random % 3 - 1
    steps = 0
walk:
    if steps >= 5 goto start
    if enemy_dist == 1 goto shout
    move(dx, dy, 1)
    steps = steps + 1
    goto walk
mine:
    if name(x + object_dx, y + object_dy) != "Rock" goto start
    consume(object_dx, object_dy, 20, 20)
    goto start
shout:
    roar("khazad ai-menu")
    goto start
rescue:
    say("and my axe")
    move(ally_dx, ally_dy, 2)
    goto start
"""


class TestEndOfTickRules:
    def test_health_drops_and_age_increases(self, grass: Terrain, catalogs: Catalogs) -> None:
        world = World(5, 5, grass, seed=1)
        sp = compile_species(
            "creature A\nfaction f\nhealth 10\nvision 2\nlifespan 50\nstart:\nwait(1)\n",
            catalogs,
        )
        c = world.spawn_creature(sp, "f", 2, 2)
        sim = Simulator(world, catalogs)

        res = sim.step()
        assert res.tick == 1
        assert c.health == 9
        assert c.age == 1
        assert res.deaths == 0

    def test_starvation_kills_creature(self, grass: Terrain, catalogs: Catalogs) -> None:
        world = World(5, 5, grass, seed=1)
        sp = compile_species(
            "creature A\nfaction f\nhealth 2\nvision 2\nlifespan 50\nstart:\nwait(1)\n",
            catalogs,
        )
        world.spawn_creature(sp, "f", 2, 2)
        sim = Simulator(world, catalogs)

        assert sim.step().alive_count == 1
        res = sim.step()
        assert res.alive_count == 0
        assert res.deaths == 1
        assert any("sin vida" in log for log in res.logs)

    def test_old_age_kills_creature(self, grass: Terrain, catalogs: Catalogs) -> None:
        world = World(5, 5, grass, seed=1)
        sp = compile_species(
            "creature A\nfaction f\nhealth 50\nvision 2\nlifespan 2\nstart:\nwait(1)\n",
            catalogs,
        )
        world.spawn_creature(sp, "f", 2, 2)
        sim = Simulator(world, catalogs)

        assert sim.step().alive_count == 1
        res = sim.step()
        assert res.alive_count == 0
        assert res.deaths == 1
        assert any("vejez" in log for log in res.logs)

    def test_terrain_regenerates_and_depleted_object_removed(
        self, grass: Terrain, catalogs: Catalogs
    ) -> None:
        world = World(5, 5, grass, seed=1)
        cell = world.get_cell(1, 1)
        assert cell is not None
        cell.terrain.reserve = 50
        world.place_object(WorldObject(x=2, y=2, name="Rock", char="#", resource_max=10, reserve=0))

        sim = Simulator(world, catalogs)
        sim.step()
        assert cell.terrain.reserve == 52
        depleted_cell = world.get_cell(2, 2)
        assert depleted_cell is not None
        assert depleted_cell.object is None

    def test_sleep_does_not_protect_from_aging_or_health_loss(
        self, grass: Terrain, catalogs: Catalogs
    ) -> None:
        world = World(5, 5, grass, seed=1)
        sp = compile_species(
            "creature A\nfaction f\nhealth 10\nvision 2\nlifespan 50\nstart:\nwait(5)\n",
            catalogs,
        )
        c = world.spawn_creature(sp, "f", 2, 2)
        sim = Simulator(world, catalogs)

        sim.run(3)
        assert c.health == 7
        assert c.age == 3
        assert c.state.sleep_counter == 2

    def test_newborn_does_not_act_on_birth_tick(self, grass: Terrain, catalogs: Catalogs) -> None:
        world = World(5, 5, grass, seed=1)
        sp = compile_species(
            "creature A\nfaction f\nhealth 50\nvision 2\nlifespan 50\n"
            "start:\n"
            "if health < 25 goto baby\n"
            "reproduce(1, 0, 20)\n"
            "wait(10)\n"
            "baby:\n"
            'say("born")\n'
            "wait(1)\n",
            catalogs,
        )
        world.spawn_creature(sp, "f", 1, 1)
        sim = Simulator(world, catalogs)

        res1 = sim.step()
        # Tick 1: solo actúa la madre, la cría nace en (2,1) y NO dice "born" aún
        assert res1.alive_count == 2
        assert not any("born" in log for log in res1.logs)

        res2 = sim.step()
        # Tick 2: la cría ya tiene su primer turno (health=19 < 25)
        assert any("born" in log for log in res2.logs)


class TestRuntimeErrors:
    def test_division_by_zero_causes_ictus_and_logs_line(
        self, grass: Terrain, catalogs: Catalogs
    ) -> None:
        world = World(5, 5, grass, seed=1)
        bad_sp = compile_species(
            "creature Bad\nfaction bad\nhealth 50\nvision 2\nlifespan 50\n"
            "start:\n"
            "val = 1 / 0\n"
            "wait(1)\n",
            catalogs,
        )
        good_sp = compile_species(
            "creature Good\nfaction good\nhealth 50\nvision 2\nlifespan 50\nstart:\nwait(1)\n",
            catalogs,
        )
        world.spawn_creature(bad_sp, "bad", 1, 1)
        good = world.spawn_creature(good_sp, "good", 3, 3)

        sim = Simulator(world, catalogs)
        res = sim.step()
        assert res.runtime_errors == 1
        assert res.deaths == 1
        assert res.alive_count == 1
        assert good.is_alive
        assert any("línea 7" in log and "Bad" in log for log in res.logs)

    @pytest.mark.parametrize(
        "body_line",
        [
            "val = missing_var + 1\n",
            'val = see("bad", 0)\n',
            "val = bad_perc_or_var\n",
            "move(5, 0, 1)\n",
        ],
    )
    def test_various_runtime_errors_kill_offender(
        self, grass: Terrain, catalogs: Catalogs, body_line: str
    ) -> None:
        world = World(5, 5, grass, seed=1)
        sp = compile_species(
            f"creature X\nfaction f\nhealth 50\nvision 2\nlifespan 50\nstart:\n{body_line}",
            catalogs,
        )
        world.spawn_creature(sp, "f", 2, 2)
        res = Simulator(world, catalogs).step()
        assert res.runtime_errors == 1
        assert res.alive_count == 0

    def test_perception_and_function_line_preserved_on_error(
        self, grass: Terrain, catalogs: Catalogs
    ) -> None:
        world = World(5, 5, grass, seed=1)
        sp = compile_species(
            "creature X\nfaction f\nhealth 50\nvision 2\nlifespan 50\n"
            "start:\n"
            'val = name(0, "bad")\n',
            catalogs,
        )
        world.spawn_creature(sp, "f", 2, 2)
        res = Simulator(world, catalogs).step()
        assert any("línea 7" in log for log in res.logs)


class TestDeterminismAndIntegration:
    def test_same_seed_produces_identical_simulation(
        self, grass: Terrain, catalogs: Catalogs
    ) -> None:
        def run_sim(seed: int) -> tuple[list[tuple[str, int, int, int]], list[str]]:
            world = World(12, 12, grass, seed=seed)
            uruk = compile_species(URUK_INS, catalogs)
            hobbit = compile_species(HOBBIT_INS, catalogs)
            ent = compile_species(ENT_INS, catalogs)
            dwarf = compile_species(DWARF_INS, catalogs)

            world.place_object(WorldObject(x=5, y=5, name="Rock", char="#", resource_max=100))
            world.place_object(WorldObject(x=6, y=5, name="Rock", char="#", resource_max=100))
            world.spawn_creature(uruk, "isengard", 1, 1)
            world.spawn_creature(hobbit, "shire", 9, 9)
            world.spawn_creature(ent, "fangorn", 3, 3)
            world.spawn_creature(dwarf, "erebor", 4, 5)

            sim = Simulator(world, catalogs)
            sim.run(30)
            state = [(c.name, c.x, c.y, c.health) for c in world.creatures()]
            return state, world.log

        assert run_sim(42) == run_sim(42)

    def test_pdf_appendix_creatures_run_without_errors(
        self, grass: Terrain, catalogs: Catalogs
    ) -> None:
        world = World(15, 15, grass, seed=123)
        uruk = compile_species(URUK_INS, catalogs)
        hobbit = compile_species(HOBBIT_INS, catalogs)
        ent = compile_species(ENT_INS, catalogs)
        dwarf = compile_species(DWARF_INS, catalogs)

        for rx, ry in ((6, 6), (7, 6), (8, 6)):
            world.place_object(
                WorldObject(x=rx, y=ry, name="Rock", char="#", resource_max=100, reserve=100)
            )

        world.spawn_creature(uruk, "isengard", 2, 2)
        world.spawn_creature(hobbit, "shire", 12, 12)
        world.spawn_creature(hobbit, "shire", 11, 12)
        world.spawn_creature(ent, "fangorn", 4, 4)
        world.spawn_creature(dwarf, "erebor", 6, 5)

        sim = Simulator(world, catalogs)
        results = sim.run(50)
        assert all(r.runtime_errors == 0 for r in results)
        assert world.tick == 50

    def test_negative_run_raises(self, grass: Terrain, catalogs: Catalogs) -> None:
        sim = Simulator(World(4, 4, grass), catalogs)
        with pytest.raises(ValueError, match="negativo"):
            sim.run(-1)

    def test_extension_hooks_called(self, grass: Terrain, catalogs: Catalogs) -> None:
        calls: list[str] = []

        class SpyExt(SimulationExtension):
            def on_tick_start(self, world: World) -> None:
                calls.append(f"start:{world.tick}")

            def on_tick_end(self, world: World) -> None:
                calls.append(f"end:{world.tick}")

        sim = Simulator(World(4, 4, grass), catalogs, extensions=[SpyExt()])
        sim.step()
        assert calls == ["start:1", "end:1"]
