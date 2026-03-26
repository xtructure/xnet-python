"""Tests for xnet.xevolution.population: Population class."""

import pytest

from xnet.xevolution.genome import GENOME_BASE_ID, Genome
from xnet.xevolution.population import POPULATION_BASE_ID, Population
from xnet.xutil.id import XId


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _genome(n: int, fitness: float = 0.0) -> Genome:
    g = Genome(n, f"data{n}")
    g.fitness = fitness
    return g


# ---------------------------------------------------------------------------
# Construction
# ---------------------------------------------------------------------------


def test_population_id_is_child_of_base() -> None:
    p = Population(2)
    assert p.id == POPULATION_BASE_ID.create_child(2)


def test_population_starts_empty() -> None:
    p = Population()
    assert len(p) == 0
    assert p.is_empty()


def test_population_default_age_zero() -> None:
    p = Population()
    assert p.age == 0


def test_population_default_age_last_improved_zero() -> None:
    p = Population()
    assert p.age_last_improved == 0


# ---------------------------------------------------------------------------
# Add / remove
# ---------------------------------------------------------------------------


def test_add_genome() -> None:
    p = Population()
    g = _genome(0)
    p.add(g)
    assert len(p) == 1
    assert g in p


def test_add_duplicate_is_idempotent() -> None:
    p = Population()
    g = _genome(0)
    p.add(g)
    p.add(g)
    assert len(p) == 1


def test_add_all() -> None:
    p = Population()
    p.add_all([_genome(0), _genome(1), _genome(2)])
    assert len(p) == 3


def test_remove_genome() -> None:
    p = Population()
    g = _genome(0)
    p.add(g)
    p.remove(g)
    assert g not in p


def test_remove_nonexistent_returns_false() -> None:
    p = Population()
    assert p.remove(_genome(99)) is False


def test_remove_by_id() -> None:
    p = Population()
    g = _genome(5)
    p.add(g)
    p.remove_by_id(g.id)
    assert g not in p


def test_remove_dead_genomes() -> None:
    p = Population()
    alive = _genome(0)
    dead = _genome(1)
    dead.mark_for_death()
    p.add(alive)
    p.add(dead)
    p.remove_dead_genomes()
    assert alive in p
    assert dead not in p
    assert len(p) == 1


# ---------------------------------------------------------------------------
# Iteration / get
# ---------------------------------------------------------------------------


def test_iterate_over_genomes() -> None:
    p = Population()
    gs = [_genome(i) for i in range(3)]
    p.add_all(gs)
    assert set(p) == set(gs)


def test_get_by_id() -> None:
    p = Population()
    g = _genome(7)
    p.add(g)
    assert p.get(g.id) is g


def test_get_missing_returns_none() -> None:
    p = Population()
    assert p.get(XId("Genome", (99,))) is None


def test_ids_returns_all_genome_ids() -> None:
    p = Population()
    gs = [_genome(i) for i in range(4)]
    p.add_all(gs)
    assert p.ids() == {g.id for g in gs}


# ---------------------------------------------------------------------------
# genome_id_num tracking
# ---------------------------------------------------------------------------


def test_genome_id_num_tracks_highest_instance() -> None:
    p = Population()
    p.add(_genome(3))
    assert p.genome_id_num == 4  # next available is 3+1


def test_genome_id_num_increases_monotonically() -> None:
    p = Population()
    p.add(_genome(0))
    p.add(_genome(5))
    assert p.genome_id_num == 6


# ---------------------------------------------------------------------------
# refresh_stats — averages
# ---------------------------------------------------------------------------


def test_refresh_stats_computes_average_fitness() -> None:
    p = Population()
    p.add(_genome(0, fitness=1.0))
    p.add(_genome(1, fitness=3.0))
    p.refresh_stats()
    assert p.get_average("fitness") == pytest.approx(2.0)


def test_refresh_stats_empty_population_no_op() -> None:
    p = Population()
    p.refresh_stats()  # must not raise
    assert p.get_average("fitness") is None


# ---------------------------------------------------------------------------
# refresh_stats — highest / lowest
# ---------------------------------------------------------------------------


def test_refresh_stats_highest_by_fitness() -> None:
    p = Population()
    g_low = _genome(0, fitness=1.0)
    g_high = _genome(1, fitness=5.0)
    p.add(g_low)
    p.add(g_high)
    p.refresh_stats()
    assert p.get_highest("fitness") is g_high


def test_refresh_stats_lowest_by_fitness() -> None:
    p = Population()
    g_low = _genome(0, fitness=1.0)
    g_high = _genome(1, fitness=5.0)
    p.add(g_low)
    p.add(g_high)
    p.refresh_stats()
    assert p.get_lowest("fitness") is g_low


def test_get_highest_returns_none_before_refresh() -> None:
    p = Population()
    p.add(_genome(0, fitness=1.0))
    assert p.get_highest("fitness") is None


# ---------------------------------------------------------------------------
# refresh_stats — ever-best tracking and age_last_improved
# ---------------------------------------------------------------------------


def test_highest_ever_set_on_first_refresh() -> None:
    p = Population()
    g = _genome(0, fitness=3.0)
    p.add(g)
    p.refresh_stats()
    assert p.get_highest_ever("fitness") is g


def test_highest_ever_updated_when_fitness_improves() -> None:
    p = Population()
    g1 = _genome(0, fitness=2.0)
    p.add(g1)
    p.refresh_stats()

    g2 = _genome(1, fitness=5.0)
    p.add(g2)
    p.refresh_stats()
    assert p.get_highest_ever("fitness") is g2


def test_highest_ever_not_updated_when_fitness_drops() -> None:
    p = Population()
    g1 = _genome(0, fitness=5.0)
    p.add(g1)
    p.refresh_stats()

    g2 = _genome(1, fitness=2.0)
    p.remove(g1)
    p.add(g2)
    p.refresh_stats()
    assert p.get_highest_ever("fitness") is g1


def test_age_last_improved_updates_when_best_fitness_improves() -> None:
    p = Population()
    g1 = _genome(0, fitness=1.0)
    p.add(g1)
    p.refresh_stats()
    p.increment_age()  # age becomes 1

    g2 = _genome(1, fitness=3.0)
    p.add(g2)
    p.refresh_stats()
    assert p.age_last_improved == 1


def test_age_last_improved_not_updated_when_fitness_same() -> None:
    p = Population()
    g = _genome(0, fitness=5.0)
    p.add(g)
    p.refresh_stats()
    initial = p.age_last_improved
    p.increment_age()
    p.refresh_stats()
    assert p.age_last_improved == initial


# ---------------------------------------------------------------------------
# increment_age
# ---------------------------------------------------------------------------


def test_increment_age_increments_population_age() -> None:
    p = Population()
    p.increment_age()
    p.increment_age()
    assert p.age == 2


def test_increment_age_increments_all_genome_ages() -> None:
    p = Population()
    gs = [_genome(i) for i in range(3)]
    p.add_all(gs)
    p.increment_age()
    p.increment_age()
    for g in gs:
        assert g.age == 2
