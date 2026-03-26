"""LifeSim: two-grid Conway's Game of Life simulation.

Creates a TOP and BOTTOM ComponentGrid and connects their shared edges via a
Border so that cells on the bottom row of TOP treat cells on the top row of
BOTTOM (and vice-versa) as neighbours.  This implements a vertically-tiled
toroidal-edge topology between the two grids while keeping each grid's
internal neighbourhood strictly non-wrapping.
"""

from __future__ import annotations

from xnet.xsim.border import Address, Border
from xnet.xsim.simulation import Simulation
from xnet.xutil.id import XId

from xnet.demos.life.grid import Grid, _coord_id

TOP_GRID_ID: XId = XId("TOP")
BOTTOM_GRID_ID: XId = XId("BOTTOM")

DEFAULT_ROWS: int = 5
DEFAULT_COLS: int = 10
DEFAULT_DENSITY: float = 0.5


def make_life_sim(
    sim_id: XId,
    rows: int = DEFAULT_ROWS,
    cols: int = DEFAULT_COLS,
    density: float = DEFAULT_DENSITY,
) -> Simulation:
    """Return a Simulation containing two grids wired by a shared-edge border.

    The bottom row of TOP and the top row of BOTTOM are treated as neighbours
    of each other (3-wide diagonal connections, matching the Java demo).
    """
    sim = Simulation(sim_id)

    top = Grid.random(TOP_GRID_ID, cols, rows, density)
    bottom = Grid.random(BOTTOM_GRID_ID, cols, rows, density)

    sim.add_component(top)
    sim.add_component(bottom)

    border = Border()
    border.name_component("top", top)
    border.name_component("bottom", bottom)

    for x in range(cols):
        # TOP bottom row → BOTTOM top row (diagonal spread)
        source_id = _coord_id(x, rows - 1)
        for j in range(x - 1, x + 2):
            if 0 <= j < cols:
                target_id = _coord_id(j, 0)
                border.associate(Address(top, source_id), Address(bottom, target_id))

        # BOTTOM top row → TOP bottom row (diagonal spread)
        source_id = _coord_id(x, 0)
        for j in range(x - 1, x + 2):
            if 0 <= j < cols:
                target_id = _coord_id(j, rows - 1)
                border.associate(Address(bottom, source_id), Address(top, target_id))

    return sim
