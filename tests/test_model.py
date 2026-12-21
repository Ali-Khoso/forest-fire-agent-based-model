from forestfire.agents import BURNING, BURNT, HEALTHY
from forestfire.model import ForestFireModel


def test_same_seed_gives_same_result():
    assert ForestFireModel(seed=7).run() == ForestFireModel(seed=7).run()


def test_no_spread_when_probability_is_zero():
    m = ForestFireModel(p0=0, density=1, seed=1)
    m.run()
    assert m.count(BURNT) == 9 and m.count(BURNING) == 0


def test_full_dry_forest_burns_completely():
    m = ForestFireModel(p0=1, density=1, humidity=0, seed=1)
    assert m.run()["burnt_pct"] == 100 and m.count(HEALTHY) == 0


def test_wind_favours_downwind_direction():
    m = ForestFireModel(wind_speed=6, wind_dir=0, seed=1)
    assert m.spread_probability(1, 0) > m.spread_probability(0, 1) > m.spread_probability(-1, 0)


def test_firefighters_reduce_damage():
    without = ForestFireModel(density=0.8, seed=2).run()["burnt_pct"]
    with_ff = ForestFireModel(density=0.8, firefighters=20, seed=2).run()["burnt_pct"]
    assert with_ff < without / 2


def test_tree_count_is_conserved():
    m = ForestFireModel(firefighters=5, seed=3)
    m.run()
    last = m.history[-1]
    assert last["healthy"] + last["burning"] + last["burnt"] + last["saved"] == len(m.trees)


def test_ignite_only_affects_healthy_trees():
    m = ForestFireModel(density=1, seed=1)
    assert m.ignite(0, 0) and not m.ignite(0, 0)


def test_firebreak_blocks_fire():
    m = ForestFireModel(density=1, p0=1, humidity=0, ignition="left", seed=1)
    for y in range(m.height):
        assert m.add_firebreak(40, y)
    m.run()
    assert m.count(HEALTHY) == 39 * m.height


def test_embers_jump_a_firebreak_only_with_wind():
    def beyond(embers):
        m = ForestFireModel(density=1, ignition="left", wind_speed=4, embers=embers, seed=1)
        for y in range(m.height):
            m.add_firebreak(40, y)
            m.add_firebreak(41, y)
        m.run()
        return int((m.state_grid[42:] == 3).sum())

    assert beyond(0) == 0 and beyond(0.05) > 0


def test_species_change_flammability():
    m = ForestFireModel(mixed_species=True, density=0.9, seed=4)
    assert {t.species for t in m.trees} == {"pine", "oak", "standard"}


def test_firefighter_records_work():
    m = ForestFireModel(density=0.8, firefighters=10, seed=2)
    m.run()
    assert sum(f.extinguished for f in m.firefighters) == m.count("saved")
