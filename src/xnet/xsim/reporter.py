"""Reporter abstract base class for xsim."""

from __future__ import annotations

from abc import abstractmethod
from typing import IO, TYPE_CHECKING

from xnet.xsim.component import Component
from xnet.xutil.id import XId

if TYPE_CHECKING:
    from xnet.xsim.border import Address


class Reporter(Component):
    """A component that collects statistics for output.

    During PREPARE, incoming data from borders is collected into
    ``_observations``.  Subclasses compute ``_statistics`` from observations
    (typically during CALCULATE or UPDATE) and expose them via
    :meth:`get_data`.  The :meth:`write` method formats and outputs the
    statistics.

    Subclasses must implement:
    - :meth:`write` — format and write current statistics to *out*.

    The inherited :meth:`~xnet.xsim.component.Component.add_foreign_data` and
    :meth:`~xnet.xsim.component.Component.get_data` have default
    implementations based on ``_observations`` / ``_statistics`` dicts; they
    may be overridden.
    """

    def __init__(
        self,
        component_id: XId,
        source_ids: frozenset[XId] | set[XId],
        target_ids: frozenset[XId] | set[XId],
    ) -> None:
        super().__init__(component_id, source_ids, target_ids)
        self._observations: dict[XId, object] = {}
        self._statistics: dict[XId, object] = {}

    def prepare(self) -> None:
        """Clear observations, then pull new data from borders."""
        self._observations.clear()
        super().prepare()  # calls retrieve_foreign_data

    def add_foreign_data(
        self, target_id: XId, source_address: Address | None, data: object
    ) -> None:
        """Store received data in _observations keyed by target_id."""
        self._observations[target_id] = data

    def get_data(self, part_id: XId) -> object:
        """Return the statistic for *part_id*, or None if not available."""
        return self._statistics.get(part_id)

    @abstractmethod
    def write(self, out: IO[str]) -> None:
        """Write current statistics to *out*."""
        ...
