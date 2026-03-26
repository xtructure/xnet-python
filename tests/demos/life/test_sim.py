"""Tests for xnet.demos.life.sim: make_life_sim."""

from xnet.demos.life.grid import Grid, POPULATION_ID, _coord_id
from xnet.demos.life.sim import (
    BOTTOM_GRID_ID,
    TOP_GRID_ID,
    make_life_sim,
)
from xnet.xsim.simulation import Simulation, SimulationState
from xnet.xsim.terminator import TickTerminator
from xnet.xutil.id import XId


# ---------------------------------------------------------------------------
# Construction
# ---------------------------------------------------------------------------


def test_make_life_sim_returns_simulation() -> None:
    sim = make_life_sim(XId("s"))
    assert isinstance(sim, Simulation)


def test_make_life_sim_has_top_and_bottom_grids() -> None:
    sim = make_life_sim(XId("s"))
    ids = {c.id for c in sim.components}
    assert TOP_GRID_ID in ids
    assert BOTTOM_GRID_ID in ids


def test_make_life_sim_grids_have_correct_dimensions() -> None:
    sim = make_life_sim(XId("s"), rows=4, cols=6)
    for comp in sim.components:
        if isinstance(comp, Grid):
            assert comp.width == 6
            assert comp.height == 4


def test_make_life_sim_default_dimensions() -> None:
    sim = make_life_sim(XId("s"))
    grids = [c for c in sim.components if isinstance(c, Grid)]
    assert len(grids) == 2
    for g in grids:
        assert g.width == 10
        assert g.height == 5


# ---------------------------------------------------------------------------
# Border wiring
# ---------------------------------------------------------------------------


def test_border_connects_top_to_bottom() -> None:
    """TOP bottom-row squares must have borders (proven by their having borders attached)."""
    sim = make_life_sim(XId("s"), rows=3, cols=4)
    top = next(c for c in sim.components if c.id == TOP_GRID_ID)
    assert isinstance(top, Grid)
    assert len(top._borders) > 0


def test_border_connects_bottom_to_top() -> None:
    sim = make_life_sim(XId("s"), rows=3, cols=4)
    bottom = next(c for c in sim.components if c.id == BOTTOM_GRID_ID)
    assert isinstance(bottom, Grid)
    assert len(bottom._borders) > 0


# ---------------------------------------------------------------------------
# Runnable: a few ticks complete without error
# ---------------------------------------------------------------------------


def test_life_sim_runs_several_ticks() -> None:
    sim = make_life_sim(XId("s"), rows=5, cols=5, density=0.3)
    terminator = TickTerminator(XId("t"), sim, 5)
    sim.add_component(terminator)
    sim.init()
    sim.run()
    assert sim.state == SimulationState.FINISHED
    assert sim.tick == 5


def test_life_sim_population_count_accessible_after_run() -> None:
    sim = make_life_sim(XId("s"), rows=4, cols=4, density=0.5)
    terminator = TickTerminator(XId("t"), sim, 3)
    sim.add_component(terminator)
    sim.init()
    sim.run()
    top = next(c for c in sim.components if c.id == TOP_GRID_ID)
    assert isinstance(top, Grid)
    count = top.population_count()
    assert 0 <= count <= top.width * top.height
