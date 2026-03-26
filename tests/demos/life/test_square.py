"""Tests for xnet.demos.life.square: State, Square."""

import pytest

from xnet.demos.life.square import Square, State


# ---------------------------------------------------------------------------
# State
# ---------------------------------------------------------------------------


def test_state_populated_value() -> None:
    assert State.POPULATED.value == "*"


def test_state_unpopulated_value() -> None:
    assert State.UNPOPULATED.value == "."


def test_state_enum_has_two_members() -> None:
    assert len(State) == 2


# ---------------------------------------------------------------------------
# Square construction
# ---------------------------------------------------------------------------


def test_square_initial_state_populated() -> None:
    s = Square(State.POPULATED)
    assert s.state is State.POPULATED


def test_square_initial_state_unpopulated() -> None:
    s = Square(State.UNPOPULATED)
    assert s.state is State.UNPOPULATED


# ---------------------------------------------------------------------------
# Square.calculate (snapshot)
# ---------------------------------------------------------------------------


def test_calculate_with_no_neighbors_does_not_raise() -> None:
    s = Square(State.POPULATED)
    s.calculate()  # should not raise


def test_calculate_snapshots_neighbor_state() -> None:
    """State changes to neighbours after calculate() must not affect update()."""
    center = Square(State.POPULATED)
    # Two isolated neighbours: they will die on their own update (0 other neighbours)
    n1 = Square(State.POPULATED)
    n2 = Square(State.POPULATED)
    center.add_neighbor(n1)
    center.add_neighbor(n2)
    center.calculate()  # snapshot captures 2 POPULATED neighbours
    # Kill n1 and n2 *after* the snapshot
    n1.calculate()
    n1.update()  # POPULATED with 0 neighbours → dies
    n2.calculate()
    n2.update()  # POPULATED with 0 neighbours → dies
    assert n1.state is State.UNPOPULATED
    assert n2.state is State.UNPOPULATED
    # center.update() must use the snapshot (2 populated) → center survives
    center.update()
    assert center.state is State.POPULATED


# ---------------------------------------------------------------------------
# Square.update — 23/3 rule, no external neighbors
# ---------------------------------------------------------------------------


def test_populated_with_2_neighbors_survives() -> None:
    center = Square(State.POPULATED)
    for _ in range(2):
        n = Square(State.POPULATED)
        center.add_neighbor(n)
    center.calculate()
    center.update()
    assert center.state is State.POPULATED


def test_populated_with_3_neighbors_survives() -> None:
    center = Square(State.POPULATED)
    for _ in range(3):
        n = Square(State.POPULATED)
        center.add_neighbor(n)
    center.calculate()
    center.update()
    assert center.state is State.POPULATED


def test_populated_with_1_neighbor_dies() -> None:
    center = Square(State.POPULATED)
    center.add_neighbor(Square(State.POPULATED))
    center.calculate()
    center.update()
    assert center.state is State.UNPOPULATED


def test_populated_with_4_neighbors_dies() -> None:
    center = Square(State.POPULATED)
    for _ in range(4):
        center.add_neighbor(Square(State.POPULATED))
    center.calculate()
    center.update()
    assert center.state is State.UNPOPULATED


def test_populated_with_0_neighbors_dies() -> None:
    center = Square(State.POPULATED)
    center.calculate()
    center.update()
    assert center.state is State.UNPOPULATED


def test_unpopulated_with_3_neighbors_becomes_populated() -> None:
    center = Square(State.UNPOPULATED)
    for _ in range(3):
        center.add_neighbor(Square(State.POPULATED))
    center.calculate()
    center.update()
    assert center.state is State.POPULATED


def test_unpopulated_with_2_neighbors_stays_unpopulated() -> None:
    center = Square(State.UNPOPULATED)
    for _ in range(2):
        center.add_neighbor(Square(State.POPULATED))
    center.calculate()
    center.update()
    assert center.state is State.UNPOPULATED


def test_unpopulated_with_4_neighbors_stays_unpopulated() -> None:
    center = Square(State.UNPOPULATED)
    for _ in range(4):
        center.add_neighbor(Square(State.POPULATED))
    center.calculate()
    center.update()
    assert center.state is State.UNPOPULATED


# ---------------------------------------------------------------------------
# Square.update — external neighbour counts
# ---------------------------------------------------------------------------


def test_external_populated_count_contributes_to_rule() -> None:
    # Unpopulated cell, 2 internal populated neighbors + 1 external = 3 → born
    center = Square(State.UNPOPULATED)
    for _ in range(2):
        center.add_neighbor(Square(State.POPULATED))
    center.calculate()
    center.update(external_populated=1)
    assert center.state is State.POPULATED


def test_external_zero_has_no_effect() -> None:
    center = Square(State.POPULATED)
    for _ in range(2):
        center.add_neighbor(Square(State.POPULATED))
    center.calculate()
    center.update(external_populated=0)
    assert center.state is State.POPULATED


def test_external_count_can_trigger_overcrowding() -> None:
    # Populated cell with 2 internal + 2 external = 4 → dies
    center = Square(State.POPULATED)
    for _ in range(2):
        center.add_neighbor(Square(State.POPULATED))
    center.calculate()
    center.update(external_populated=2)
    assert center.state is State.UNPOPULATED
