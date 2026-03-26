"""Tests for xnet.xbatch.batch: Batch and BatchGenerator ABCs."""

import pytest

from xnet.xbatch.batch import Batch, BatchGenerator
from xnet.xsim.simulation import Simulation
from xnet.xutil.id import XId


# ---------------------------------------------------------------------------
# Concrete minimal helpers
# ---------------------------------------------------------------------------


class _ListBatch(Batch):
    """A Batch backed by a plain list of simulations."""

    def __init__(self, simulations: list[Simulation]) -> None:
        self._sims = list(simulations)
        self._index = 0

    def get_next_simulation(self) -> Simulation:
        sim = self._sims[self._index]
        self._index += 1
        return sim

    def has_more_simulations(self) -> bool:
        return self._index < len(self._sims)

    def remaining(self) -> int:
        return len(self._sims) - self._index


class _CountingGenerator(BatchGenerator):
    """Counts how many batches have been generated."""

    def __init__(self) -> None:
        self.batches_generated = 0

    def generate_batch(self) -> Batch:
        self.batches_generated += 1
        return _ListBatch([])

    def update_generator(self, batch: Batch) -> None:
        pass

    def reset(self) -> None:
        self.batches_generated = 0


def _make_empty_batch() -> _ListBatch:
    return _ListBatch([])


# ---------------------------------------------------------------------------
# Batch: empty batch
# ---------------------------------------------------------------------------


def test_empty_batch_has_no_more_simulations() -> None:
    b = _make_empty_batch()
    assert b.has_more_simulations() is False


def test_empty_batch_remaining_is_zero() -> None:
    b = _make_empty_batch()
    assert b.remaining() == 0


# ---------------------------------------------------------------------------
# Batch: non-empty batch iteration
# ---------------------------------------------------------------------------


def test_batch_has_more_simulations_initially() -> None:
    sim = Simulation(XId("sim"))
    b = _ListBatch([sim])
    assert b.has_more_simulations() is True


def test_batch_remaining_reflects_count() -> None:
    sims = [Simulation(XId(f"s{i}")) for i in range(3)]
    b = _ListBatch(sims)
    assert b.remaining() == 3


def test_batch_get_next_returns_simulations_in_order() -> None:
    sims = [Simulation(XId(f"s{i}")) for i in range(3)]
    b = _ListBatch(sims)
    retrieved = []
    while b.has_more_simulations():
        retrieved.append(b.get_next_simulation())
    assert retrieved == sims


def test_batch_remaining_decreases_after_get_next() -> None:
    sims = [Simulation(XId(f"s{i}")) for i in range(3)]
    b = _ListBatch(sims)
    b.get_next_simulation()
    assert b.remaining() == 2


def test_batch_has_more_becomes_false_when_exhausted() -> None:
    sim = Simulation(XId("sim"))
    b = _ListBatch([sim])
    b.get_next_simulation()
    assert b.has_more_simulations() is False


# ---------------------------------------------------------------------------
# BatchGenerator
# ---------------------------------------------------------------------------


def test_generator_generate_batch_returns_batch() -> None:
    gen = _CountingGenerator()
    batch = gen.generate_batch()
    assert isinstance(batch, Batch)


def test_generator_tracks_batches_generated() -> None:
    gen = _CountingGenerator()
    gen.generate_batch()
    gen.generate_batch()
    gen.generate_batch()
    assert gen.batches_generated == 3


def test_generator_reset_restores_state() -> None:
    gen = _CountingGenerator()
    gen.generate_batch()
    gen.generate_batch()
    gen.reset()
    assert gen.batches_generated == 0


def test_generator_update_generator_called_without_error() -> None:
    gen = _CountingGenerator()
    batch = gen.generate_batch()
    gen.update_generator(batch)  # should not raise
