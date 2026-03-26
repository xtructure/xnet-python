"""Configuration for evolutionary strategies.

Collapses Java's AbstractEvolutionConfiguration + EvolutionFieldMap into a
single frozen dataclass.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from xnet.xevolution.population import Population


@dataclass(frozen=True)
class EvolutionConfig:
    """Parameters that control an evolution run.

    population_size        — target number of genomes per generation
    mutation_probability   — probability that reproduction uses mutation
                             (vs crossover) for each child; in [0, 1]
    termination_condition  — callable that returns True when evolution should
                             stop; receives the current Population.  None means
                             run indefinitely (callers must bound the loop).
    """

    population_size: int
    mutation_probability: float = 0.5
    termination_condition: Callable[[Population], bool] | None = field(
        default=None, compare=False, hash=False
    )

    def __post_init__(self) -> None:
        if self.population_size <= 0:
            raise ValueError(f"population_size must be positive, got {self.population_size}")
        if not (0.0 <= self.mutation_probability <= 1.0):
            raise ValueError(
                f"mutation_probability must be in [0, 1], got {self.mutation_probability}"
            )
