"""Tests for xnet.xutil.binary_indexed_tree: BinaryIndexedTree."""

import pytest

from xnet.xutil.binary_indexed_tree import BinaryIndexedTree


# ---------------------------------------------------------------------------
# Construction
# ---------------------------------------------------------------------------


def test_default_size_is_power_of_two() -> None:
    bit = BinaryIndexedTree()
    assert bit.max_index >= 16
    assert bit.max_index & (bit.max_index - 1) == 0  # power of 2


def test_custom_size_power_of_two() -> None:
    bit = BinaryIndexedTree(8)
    assert bit.max_index == 8


def test_custom_size_non_power_of_two_rounds_up() -> None:
    bit = BinaryIndexedTree(5)
    assert bit.max_index == 8


def test_custom_size_exactly_power_of_two() -> None:
    bit = BinaryIndexedTree(4)
    assert bit.max_index == 4


def test_zero_size_raises() -> None:
    with pytest.raises(ValueError):
        BinaryIndexedTree(0)


def test_negative_size_raises() -> None:
    with pytest.raises(ValueError):
        BinaryIndexedTree(-1)


def test_initial_total_frequency_is_zero() -> None:
    assert BinaryIndexedTree(8).get_total_frequency() == 0


# ---------------------------------------------------------------------------
# update and get_frequency
# ---------------------------------------------------------------------------


def test_update_returns_new_frequency() -> None:
    bit = BinaryIndexedTree(8)
    result = bit.update(1, 5)
    assert result == 5


def test_update_accumulates() -> None:
    bit = BinaryIndexedTree(8)
    bit.update(3, 4)
    bit.update(3, 2)
    assert bit.get_frequency(3) == 6


def test_update_negative_reduces_frequency() -> None:
    bit = BinaryIndexedTree(8)
    bit.update(2, 10)
    bit.update(2, -3)
    assert bit.get_frequency(2) == 7


def test_update_makes_frequency_negative_raises() -> None:
    bit = BinaryIndexedTree(8)
    bit.update(1, 3)
    with pytest.raises(ValueError):
        bit.update(1, -4)


def test_update_index_zero_raises() -> None:
    with pytest.raises(ValueError):
        BinaryIndexedTree(8).update(0, 1)


def test_update_index_beyond_max_raises() -> None:
    bit = BinaryIndexedTree(8)
    with pytest.raises(ValueError):
        bit.update(9, 1)


# ---------------------------------------------------------------------------
# get_total_frequency
# ---------------------------------------------------------------------------


def test_total_frequency_equals_sum_of_updates() -> None:
    bit = BinaryIndexedTree(8)
    bit.update(1, 3)
    bit.update(4, 7)
    bit.update(8, 2)
    assert bit.get_total_frequency() == 12


# ---------------------------------------------------------------------------
# get_cumulative_frequency
# ---------------------------------------------------------------------------


def test_cumulative_frequency_single_update() -> None:
    bit = BinaryIndexedTree(8)
    bit.update(3, 5)
    assert bit.get_cumulative_frequency(3) == 5
    assert bit.get_cumulative_frequency(2) == 0
    assert bit.get_cumulative_frequency(4) == 5


def test_cumulative_frequency_multiple_updates() -> None:
    bit = BinaryIndexedTree(8)
    # freq: [0, 2, 0, 3, 0, 4, 0, 0, 0]  (1-indexed)
    bit.update(1, 2)
    bit.update(3, 3)
    bit.update(5, 4)
    assert bit.get_cumulative_frequency(1) == 2
    assert bit.get_cumulative_frequency(3) == 5  # 2 + 3
    assert bit.get_cumulative_frequency(5) == 9  # 2 + 3 + 4
    assert bit.get_cumulative_frequency(8) == 9


# ---------------------------------------------------------------------------
# get_index
# ---------------------------------------------------------------------------


def test_get_index_exact_match() -> None:
    bit = BinaryIndexedTree(8)
    bit.update(1, 2)
    bit.update(2, 3)
    # cumfreq at 1 = 2, at 2..8 = 5 (total).
    # get_index(2): binary search consumes tree[1]=2 at bitmask=1 → returns 1. ✓
    assert bit.get_index(2) == 1
    # get_index(5): bitmask=8 step consumes tree[8]=5 in one shot (index becomes
    # max_index), loop exits immediately → returns max_index (8), not 2.
    # This matches Java's algorithm exactly: the greedy descent takes the largest
    # available step when the whole-tree sum fits the remaining value.
    assert bit.get_index(5) == 8


def test_get_index_zero_returns_zero() -> None:
    bit = BinaryIndexedTree(8)
    bit.update(1, 5)
    assert bit.get_index(0) == 0


def test_get_index_beyond_cumfreq_returns_negative() -> None:
    bit = BinaryIndexedTree(8)
    bit.update(1, 3)
    # cumfreq at 1 = 3; asking for 2 (not a boundary) should return negative
    idx = bit.get_index(2)
    assert idx < 0


def test_get_index_out_of_range_raises() -> None:
    bit = BinaryIndexedTree(8)
    bit.update(1, 5)
    with pytest.raises(ValueError):
        bit.get_index(6)  # total is 5, so 6 is out of range

    with pytest.raises(ValueError):
        bit.get_index(-1)


# ---------------------------------------------------------------------------
# ensure_index
# ---------------------------------------------------------------------------


def test_ensure_index_expands_capacity() -> None:
    bit = BinaryIndexedTree(4)
    assert bit.max_index == 4
    bit.ensure_index(5)
    assert bit.max_index == 8


def test_ensure_index_noop_when_within_capacity() -> None:
    bit = BinaryIndexedTree(8)
    bit.ensure_index(8)  # already fits
    assert bit.max_index == 8


def test_ensure_index_preserves_existing_data() -> None:
    bit = BinaryIndexedTree(4)
    bit.update(1, 10)
    bit.update(4, 5)
    bit.ensure_index(5)
    # Existing frequencies should be intact after expansion.
    assert bit.get_frequency(1) == 10
    assert bit.get_frequency(4) == 5
    assert bit.get_total_frequency() == 15


def test_update_after_ensure_index() -> None:
    bit = BinaryIndexedTree(4)
    bit.ensure_index(5)
    bit.update(5, 7)
    assert bit.get_frequency(5) == 7
    assert bit.get_total_frequency() == 7


# ---------------------------------------------------------------------------
# Consistency invariant
# ---------------------------------------------------------------------------


def test_cumulative_frequency_at_max_equals_total() -> None:
    bit = BinaryIndexedTree(8)
    for i in range(1, 9):
        bit.update(i, i)  # freq at i = i
    assert bit.get_cumulative_frequency(bit.max_index) == bit.get_total_frequency()
