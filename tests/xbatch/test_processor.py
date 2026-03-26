"""Tests for xnet.xbatch.processor: BatchProcessor."""

from xnet.xbatch.batch import Batch
from xnet.xbatch.processor import BatchProcessor
from xnet.xsim.simulation import Simulation, SimulationState
from xnet.xsim.terminator import TickTerminator
from xnet.xutil.id import XId


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_sim(name: str, ticks: int = 1) -> Simulation:
    """Return a Simulation that terminates after `ticks` ticks."""
    sim = Simulation(XId(name))
    t = TickTerminator(XId(f"{name}-term"), sim, ticks)
    sim.add_component(t)
    return sim


class _TrackingBatch(Batch):
    """Batch that records which simulations were retrieved."""

    def __init__(self, simulations: list[Simulation]) -> None:
        self._sims = list(simulations)
        self._index = 0
        self.retrieved: list[Simulation] = []

    def get_next_simulation(self) -> Simulation:
        sim = self._sims[self._index]
        self._index += 1
        self.retrieved.append(sim)
        return sim

    def has_more_simulations(self) -> bool:
        return self._index < len(self._sims)

    def remaining(self) -> int:
        return len(self._sims) - self._index


# ---------------------------------------------------------------------------
# BatchProcessor tests
# ---------------------------------------------------------------------------


def test_processor_start_empty_batch_does_nothing() -> None:
    proc = BatchProcessor()
    batch = _TrackingBatch([])
    proc.start(batch)  # must not raise
    assert batch.retrieved == []


def test_processor_start_runs_single_simulation() -> None:
    proc = BatchProcessor()
    sim = _make_sim("s0")
    batch = _TrackingBatch([sim])
    proc.start(batch)
    assert sim.state == SimulationState.FINISHED


def test_processor_start_runs_all_simulations() -> None:
    proc = BatchProcessor()
    sims = [_make_sim(f"s{i}") for i in range(5)]
    batch = _TrackingBatch(sims)
    proc.start(batch)
    for sim in sims:
        assert sim.state == SimulationState.FINISHED


def test_processor_retrieves_all_simulations_from_batch() -> None:
    proc = BatchProcessor()
    sims = [_make_sim(f"s{i}") for i in range(3)]
    batch = _TrackingBatch(sims)
    proc.start(batch)
    assert batch.retrieved == sims


def test_processor_batch_exhausted_after_start() -> None:
    proc = BatchProcessor()
    sims = [_make_sim(f"s{i}") for i in range(4)]
    batch = _TrackingBatch(sims)
    proc.start(batch)
    assert not batch.has_more_simulations()
    assert batch.remaining() == 0


def test_processor_simulations_run_to_tick_bound() -> None:
    proc = BatchProcessor()
    sim = _make_sim("s0", ticks=3)
    batch = _TrackingBatch([sim])
    proc.start(batch)
    assert sim.tick == 3
