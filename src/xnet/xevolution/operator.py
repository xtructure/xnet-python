"""Operators and operator selection for evolutionary reproduction.

Covers:
  OperationFailed              — exception raised when an operator cannot produce a child
  MutateOperator               — ABC for mutation operators
  CrossoverOperator            — ABC for crossover operators
  OperatorSelecter             — roulette-wheel selection with removal-until-reset
  GenomeFactory                — type alias for a genome constructor callable
  CopyMutateOperator           — copies parent data unchanged (never fails)
  CopyCrossoverOperator        — copies one parent's data with configurable probability

Collapses Java's Operator interface hierarchy + AbstractOperatorSelecter +
OperatorSelecterImpl + CopyMutateOperator + CopyCrossoverOperator.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable

from xnet.xevolution.genome import Genome
from xnet.xutil import random_utils as ru


class OperationFailed(Exception):
    """Raised by a MutateOperator or CrossoverOperator when it cannot produce
    a valid child genome from the given parent(s)."""


class MutateOperator(ABC):
    """Abstract base for single-parent (mutation) operators."""

    @abstractmethod
    def mutate(self, id_number: int, genome: Genome) -> Genome:
        """Create a child genome by mutating the given parent.

        Raises OperationFailed if this operator cannot produce a valid child.
        """


class CrossoverOperator(ABC):
    """Abstract base for two-parent (crossover) operators."""

    @abstractmethod
    def crossover(self, id_number: int, genome1: Genome, genome2: Genome) -> Genome:
        """Create a child genome by combining two parents.

        Raises OperationFailed if this operator cannot produce a valid child.
        """


class OperatorSelecter[O: (MutateOperator, CrossoverOperator)]:
    """Roulette-wheel operator selection with removal-until-reset semantics.

    Selected operators are moved to a 'removed' pool and cannot be re-selected
    until reset() is called.  This prevents the same operator from monopolising
    a single reproduction round.

    Collapses AbstractOperatorSelecter + concrete impl.
    """

    def __init__(self, operators: dict[O, float] | None = None) -> None:
        self._available: dict[O, float] = {}
        self._removed: dict[O, float] = {}
        self._total: float = 0.0
        if operators:
            for op, prob in operators.items():
                self.add(op, prob)

    def add(self, operator: O, probability: float) -> None:
        """Add (or replace) an operator with the given selection probability."""
        self.remove(operator)
        self._available[operator] = probability
        self._total += probability

    def remove(self, operator: O) -> None:
        """Permanently remove an operator from both pools."""
        if operator in self._available:
            self._total -= self._available.pop(operator)
        elif operator in self._removed:
            del self._removed[operator]

    def reset(self) -> None:
        """Restore all previously-selected operators to the available pool."""
        for op, prob in self._removed.items():
            self._available[op] = prob
            self._total += prob
        self._removed.clear()

    def select(self) -> O:
        """Select an operator via roulette wheel and move it to the removed pool.

        Raises RuntimeError if no operators are available.
        """
        if not self._available:
            raise RuntimeError("OperatorSelecter has no available operators")
        target = ru.next_double_between(0.0, self._total)
        selected: O | None = None
        for op, prob in self._available.items():
            if target <= prob:
                selected = op
                break
            target -= prob
        if selected is None:
            selected = next(iter(self._available))
        prob = self._available.pop(selected)
        self._total -= prob
        self._removed[selected] = prob
        return selected

    def available(self) -> int:
        """Number of operators that can still be selected this round."""
        return len(self._available)

    def size(self) -> int:
        """Total number of operators (available + removed)."""
        return len(self._available) + len(self._removed)

    def op_set(self) -> frozenset[O]:
        """All operators regardless of availability."""
        return frozenset(self._available) | frozenset(self._removed)


type GenomeFactory = Callable[[int, object], Genome]


class CopyMutateOperator(MutateOperator):
    """Mutation operator that produces a child with an exact copy of parent data.

    Never raises OperationFailed.  Equivalent to Java's CopyMutateOperator.
    """

    def __init__(self, genome_factory: GenomeFactory) -> None:
        self._factory = genome_factory

    def mutate(self, id_number: int, genome: Genome) -> Genome:
        return self._factory(id_number, genome.data)


class CopyCrossoverOperator(CrossoverOperator):
    """Crossover operator that copies one parent's data based on a probability.

    copy_first_probability — probability of using genome1's data (default 0.5).
    Never raises OperationFailed.  Equivalent to Java's CopyCrossoverOperator.
    """

    def __init__(
        self,
        genome_factory: GenomeFactory,
        copy_first_probability: float = 0.5,
    ) -> None:
        if not (0.0 <= copy_first_probability <= 1.0):
            raise ValueError(
                f"copy_first_probability must be in [0, 1], got {copy_first_probability}"
            )
        self._factory = genome_factory
        self._copy_first = copy_first_probability

    def crossover(self, id_number: int, genome1: Genome, genome2: Genome) -> Genome:
        parent = genome1 if ru.event_occurs(self._copy_first) else genome2
        return self._factory(id_number, parent.data)
