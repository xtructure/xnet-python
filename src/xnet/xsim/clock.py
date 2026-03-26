"""Phase enum, STANDARD_PHASES, and SimTime for xsim."""

from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum


class Phase(IntEnum):
    """The four phases of a standard simulation tick, in execution order."""

    PREPARE = 1
    CALCULATE = 2
    UPDATE = 3
    CLEAN_UP = 4


STANDARD_PHASES: tuple[Phase, ...] = (
    Phase.PREPARE,
    Phase.CALCULATE,
    Phase.UPDATE,
    Phase.CLEAN_UP,
)


@dataclass(frozen=True, order=True)
class SimTime:
    """A simulation time: (tick, phase) pair.

    Ordering is lexicographic: earlier tick < later tick, and within the same
    tick phases are ordered PREPARE < CALCULATE < UPDATE < CLEAN_UP.
    """

    tick: int
    phase: Phase

    def __str__(self) -> str:
        return f"{self.tick}:{self.phase.name}"
