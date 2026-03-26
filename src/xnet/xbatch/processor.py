"""BatchProcessor: runs every simulation in a Batch.

Collapses Java's XBatchProcessor interface + XBatchProcessorImpl class.
Java's multi-threaded implementation is replaced with synchronous execution;
the blocking parameter from the Java API is dropped.
"""

from __future__ import annotations

from xnet.xbatch.batch import Batch


class BatchProcessor:
    """Runs all simulations in a Batch synchronously.

    Equivalent to Java's XBatchProcessorImpl with a single thread.
    """

    def start(self, batch: Batch) -> None:
        """Run every simulation in batch to completion, in order."""
        while batch.has_more_simulations():
            sim = batch.get_next_simulation()
            sim.init()
            sim.run()
