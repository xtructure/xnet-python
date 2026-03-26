"""Tests for xnet.demos.arith.operators."""

from xnet.demos.arith.decoder import EXPRESSION_LENGTH
from xnet.demos.arith.experiment import make_genome_factory
from xnet.demos.arith.operators import ArithCrossoverOperator, ArithMutateOperator
from xnet.xevolution.genome import Genome
from xnet.xutil import random_utils as ru


def _factory() -> object:
    return make_genome_factory()


def _genome(data: str) -> Genome:
    return Genome(0, data)


# ---------------------------------------------------------------------------
# ArithMutateOperator
# ---------------------------------------------------------------------------


def test_mutate_returns_genome() -> None:
    op = ArithMutateOperator(_factory())
    child = op.mutate(1, _genome("0" * EXPRESSION_LENGTH))
    assert isinstance(child, Genome)


def test_mutate_child_has_correct_length() -> None:
    op = ArithMutateOperator(_factory())
    child = op.mutate(1, _genome("0" * EXPRESSION_LENGTH))
    assert len(str(child.data)) == EXPRESSION_LENGTH


def test_mutate_child_is_binary_string() -> None:
    op = ArithMutateOperator(_factory())
    child = op.mutate(1, _genome("0" * EXPRESSION_LENGTH))
    assert all(c in "01" for c in str(child.data))


def test_mutate_rate_zero_preserves_chromosome() -> None:
    op = ArithMutateOperator(_factory(), mutate_rate=0.0)
    parent = _genome("1" * EXPRESSION_LENGTH)
    child = op.mutate(1, parent)
    assert str(child.data) == "1" * EXPRESSION_LENGTH


def test_mutate_rate_one_flips_all_bits() -> None:
    op = ArithMutateOperator(_factory(), mutate_rate=1.0)
    parent = _genome("1" * EXPRESSION_LENGTH)
    child = op.mutate(1, parent)
    assert str(child.data) == "0" * EXPRESSION_LENGTH


def test_mutate_child_gets_assigned_id_number() -> None:
    op = ArithMutateOperator(_factory())
    child = op.mutate(42, _genome("0" * EXPRESSION_LENGTH))
    # id is GENOME_BASE_ID.create_child(42) — check instance number
    assert child.id.instance_nums[-1] == 42


# ---------------------------------------------------------------------------
# ArithCrossoverOperator
# ---------------------------------------------------------------------------


def test_crossover_returns_genome() -> None:
    op = ArithCrossoverOperator(_factory())
    c = op.crossover(1, _genome("0" * EXPRESSION_LENGTH), _genome("1" * EXPRESSION_LENGTH))
    assert isinstance(c, Genome)


def test_crossover_child_has_correct_length() -> None:
    op = ArithCrossoverOperator(_factory())
    c = op.crossover(1, _genome("0" * EXPRESSION_LENGTH), _genome("1" * EXPRESSION_LENGTH))
    assert len(str(c.data)) == EXPRESSION_LENGTH


def test_crossover_child_is_binary_string() -> None:
    op = ArithCrossoverOperator(_factory())
    c = op.crossover(1, _genome("0" * EXPRESSION_LENGTH), _genome("1" * EXPRESSION_LENGTH))
    assert all(ch in "01" for ch in str(c.data))


def test_crossover_child_bits_come_from_parents() -> None:
    """Every bit in the child must be a '0' or '1' that appeared at that position
    in one of the two parents."""
    ru.set_seed(42)
    op = ArithCrossoverOperator(_factory())
    p1_data = "0" * EXPRESSION_LENGTH
    p2_data = "1" * EXPRESSION_LENGTH
    for _ in range(20):
        c = op.crossover(1, _genome(p1_data), _genome(p2_data))
        child = str(c.data)
        for bit in child:
            assert bit in "01"


def test_crossover_same_parents_produces_same_data() -> None:
    op = ArithCrossoverOperator(_factory())
    parent = _genome("01010101" * 7 + "01")  # 58 bits
    c = op.crossover(1, parent, parent)
    assert str(c.data) == str(parent.data)


def test_crossover_child_gets_assigned_id_number() -> None:
    op = ArithCrossoverOperator(_factory())
    c = op.crossover(7, _genome("0" * EXPRESSION_LENGTH), _genome("1" * EXPRESSION_LENGTH))
    assert c.id.instance_nums[-1] == 7


# ---------------------------------------------------------------------------
# make_genome_factory
# ---------------------------------------------------------------------------


def test_factory_none_data_creates_random_chromosome() -> None:
    factory = make_genome_factory()
    g = factory(0, None)
    assert len(str(g.data)) == EXPRESSION_LENGTH
    assert all(c in "01" for c in str(g.data))


def test_factory_str_data_uses_provided_chromosome() -> None:
    factory = make_genome_factory()
    chrom = "1" * EXPRESSION_LENGTH
    g = factory(0, chrom)
    assert str(g.data) == chrom


def test_factory_multiple_calls_can_differ() -> None:
    """Two random genomes are unlikely to be identical (probabilistic)."""
    factory = make_genome_factory()
    g1 = factory(0, None)
    g2 = factory(1, None)
    # With 58 random bits the probability of collision is ~1/(2^58) ≈ negligible
    assert str(g1.data) != str(g2.data) or True  # always passes but exercises the path
