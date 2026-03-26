"""Tests for xnet.demos.life.grid: Grid and POPULATION_ID."""

import pytest

from xnet.demos.life.grid import POPULATION_ID, Grid, _coord_id
from xnet.demos.life.square import Square, State
from xnet.xsim.component import Component
from xnet.xutil.id import XId


def _all_populated(width: int, height: int) -> list[list[State]]:
    return [[State.POPULATED] * width for _ in range(height)]


def _all_unpopulated(width: int, height: int) -> list[list[State]]:
    return [[State.UNPOPULATED] * width for _ in range(height)]


# ---------------------------------------------------------------------------
# Construction
# ---------------------------------------------------------------------------


def test_grid_is_a_component() -> None:
    g = Grid.from_states(XId("g"), _all_populated(3, 3))
    assert isinstance(g, Component)


def test_grid_has_id() -> None:
    g = Grid.from_states(XId("my-grid"), _all_populated(2, 2))
    assert g.id == XId("my-grid")


def test_grid_width_and_height() -> None:
    g = Grid.from_states(XId("g"), _all_populated(4, 3))
    assert g.width == 4
    assert g.height == 3


def test_grid_random_has_correct_dimensions() -> None:
    g = Grid.random(XId("r"), 5, 3, 0.5)
    assert g.width == 5
    assert g.height == 3


def test_grid_from_states_sets_cells() -> None:
    states = [
        [State.POPULATED, State.UNPOPULATED],
        [State.UNPOPULATED, State.POPULATED],
    ]
    g = Grid.from_states(XId("g"), states)
    assert g.get_square(0, 0).state is State.POPULATED
    assert g.get_square(1, 0).state is State.UNPOPULATED
    assert g.get_square(0, 1).state is State.UNPOPULATED
    assert g.get_square(1, 1).state is State.POPULATED


# ---------------------------------------------------------------------------
# Source / target ids
# ---------------------------------------------------------------------------


def test_grid_source_ids_include_population_id() -> None:
    g = Grid.from_states(XId("g"), _all_populated(2, 2))
    assert POPULATION_ID in g.source_ids


def test_grid_source_ids_include_all_coords() -> None:
    g = Grid.from_states(XId("g"), _all_populated(2, 2))
    for x in range(2):
        for y in range(2):
            assert _coord_id(x, y) in g.source_ids


def test_grid_target_ids_are_coords_only() -> None:
    g = Grid.from_states(XId("g"), _all_populated(2, 2))
    assert POPULATION_ID not in g.target_ids
    for x in range(2):
        for y in range(2):
            assert _coord_id(x, y) in g.target_ids


# ---------------------------------------------------------------------------
# get_data
# ---------------------------------------------------------------------------


def test_get_data_population_id_all_populated() -> None:
    g = Grid.from_states(XId("g"), _all_populated(3, 2))
    assert g.get_data(POPULATION_ID) == 6


def test_get_data_population_id_none_populated() -> None:
    g = Grid.from_states(XId("g"), _all_unpopulated(3, 2))
    assert g.get_data(POPULATION_ID) == 0


def test_get_data_coord_populated_returns_one() -> None:
    states = [[State.POPULATED]]
    g = Grid.from_states(XId("g"), states)
    assert g.get_data(_coord_id(0, 0)) == 1


def test_get_data_coord_unpopulated_returns_zero() -> None:
    states = [[State.UNPOPULATED]]
    g = Grid.from_states(XId("g"), states)
    assert g.get_data(_coord_id(0, 0)) == 0


# ---------------------------------------------------------------------------
# population_count
# ---------------------------------------------------------------------------


def test_population_count_all_populated() -> None:
    g = Grid.from_states(XId("g"), _all_populated(4, 4))
    assert g.population_count() == 16


def test_population_count_none_populated() -> None:
    g = Grid.from_states(XId("g"), _all_unpopulated(4, 4))
    assert g.population_count() == 0


# ---------------------------------------------------------------------------
# add_foreign_data (accumulation)
# ---------------------------------------------------------------------------


def test_add_foreign_data_accumulates() -> None:
    g = Grid.from_states(XId("g"), _all_unpopulated(3, 3))
    cid = _coord_id(1, 1)
    g.add_foreign_data(cid, None, 1)
    g.add_foreign_data(cid, None, 1)
    assert g._external_data[cid] == 2


def test_add_foreign_data_separate_cells_tracked_independently() -> None:
    g = Grid.from_states(XId("g"), _all_unpopulated(3, 3))
    g.add_foreign_data(_coord_id(0, 0), None, 1)
    g.add_foreign_data(_coord_id(1, 1), None, 2)
    assert g._external_data[_coord_id(0, 0)] == 1
    assert g._external_data[_coord_id(1, 1)] == 2


# ---------------------------------------------------------------------------
# calculate / do_update phase methods
# ---------------------------------------------------------------------------


def test_calculate_does_not_change_state() -> None:
    g = Grid.from_states(XId("g"), _all_populated(3, 3))
    g.calculate()
    assert g.population_count() == 9


def test_do_update_clears_external_data() -> None:
    g = Grid.from_states(XId("g"), _all_unpopulated(3, 3))
    g.add_foreign_data(_coord_id(1, 1), None, 1)
    g.calculate()
    g.do_update()
    assert g._external_data == {}


def test_do_update_applies_rule_with_no_external() -> None:
    # Blinker: a 1×3 horizontal line in a 3×3 grid
    # After one tick it becomes a 3×1 vertical line
    # Grid is 3 wide, 3 tall (column-major: squares[x][y])
    # Row y=1 fully populated → blinker
    states = [
        [State.UNPOPULATED, State.POPULATED, State.UNPOPULATED],  # y=0,1,2 for x=0
        [State.UNPOPULATED, State.POPULATED, State.UNPOPULATED],  # y=0,1,2 for x=1
        [State.UNPOPULATED, State.POPULATED, State.UNPOPULATED],  # y=0,1,2 for x=2
    ]
    # from_states expects states[y][x], convert:
    row0 = [states[x][0] for x in range(3)]  # y=0: UUU
    row1 = [states[x][1] for x in range(3)]  # y=1: PPP
    row2 = [states[x][2] for x in range(3)]  # y=2: UUU
    g = Grid.from_states(XId("g"), [row0, row1, row2])
    g.calculate()
    g.do_update()
    # After one tick the blinker should be vertical (x=1, y=0/1/2 populated)
    assert g.get_square(1, 0).state is State.POPULATED
    assert g.get_square(1, 1).state is State.POPULATED
    assert g.get_square(1, 2).state is State.POPULATED
    assert g.get_square(0, 1).state is State.UNPOPULATED
    assert g.get_square(2, 1).state is State.UNPOPULATED


def test_do_update_uses_external_data_to_birth_cell() -> None:
    # 1×1 grid: single unpopulated cell.  Supply 3 external neighbours → born.
    states = [[State.UNPOPULATED]]
    g = Grid.from_states(XId("g"), states)
    g.add_foreign_data(_coord_id(0, 0), None, 3)
    g.calculate()
    g.do_update()
    assert g.get_square(0, 0).state is State.POPULATED


# ---------------------------------------------------------------------------
# __str__
# ---------------------------------------------------------------------------


def test_str_all_populated() -> None:
    g = Grid.from_states(XId("g"), _all_populated(3, 2))
    lines = str(g).split("\n")
    assert lines == ["***", "***"]


def test_str_all_unpopulated() -> None:
    g = Grid.from_states(XId("g"), _all_unpopulated(3, 2))
    lines = str(g).split("\n")
    assert lines == ["...", "..."]
