"""Terminator abstract base class and concrete implementations for xsim."""

from __future__ import annotations

from abc import abstractmethod
from typing import Callable, TYPE_CHECKING

from xnet.xsim.component import Component
from xnet.xutil.id import XId

if TYPE_CHECKING:
    from xnet.xsim.border import Address
    from xnet.xsim.simulation import Simulation


class Terminator(Component):
    """A component that can signal the containing simulation to finish.

    Subclasses must implement :meth:`terminal_condition_reached` in addition
    to the standard :class:`~xnet.xsim.component.Component` interface.
    """

    @abstractmethod
    def terminal_condition_reached(self) -> bool:
        """Return True when the simulation should finish."""
        ...


class TickTerminator(Terminator):
    """Stop the simulation after *tick_bound* ticks have been executed.

    The terminal condition is evaluated during the CLEAN_UP phase:
    the simulation finishes when ``sim.tick >= tick_bound``.
    """

    def __init__(self, component_id: XId, sim: Simulation, tick_bound: int) -> None:
        if tick_bound <= 0:
            raise ValueError(f"tick_bound must be > 0, got {tick_bound}")
        super().__init__(component_id, frozenset(), frozenset())
        self._tick_bound = tick_bound
        self._sim = sim
        self._terminal_reached = False

    @property
    def tick_bound(self) -> int:
        return self._tick_bound

    # Override prepare to do nothing (don't pull foreign data).
    def prepare(self) -> None:
        pass

    def clean_up(self) -> None:
        self._terminal_reached = self._sim.tick >= self._tick_bound

    def get_data(self, part_id: XId) -> object:
        return None

    def add_foreign_data(
        self, target_id: XId, source_address: Address | None, data: object
    ) -> None:
        pass  # no borders — data comes from sim.tick directly

    def terminal_condition_reached(self) -> bool:
        return self._terminal_reached


class DataTerminator(Terminator):
    """Stop the simulation when a data condition is met via border connections.

    *conditions* maps each target id to a predicate ``(data) -> bool``.
    During CLEAN_UP, foreign data is pulled from borders and each predicate is
    evaluated.  The terminal condition is reached as soon as any predicate
    returns ``True``.
    """

    def __init__(
        self,
        component_id: XId,
        conditions: dict[XId, Callable[[object], bool]],
    ) -> None:
        if not conditions:
            raise ValueError("conditions must not be empty")
        target_ids = frozenset(conditions.keys())
        super().__init__(component_id, frozenset(), target_ids)
        self._conditions: dict[XId, Callable[[object], bool]] = dict(conditions)
        self._satisfied: dict[XId, bool] = {k: False for k in conditions}

    # Override prepare to do nothing (data is pulled in clean_up instead).
    def prepare(self) -> None:
        pass

    def clean_up(self) -> None:
        self.retrieve_foreign_data()

    def add_foreign_data(
        self, target_id: XId, source_address: Address | None, data: object
    ) -> None:
        condition = self._conditions.get(target_id)
        if condition is None:
            raise ValueError(f"no condition registered for target id {target_id}")
        self._satisfied[target_id] = bool(condition(data))

    def get_data(self, part_id: XId) -> object:
        return self._satisfied.get(part_id)

    def terminal_condition_reached(self) -> bool:
        return any(self._satisfied.values())
