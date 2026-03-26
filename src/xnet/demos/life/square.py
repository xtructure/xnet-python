"""Square cell for Conway's Game of Life."""

from __future__ import annotations

from enum import Enum


class State(Enum):
    """Render character doubles as the value for __str__ display."""

    POPULATED = "*"
    UNPOPULATED = "."


class Square:
    """One cell in the Life grid.

    Lifecycle per tick:
    1. ``calculate()`` — snapshot current neighbor states.
    2. ``update(external_populated)`` — apply the 23/3 rule using the snapshot
       plus any externally-provided neighbour count (from a border-connected grid).
    """

    def __init__(self, state: State) -> None:
        self._state = state
        self._neighbors: set[Square] = set()
        self._known_neighbor_states: list[State] = []

    @property
    def state(self) -> State:
        return self._state

    def add_neighbor(self, neighbor: Square) -> None:
        """Register *neighbor* as an 8-connected neighbour of this square."""
        self._neighbors.add(neighbor)

    def calculate(self) -> None:
        """Snapshot the current state of every registered neighbour."""
        self._known_neighbor_states = [n.state for n in self._neighbors]

    def update(self, external_populated: int = 0) -> None:
        """Apply the 23/3 rule.

        *external_populated* is the count of populated cells in a border-adjacent
        grid that are considered neighbours of this square (0 by default).
        """
        count = external_populated
        for s in self._known_neighbor_states:
            if s is State.POPULATED:
                count += 1
        if self._state is State.POPULATED:
            self._state = State.POPULATED if count in (2, 3) else State.UNPOPULATED
        else:
            self._state = State.POPULATED if count == 3 else State.UNPOPULATED
