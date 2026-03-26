"""Tests for xnet.xevolution.operator: operators and OperatorSelecter."""

import pytest

from xnet.xevolution.genome import Genome
from xnet.xevolution.operator import (
    CopyCrossoverOperator,
    CopyMutateOperator,
    MutateOperator,
    OperationFailed,
    OperatorSelecter,
)
from xnet.xutil import random_utils as ru


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _genome(n: int, data: object = "data") -> Genome:
    return Genome(n, data)


def _factory(id_number: int, data: object) -> Genome:
    return Genome(id_number, data)


class _FailingMutator(MutateOperator):
    def mutate(self, id_number: int, genome: Genome) -> Genome:
        raise OperationFailed("always fails")


class _SucceedingMutator(MutateOperator):
    def mutate(self, id_number: int, genome: Genome) -> Genome:
        return _factory(id_number, genome.data)


# ---------------------------------------------------------------------------
# OperationFailed
# ---------------------------------------------------------------------------


def test_operation_failed_is_exception() -> None:
    with pytest.raises(OperationFailed):
        raise OperationFailed("test")


# ---------------------------------------------------------------------------
# OperatorSelecter construction
# ---------------------------------------------------------------------------


def test_selecter_starts_empty() -> None:
    s: OperatorSelecter[MutateOperator] = OperatorSelecter()
    assert s.available() == 0
    assert s.size() == 0


def test_selecter_from_dict() -> None:
    op = _SucceedingMutator()
    s: OperatorSelecter[MutateOperator] = OperatorSelecter({op: 1.0})
    assert s.available() == 1
    assert s.size() == 1


# ---------------------------------------------------------------------------
# add / remove
# ---------------------------------------------------------------------------


def test_add_operator() -> None:
    s: OperatorSelecter[MutateOperator] = OperatorSelecter()
    op = _SucceedingMutator()
    s.add(op, 1.0)
    assert s.available() == 1


def test_add_replaces_existing_operator() -> None:
    s: OperatorSelecter[MutateOperator] = OperatorSelecter()
    op = _SucceedingMutator()
    s.add(op, 1.0)
    s.add(op, 2.0)
    assert s.available() == 1


def test_remove_operator() -> None:
    s: OperatorSelecter[MutateOperator] = OperatorSelecter()
    op = _SucceedingMutator()
    s.add(op, 1.0)
    s.remove(op)
    assert s.available() == 0
    assert s.size() == 0


# ---------------------------------------------------------------------------
# select
# ---------------------------------------------------------------------------


def test_select_with_one_operator_returns_it() -> None:
    op = _SucceedingMutator()
    s: OperatorSelecter[MutateOperator] = OperatorSelecter({op: 1.0})
    result = s.select()
    assert result is op


def test_select_moves_operator_to_removed_pool() -> None:
    op = _SucceedingMutator()
    s: OperatorSelecter[MutateOperator] = OperatorSelecter({op: 1.0})
    s.select()
    assert s.available() == 0
    assert s.size() == 1  # still in removed pool


def test_select_on_empty_raises() -> None:
    s: OperatorSelecter[MutateOperator] = OperatorSelecter()
    with pytest.raises(RuntimeError):
        s.select()


def test_select_exhausts_all_operators() -> None:
    op1 = _SucceedingMutator()
    op2 = _SucceedingMutator()
    s: OperatorSelecter[MutateOperator] = OperatorSelecter({op1: 1.0, op2: 1.0})
    s.select()
    s.select()
    assert s.available() == 0
    assert s.size() == 2


# ---------------------------------------------------------------------------
# reset
# ---------------------------------------------------------------------------


def test_reset_restores_selected_operators() -> None:
    op = _SucceedingMutator()
    s: OperatorSelecter[MutateOperator] = OperatorSelecter({op: 1.0})
    s.select()
    s.reset()
    assert s.available() == 1


def test_op_set_includes_all_operators() -> None:
    op1 = _SucceedingMutator()
    op2 = _FailingMutator()
    s: OperatorSelecter[MutateOperator] = OperatorSelecter({op1: 1.0, op2: 1.0})
    s.select()
    assert op1 in s.op_set() or op2 in s.op_set()
    assert s.op_set() == {op1, op2}


# ---------------------------------------------------------------------------
# CopyMutateOperator
# ---------------------------------------------------------------------------


def test_copy_mutate_produces_genome_with_same_data() -> None:
    op = CopyMutateOperator(_factory)
    parent = _genome(0, "mydata")
    child = op.mutate(1, parent)
    assert child.data == "mydata"


def test_copy_mutate_uses_provided_id_number() -> None:
    op = CopyMutateOperator(_factory)
    parent = _genome(0, "d")
    child = op.mutate(7, parent)
    assert child.id.instance_nums[-1] == 7


def test_copy_mutate_does_not_raise_operation_failed() -> None:
    op = CopyMutateOperator(_factory)
    parent = _genome(0, "d")
    child = op.mutate(1, parent)  # should not raise
    assert child is not None


# ---------------------------------------------------------------------------
# CopyCrossoverOperator
# ---------------------------------------------------------------------------


def test_copy_crossover_invalid_probability_raises() -> None:
    with pytest.raises(ValueError):
        CopyCrossoverOperator(_factory, copy_first_probability=1.5)


def test_copy_crossover_copy_first_always_uses_genome1() -> None:
    ru.set_seed(42)
    op = CopyCrossoverOperator(_factory, copy_first_probability=1.0)
    g1 = _genome(0, "parent1data")
    g2 = _genome(1, "parent2data")
    child = op.crossover(2, g1, g2)
    assert child.data == "parent1data"


def test_copy_crossover_copy_second_always_uses_genome2() -> None:
    ru.set_seed(42)
    op = CopyCrossoverOperator(_factory, copy_first_probability=0.0)
    g1 = _genome(0, "parent1data")
    g2 = _genome(1, "parent2data")
    child = op.crossover(2, g1, g2)
    assert child.data == "parent2data"


def test_copy_crossover_uses_provided_id_number() -> None:
    op = CopyCrossoverOperator(_factory, copy_first_probability=1.0)
    g1 = _genome(0, "d1")
    g2 = _genome(1, "d2")
    child = op.crossover(99, g1, g2)
    assert child.id.instance_nums[-1] == 99


def test_copy_crossover_does_not_raise_operation_failed() -> None:
    op = CopyCrossoverOperator(_factory)
    g1 = _genome(0, "d1")
    g2 = _genome(1, "d2")
    child = op.crossover(2, g1, g2)
    assert child is not None
