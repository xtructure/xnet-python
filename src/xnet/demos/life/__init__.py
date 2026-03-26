"""Life demo: Conway's Game of Life as an xsim simulation."""

from xnet.demos.life.grid import POPULATION_ID, Grid
from xnet.demos.life.sim import (
    BOTTOM_GRID_ID,
    DEFAULT_COLS,
    DEFAULT_DENSITY,
    DEFAULT_ROWS,
    TOP_GRID_ID,
    make_life_sim,
)
from xnet.demos.life.square import Square, State

__all__ = [
    "POPULATION_ID",
    "Grid",
    "BOTTOM_GRID_ID",
    "DEFAULT_COLS",
    "DEFAULT_DENSITY",
    "DEFAULT_ROWS",
    "TOP_GRID_ID",
    "make_life_sim",
    "Square",
    "State",
]
