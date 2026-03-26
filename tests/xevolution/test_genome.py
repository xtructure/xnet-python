"""Tests for xnet.xevolution.genome: Genome class."""

import pytest

from xnet.xevolution.genome import GENOME_BASE_ID, Genome
from xnet.xutil.id import XId


# ---------------------------------------------------------------------------
# Construction
# ---------------------------------------------------------------------------


def test_genome_id_is_child_of_base() -> None:
    g = Genome(3, "data")
    assert g.id == GENOME_BASE_ID.create_child(3)


def test_genome_stores_data() -> None:
    g = Genome(0, "hello")
    assert g.data == "hello"


def test_genome_none_data_raises() -> None:
    with pytest.raises(ValueError):
        Genome(0, None)


def test_genome_accepts_non_string_data() -> None:
    g = Genome(1, [1, 2, 3])
    assert g.data == [1, 2, 3]


# ---------------------------------------------------------------------------
# Default attribute values
# ---------------------------------------------------------------------------


def test_fitness_default_zero() -> None:
    g = Genome(0, "d")
    assert g.fitness == 0.0


def test_complexity_default_zero() -> None:
    g = Genome(0, "d")
    assert g.complexity == 0.0


def test_eval_count_default_zero() -> None:
    g = Genome(0, "d")
    assert g.eval_count == 0


def test_death_mark_default_false() -> None:
    g = Genome(0, "d")
    assert g.is_marked_for_death() is False


def test_age_default_zero() -> None:
    g = Genome(0, "d")
    assert g.age == 0


def test_parent_ids_default_none() -> None:
    g = Genome(0, "d")
    assert g.parent1_id is None
    assert g.parent2_id is None


def test_applied_op_default_none() -> None:
    g = Genome(0, "d")
    assert g.applied_op is None


# ---------------------------------------------------------------------------
# Attribute mutation
# ---------------------------------------------------------------------------


def test_set_fitness() -> None:
    g = Genome(0, "d")
    g.fitness = 3.14
    assert g.fitness == pytest.approx(3.14)


def test_set_complexity() -> None:
    g = Genome(0, "d")
    g.complexity = 2.71
    assert g.complexity == pytest.approx(2.71)


def test_increment_eval_count() -> None:
    g = Genome(0, "d")
    g.increment_eval_count()
    g.increment_eval_count()
    assert g.eval_count == 2


def test_mark_for_death() -> None:
    g = Genome(0, "d")
    g.mark_for_death()
    assert g.is_marked_for_death() is True


def test_increment_age() -> None:
    g = Genome(0, "d")
    g.increment_age()
    g.increment_age()
    assert g.age == 2


def test_set_parent_ids() -> None:
    g = Genome(0, "d")
    p1 = XId("Genome", (1,))
    p2 = XId("Genome", (2,))
    g.parent1_id = p1
    g.parent2_id = p2
    assert g.parent1_id == p1
    assert g.parent2_id == p2


def test_set_applied_op() -> None:
    g = Genome(0, "d")
    g.applied_op = "CopyMutateOperator"
    assert g.applied_op == "CopyMutateOperator"


# ---------------------------------------------------------------------------
# Equality, hash, ordering
# ---------------------------------------------------------------------------


def test_genomes_with_same_id_are_equal() -> None:
    g1 = Genome(5, "a")
    g2 = Genome(5, "b")
    assert g1 == g2


def test_genomes_with_different_ids_not_equal() -> None:
    g1 = Genome(1, "a")
    g2 = Genome(2, "a")
    assert g1 != g2


def test_genome_hash_consistent_with_equality() -> None:
    g1 = Genome(5, "a")
    g2 = Genome(5, "b")
    assert hash(g1) == hash(g2)


def test_genome_usable_in_set() -> None:
    g1 = Genome(0, "x")
    g2 = Genome(0, "y")
    s = {g1, g2}
    assert len(s) == 1


def test_genomes_orderable_by_id() -> None:
    g0 = Genome(0, "a")
    g1 = Genome(1, "b")
    assert g0 < g1


# ---------------------------------------------------------------------------
# String representation
# ---------------------------------------------------------------------------


def test_str_returns_id_string() -> None:
    g = Genome(7, "d")
    assert str(g) == str(GENOME_BASE_ID.create_child(7))
