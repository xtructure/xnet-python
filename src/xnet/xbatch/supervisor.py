"""BatchSupervisor: orchestrates repeated batch generation until termination.

Collapses Java's XBatchSupervisor interface + XBatchSupervisorImpl class.
The Java Condition interface is replaced with a plain callable.
"""

from __future__ import annotations

from collections.abc import Callable

from xnet.xbatch.batch import BatchGenerator
from xnet.xbatch.processor import BatchProcessor


class BatchSupervisor:
    """Drives the generate → process → update loop until a condition is met.

    Equivalent to Java's XBatchSupervisorImpl.

    The loop is:
        while not termination_condition(generator):
            batch = generator.generate_batch()
            processor.start(batch)
            generator.update_generator(batch)
    """

    def __init__(
        self,
        processor: BatchProcessor,
        termination_condition: Callable[[BatchGenerator], bool],
    ) -> None:
        self._processor = processor
        self._condition = termination_condition

    @property
    def processor(self) -> BatchProcessor:
        return self._processor

    def start(self, generator: BatchGenerator) -> None:
        """Run batches produced by generator until termination_condition is met."""
        while not self._condition(generator):
            batch = generator.generate_batch()
            self._processor.start(batch)
            generator.update_generator(batch)
