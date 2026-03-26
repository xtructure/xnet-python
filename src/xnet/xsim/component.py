"""Component abstract base class for xsim."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

from xnet.xsim.clock import Phase, SimTime
from xnet.xutil.id import XId

if TYPE_CHECKING:
    from xnet.xsim.border import Address, Border


class Component(ABC):
    """Abstract base class for simulation components.

    A component has a fixed set of *source ids* (data it can publish) and
    *target ids* (data slots it can receive from borders).  Each simulation
    tick it is updated once per phase via :meth:`update`.

    Subclasses must implement:
    - :meth:`get_data` — return output data for the named source part.
    - :meth:`add_foreign_data` — receive data pulled through a border.

    Phase-dispatch hooks (all optional overrides):
    - ``prepare_before_hook`` / :meth:`prepare` / ``prepare_after_hook``
    - ``calculate_before_hook`` / :meth:`calculate` / ``calculate_after_hook``
    - ``update_before_hook`` / :meth:`do_update` / ``update_after_hook``
    - ``clean_up_before_hook`` / :meth:`clean_up` / ``clean_up_after_hook``

    The default :meth:`prepare` pulls foreign data from all connected borders
    via :meth:`retrieve_foreign_data`.  All other phase methods are no-ops by
    default.
    """

    def __init__(
        self,
        component_id: XId,
        source_ids: frozenset[XId] | set[XId],
        target_ids: frozenset[XId] | set[XId],
    ) -> None:
        self._id = component_id
        self._source_ids: frozenset[XId] = frozenset(source_ids)
        self._target_ids: frozenset[XId] = frozenset(target_ids)
        self._borders: set[Border] = set()

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def id(self) -> XId:
        return self._id

    @property
    def source_ids(self) -> frozenset[XId]:
        return self._source_ids

    @property
    def target_ids(self) -> frozenset[XId]:
        return self._target_ids

    # ------------------------------------------------------------------
    # Border management
    # ------------------------------------------------------------------

    def add_border(self, border: Border) -> None:
        self._borders.add(border)

    def remove_border(self, border: Border) -> None:
        self._borders.discard(border)

    # ------------------------------------------------------------------
    # Abstract interface
    # ------------------------------------------------------------------

    @abstractmethod
    def get_data(self, part_id: XId) -> object:
        """Return output data for the named source part."""
        ...

    @abstractmethod
    def add_foreign_data(
        self, target_id: XId, source_address: Address | None, data: object
    ) -> None:
        """Receive a piece of data pulled from a connected border."""
        ...

    # ------------------------------------------------------------------
    # Phase dispatch
    # ------------------------------------------------------------------

    def update(self, time: SimTime) -> None:
        """Dispatch to the appropriate phase-method triplet."""
        phase = time.phase
        if phase == Phase.PREPARE:
            self.prepare_before_hook()
            self.prepare()
            self.prepare_after_hook()
        elif phase == Phase.CALCULATE:
            self.calculate_before_hook()
            self.calculate()
            self.calculate_after_hook()
        elif phase == Phase.UPDATE:
            self.update_before_hook()
            self.do_update()
            self.update_after_hook()
        elif phase == Phase.CLEAN_UP:
            self.clean_up_before_hook()
            self.clean_up()
            self.clean_up_after_hook()
        else:
            raise AssertionError(f"unknown phase: {phase!r}")

    # PREPARE hooks
    def prepare_before_hook(self) -> None:
        pass

    def prepare(self) -> None:
        """Default prepare: pull foreign data from all connected borders."""
        self.retrieve_foreign_data()

    def prepare_after_hook(self) -> None:
        pass

    # CALCULATE hooks
    def calculate_before_hook(self) -> None:
        pass

    def calculate(self) -> None:
        pass

    def calculate_after_hook(self) -> None:
        pass

    # UPDATE hooks  (named do_update to avoid conflict with the update(time) dispatcher)
    def update_before_hook(self) -> None:
        pass

    def do_update(self) -> None:
        pass

    def update_after_hook(self) -> None:
        pass

    # CLEAN_UP hooks
    def clean_up_before_hook(self) -> None:
        pass

    def clean_up(self) -> None:
        pass

    def clean_up_after_hook(self) -> None:
        pass

    # ------------------------------------------------------------------
    # Border data retrieval
    # ------------------------------------------------------------------

    def retrieve_foreign_data(self) -> None:
        """Pull data from all borders and deliver via add_foreign_data."""
        for border in self._borders:
            all_data = border.get_data(self)
            for target_id, target_data in all_data.items():
                for source_address, data in target_data.items():
                    self.add_foreign_data(target_id, source_address, data)

    # ------------------------------------------------------------------
    # Identity
    # ------------------------------------------------------------------

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Component):
            return NotImplemented
        return self._id == other._id

    def __hash__(self) -> int:
        return hash(self._id)

    def __repr__(self) -> str:
        return f"{type(self).__name__}({self._id!r})"

    def __str__(self) -> str:
        return f"{type(self).__name__} {self._id}"
