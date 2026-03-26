"""Grid component for Conway's Game of Life.

Combines Java's AbstractGrid (data structure + neighbor wiring) and
ComponentGrid (xsim Component integration) into a single class.

Border data model:
  source/target ids — XId("{x} {y}") for every cell, plus POPULATION_ID.
  getData("{x} {y}") returns 1 (POPULATED) or 0 (UNPOPULATED).
  getData(POPULATION_ID) returns the total populated count.
  addForeignData accumulates external neighbour counts; these are consumed
  by do_update() and then cleared.
"""

from __future__ import annotations

from xnet.xsim.border import Address
from xnet.xsim.component import Component
from xnet.xutil import random_utils as ru
from xnet.xutil.id import XId

from xnet.demos.life.square import Square, State

POPULATION_ID: XId = XId("population")


def _coord_id(x: int, y: int) -> XId:
    return XId(f"{x} {y}")


class Grid(Component):
    """A width × height grid of Square cells that is also an xsim Component.

    Preferred constructors:
    - ``Grid.random(cid, width, height, populated_probability)``
    - ``Grid.from_states(cid, states)``  where states[y][x] is the initial state.
    """

    # ------------------------------------------------------------------
    # Constructors
    # ------------------------------------------------------------------

    def __init__(self, cid: XId, width: int, height: int, squares: list[list[Square]]) -> None:
        """Low-level constructor; prefer Grid.random or Grid.from_states."""
        coord_ids = frozenset(_coord_id(x, y) for x in range(width) for y in range(height))
        source_ids = coord_ids | {POPULATION_ID}
        super().__init__(cid, source_ids, coord_ids)
        self._width = width
        self._height = height
        self._squares = squares  # column-major: _squares[x][y]
        self._external_data: dict[XId, int] = {}
        self._attach_neighbors()

    @classmethod
    def random(
        cls,
        cid: XId,
        width: int,
        height: int,
        populated_probability: float,
    ) -> Grid:
        """Create a grid with each cell independently randomised."""
        squares = [
            [
                Square(
                    State.POPULATED if ru.event_occurs(populated_probability) else State.UNPOPULATED
                )
                for y in range(height)
            ]
            for x in range(width)
        ]
        return cls(cid, width, height, squares)

    @classmethod
    def from_states(cls, cid: XId, states: list[list[State]]) -> Grid:
        """Create a grid from a row-major state table (states[y][x])."""
        height = len(states)
        width = max((len(row) for row in states), default=0)
        squares = [
            [
                Square(states[y][x] if x < len(states[y]) else State.UNPOPULATED)
                for y in range(height)
            ]
            for x in range(width)
        ]
        return cls(cid, width, height, squares)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _attach_neighbors(self) -> None:
        """Wire up 8-connected (Moore) neighbourhood; no wrapping."""
        for x in range(self._width):
            for y in range(self._height):
                for dx in range(-1, 2):
                    for dy in range(-1, 2):
                        if dx == 0 and dy == 0:
                            continue
                        nx, ny = x + dx, y + dy
                        if 0 <= nx < self._width and 0 <= ny < self._height:
                            self._squares[x][y].add_neighbor(self._squares[nx][ny])

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def width(self) -> int:
        return self._width

    @property
    def height(self) -> int:
        return self._height

    def get_square(self, x: int, y: int) -> Square:
        return self._squares[x][y]

    def population_count(self) -> int:
        return sum(
            1
            for x in range(self._width)
            for y in range(self._height)
            if self._squares[x][y].state is State.POPULATED
        )

    # ------------------------------------------------------------------
    # Component interface
    # ------------------------------------------------------------------

    def get_data(self, part_id: XId) -> object:
        if part_id == POPULATION_ID:
            return self.population_count()
        parts = str(part_id).split()
        x, y = int(parts[0]), int(parts[1])
        return 1 if self._squares[x][y].state is State.POPULATED else 0

    def add_foreign_data(
        self, target_id: XId, source_address: Address | None, data: object
    ) -> None:
        """Accumulate external neighbour counts delivered by a border."""
        count = data if isinstance(data, int) else 0
        self._external_data[target_id] = self._external_data.get(target_id, 0) + count

    def calculate(self) -> None:
        """Snapshot internal neighbour states (CALCULATE phase)."""
        for x in range(self._width):
            for y in range(self._height):
                self._squares[x][y].calculate()

    def do_update(self) -> None:
        """Apply 23/3 rule with accumulated external counts (UPDATE phase)."""
        for x in range(self._width):
            for y in range(self._height):
                cid = _coord_id(x, y)
                external = self._external_data.get(cid, 0)
                self._squares[x][y].update(external)
        self._external_data.clear()

    # ------------------------------------------------------------------
    # Display
    # ------------------------------------------------------------------

    def __str__(self) -> str:
        rows: list[str] = []
        for y in range(self._height):
            rows.append("".join(self._squares[x][y].state.value for x in range(self._width)))
        return "\n".join(rows)
