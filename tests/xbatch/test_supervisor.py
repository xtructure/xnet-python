"""Tests for xnet.xbatch.supervisor: BatchSupervisor."""

from xnet.xbatch.batch import Batch, BatchGenerator
from xnet.xbatch.processor import BatchProcessor
from xnet.xbatch.supervisor import BatchSupervisor
from xnet.xsim.simulation import Simulation


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


class _EmptyBatch(Batch):
    def get_next_simulation(self) -> Simulation:
        raise RuntimeError("empty batch")

    def has_more_simulations(self) -> bool:
        return False

    def remaining(self) -> int:
        return 0


class _CountingGenerator(BatchGenerator):
    """Counts generate_batch calls and records update_generator calls."""

    def __init__(self) -> None:
        self.batches_generated = 0
        self.updates_received: list[Batch] = []

    def generate_batch(self) -> Batch:
        self.batches_generated += 1
        return _EmptyBatch()

    def update_generator(self, batch: Batch) -> None:
        self.updates_received.append(batch)

    def reset(self) -> None:
        self.batches_generated = 0
        self.updates_received.clear()


def _make_supervisor(max_batches: int) -> tuple[BatchSupervisor, _CountingGenerator]:
    gen = _CountingGenerator()
    proc = BatchProcessor()

    def cond(g: _CountingGenerator) -> bool:
        return g.batches_generated >= max_batches

    sup = BatchSupervisor(proc, cond)
    return sup, gen


# ---------------------------------------------------------------------------
# BatchSupervisor construction
# ---------------------------------------------------------------------------


def test_supervisor_stores_processor() -> None:
    proc = BatchProcessor()
    sup = BatchSupervisor(proc, lambda g: True)
    assert sup.processor is proc


# ---------------------------------------------------------------------------
# Termination behaviour
# ---------------------------------------------------------------------------


def test_supervisor_terminates_immediately_when_condition_already_met() -> None:
    sup, gen = _make_supervisor(0)
    sup.start(gen)
    assert gen.batches_generated == 0


def test_supervisor_runs_exact_number_of_batches() -> None:
    sup, gen = _make_supervisor(5)
    sup.start(gen)
    assert gen.batches_generated == 5


def test_supervisor_runs_single_batch() -> None:
    sup, gen = _make_supervisor(1)
    sup.start(gen)
    assert gen.batches_generated == 1


# ---------------------------------------------------------------------------
# Ordering: generate → process → update
# ---------------------------------------------------------------------------


def test_supervisor_calls_update_after_each_batch() -> None:
    sup, gen = _make_supervisor(3)
    sup.start(gen)
    assert len(gen.updates_received) == 3


def test_supervisor_update_count_matches_generate_count() -> None:
    sup, gen = _make_supervisor(7)
    sup.start(gen)
    assert len(gen.updates_received) == gen.batches_generated


# ---------------------------------------------------------------------------
# Multiple start() calls
# ---------------------------------------------------------------------------


def test_supervisor_can_be_restarted_after_generator_reset() -> None:
    sup, gen = _make_supervisor(4)
    sup.start(gen)
    assert gen.batches_generated == 4

    gen.reset()
    sup.start(gen)
    assert gen.batches_generated == 4
