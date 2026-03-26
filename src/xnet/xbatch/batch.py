"""Batch and BatchGenerator ABCs.

Collapses Java's XBatch and XBatchGenerator interfaces into two ABCs.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from xnet.xsim.simulation import Simulation


class Batch(ABC):
    """An ordered sequence of Simulation objects to be run as a unit.

    Collapses Java's XBatch interface.
    """

    @abstractmethod
    def get_next_simulation(self) -> Simulation:
        """Return the next simulation in this batch.

        The caller must not call this when has_more_simulations() is False.
        """

    @abstractmethod
    def has_more_simulations(self) -> bool:
        """Return True if there are more simulations remaining."""

    @abstractmethod
    def remaining(self) -> int:
        """Return the number of simulations not yet retrieved."""


class BatchGenerator(ABC):
    """Creates Batches and updates its internal state after each batch runs.

    Collapses Java's XBatchGenerator interface.
    """

    @abstractmethod
    def generate_batch(self) -> Batch:
        """Create and return the next batch."""

    @abstractmethod
    def update_generator(self, batch: Batch) -> None:
        """Update internal state based on a completed batch.

        batch must have been produced by this generator and fully consumed
        by a BatchProcessor.
        """

    @abstractmethod
    def reset(self) -> None:
        """Revert this generator to its initial state."""
