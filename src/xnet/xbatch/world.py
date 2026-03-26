"""Simulation-component ABCs for actor-world-fitness structured experiments.

Collapses Java's Actor, World, Fitness, and ActorXBatch interfaces.
Each of Actor, World, and Fitness is a Component (from xsim) with an
optional additional contract; ActorBatch is a Batch with a fitness map.
"""

from __future__ import annotations

from abc import abstractmethod
from typing import TYPE_CHECKING

from xnet.xbatch.batch import Batch
from xnet.xsim.component import Component
from xnet.xutil.id import XId

if TYPE_CHECKING:
    pass


class Actor(Component):
    """A simulation participant.  Extends Component with no extra contract.

    Collapses Java's Actor<F> interface.
    Concrete subclasses must implement Component's abstract methods
    (get_data, add_foreign_data).
    """


class World(Component):
    """A simulation environment.  Extends Component with no extra contract.

    Collapses Java's World<F> interface.
    Concrete subclasses must implement Component's abstract methods
    (get_data, add_foreign_data).
    """


class Fitness(Component):
    """A fitness-tracking simulation component.

    Collapses Java's Fitness<F> interface.
    Concrete subclasses must implement Component's abstract methods plus
    evaluate() and add_stats().
    """

    @abstractmethod
    def evaluate(self) -> float:
        """Compute and return the fitness score for the current episode."""

    @abstractmethod
    def add_stats(self, fitness: Fitness) -> None:
        """Accumulate statistics from another Fitness component.

        Used to aggregate results across multiple simulations in a batch.
        """


class ActorBatch(Batch):
    """A Batch that additionally exposes per-simulation fitness objects.

    Collapses Java's ActorXBatch interface.
    """

    @abstractmethod
    def get_fitness_map(self) -> dict[XId, Fitness]:
        """Return the map from simulation id to the Fitness component that
        evaluated that simulation."""
