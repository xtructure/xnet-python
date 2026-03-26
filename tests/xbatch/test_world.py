"""Tests for xnet.xbatch.world: Actor, World, Fitness, ActorBatch."""

import pytest

from xnet.xbatch.world import Actor, ActorBatch, Fitness, World
from xnet.xsim.border import Address
from xnet.xsim.clock import SimTime
from xnet.xsim.component import Component
from xnet.xbatch.batch import Batch
from xnet.xsim.simulation import Simulation
from xnet.xutil.id import XId


# ---------------------------------------------------------------------------
# Minimal concrete implementations for testing
# ---------------------------------------------------------------------------


class _ConcreteActor(Actor):
    def __init__(self, cid: XId) -> None:
        super().__init__(cid, frozenset(), frozenset())

    def get_data(self, part_id: XId) -> object:
        return None

    def add_foreign_data(
        self, target_id: XId, source_address: Address | None, data: object
    ) -> None:
        pass


class _ConcreteWorld(World):
    def __init__(self, cid: XId) -> None:
        super().__init__(cid, frozenset(), frozenset())

    def get_data(self, part_id: XId) -> object:
        return None

    def add_foreign_data(
        self, target_id: XId, source_address: Address | None, data: object
    ) -> None:
        pass


class _CumulativeFitness(Fitness):
    """Fitness that sums a provided score each time evaluate() is called."""

    def __init__(self, cid: XId, score: float = 0.0) -> None:
        super().__init__(cid, frozenset(), frozenset())
        self._score = score
        self._total = score

    def get_data(self, part_id: XId) -> object:
        return self._total

    def add_foreign_data(
        self, target_id: XId, source_address: Address | None, data: object
    ) -> None:
        pass

    def evaluate(self) -> float:
        return self._total

    def add_stats(self, fitness: Fitness) -> None:
        if isinstance(fitness, _CumulativeFitness):
            self._total += fitness._total


class _ConcreteActorBatch(ActorBatch):
    def __init__(self, fitness_map: dict[XId, Fitness]) -> None:
        self._fitness_map = fitness_map

    def get_next_simulation(self) -> Simulation:
        raise RuntimeError("no simulations")

    def has_more_simulations(self) -> bool:
        return False

    def remaining(self) -> int:
        return 0

    def get_fitness_map(self) -> dict[XId, Fitness]:
        return dict(self._fitness_map)


# ---------------------------------------------------------------------------
# Actor
# ---------------------------------------------------------------------------


def test_actor_is_a_component() -> None:
    a = _ConcreteActor(XId("a"))
    assert isinstance(a, Component)


def test_actor_has_id() -> None:
    a = _ConcreteActor(XId("actor"))
    assert a.id == XId("actor")


def test_actor_cannot_be_instantiated_directly() -> None:
    with pytest.raises(TypeError):
        Actor(XId("x"), frozenset(), frozenset())  # type: ignore[abstract]


# ---------------------------------------------------------------------------
# World
# ---------------------------------------------------------------------------


def test_world_is_a_component() -> None:
    w = _ConcreteWorld(XId("w"))
    assert isinstance(w, Component)


def test_world_has_id() -> None:
    w = _ConcreteWorld(XId("world"))
    assert w.id == XId("world")


def test_world_cannot_be_instantiated_directly() -> None:
    with pytest.raises(TypeError):
        World(XId("x"), frozenset(), frozenset())  # type: ignore[abstract]


# ---------------------------------------------------------------------------
# Fitness
# ---------------------------------------------------------------------------


def test_fitness_is_a_component() -> None:
    f = _CumulativeFitness(XId("f"), 5.0)
    assert isinstance(f, Component)


def test_fitness_evaluate_returns_float() -> None:
    f = _CumulativeFitness(XId("f"), 3.14)
    assert isinstance(f.evaluate(), float)
    assert f.evaluate() == pytest.approx(3.14)


def test_fitness_add_stats_accumulates() -> None:
    f1 = _CumulativeFitness(XId("f1"), 4.0)
    f2 = _CumulativeFitness(XId("f2"), 6.0)
    f1.add_stats(f2)
    assert f1.evaluate() == pytest.approx(10.0)


def test_fitness_cannot_be_instantiated_directly() -> None:
    with pytest.raises(TypeError):
        Fitness(XId("x"), frozenset(), frozenset())  # type: ignore[abstract]


# ---------------------------------------------------------------------------
# ActorBatch
# ---------------------------------------------------------------------------


def test_actor_batch_is_a_batch() -> None:
    b = _ConcreteActorBatch({})
    assert isinstance(b, Batch)


def test_actor_batch_get_fitness_map_returns_dict() -> None:
    sim_id = XId("sim")
    f = _CumulativeFitness(XId("f"), 1.0)
    b = _ConcreteActorBatch({sim_id: f})
    fm = b.get_fitness_map()
    assert fm[sim_id] is f


def test_actor_batch_fitness_map_empty_by_default() -> None:
    b = _ConcreteActorBatch({})
    assert b.get_fitness_map() == {}


def test_actor_batch_cannot_be_instantiated_directly() -> None:
    with pytest.raises(TypeError):
        ActorBatch()  # type: ignore[abstract]
