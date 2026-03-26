"""Arithmetic expression evolution experiment.

Wires together the xevolution stack to evolve 58-bit binary-string genomes
whose decoded arithmetic expression evaluates to a target integer.

Typical usage::

    from xnet.demos.arith.experiment import run_arith
    population = run_arith(target=64)
"""

from __future__ import annotations

from xnet.xevolution.config import EvolutionConfig
from xnet.xevolution.evolution import (
    EvaluationStrategy,
    EvolutionStrategy,
    GenomeDecoder,
    ReproductionStrategy,
    SimpleGenerationalSurvivalFilter,
)
from xnet.xevolution.genome import Genome
from xnet.xevolution.operator import (
    CrossoverOperator,
    GenomeFactory,
    MutateOperator,
    OperatorSelecter,
)
from xnet.xevolution.population import Population
from xnet.xutil import random_utils as ru

from xnet.demos.arith.decoder import EXPRESSION_LENGTH, decode
from xnet.demos.arith.operators import ArithCrossoverOperator, ArithMutateOperator

DEFAULT_TARGET: int = 64
DEFAULT_POPULATION_SIZE: int = 100
DEFAULT_MUTATION_PROBABILITY: float = 0.5
DEFAULT_MUTATE_RATE: float = 0.01


def make_genome_factory() -> GenomeFactory:
    """Return a factory that creates arith genomes.

    * ``data=None`` (or any non-str value) → random 58-bit chromosome.
    * ``data=<str>`` → genome with that chromosome verbatim (used by operators).
    """

    def factory(id_number: int, data: object) -> Genome:
        if isinstance(data, str):
            return Genome(id_number, data)
        chromosome = "".join("1" if ru.next_boolean() else "0" for _ in range(EXPRESSION_LENGTH))
        return Genome(id_number, chromosome)

    return factory


class ArithDecoder(GenomeDecoder):
    """Fitness = 1 / (1 + |target − result|).

    Division-by-zero evaluations receive fitness 0.
    """

    def __init__(self, target: int = DEFAULT_TARGET) -> None:
        self._target = target

    @property
    def target(self) -> int:
        return self._target

    def simulate(self, genome: Genome) -> float:
        result = decode(genome)
        if result is None:
            return 0.0
        return 1.0 / (1.0 + abs(self._target - result))


class ArithEvolutionStrategy(EvolutionStrategy):
    """EvolutionStrategy for the arith demo; no extra reporting needed."""


def make_arith_strategy(
    target: int = DEFAULT_TARGET,
    population_size: int = DEFAULT_POPULATION_SIZE,
    mutation_probability: float = DEFAULT_MUTATION_PROBABILITY,
    mutate_rate: float = DEFAULT_MUTATE_RATE,
    output_dir: str | None = None,
) -> tuple[ArithEvolutionStrategy, GenomeFactory]:
    """Return a ready-to-run ArithEvolutionStrategy and the genome factory."""
    factory = make_genome_factory()
    decoder = ArithDecoder(target)
    config = EvolutionConfig(
        population_size=population_size,
        mutation_probability=mutation_probability,
        termination_condition=lambda pop: (
            (g := pop.get_highest("fitness")) is not None and g.fitness >= 1.0
        ),
    )
    mutate_selecter: OperatorSelecter[MutateOperator] = OperatorSelecter(
        {ArithMutateOperator(factory, mutate_rate): 1.0}
    )
    crossover_selecter: OperatorSelecter[CrossoverOperator] = OperatorSelecter(
        {ArithCrossoverOperator(factory): 1.0}
    )
    reproduction = ReproductionStrategy(config, factory, crossover_selecter, mutate_selecter)
    evaluation = EvaluationStrategy(decoder)
    survival = SimpleGenerationalSurvivalFilter()
    strategy = ArithEvolutionStrategy(config, reproduction, evaluation, survival, output_dir)
    return strategy, factory


def make_population(
    factory: GenomeFactory, population_size: int = DEFAULT_POPULATION_SIZE
) -> Population:
    """Create an initial population of random arith genomes."""
    population = Population(0)
    population.add_all(factory(i, None) for i in range(population_size))
    return population


def run_arith(
    target: int = DEFAULT_TARGET,
    population_size: int = DEFAULT_POPULATION_SIZE,
    mutation_probability: float = DEFAULT_MUTATION_PROBABILITY,
    mutate_rate: float = DEFAULT_MUTATE_RATE,
    output_dir: str | None = None,
) -> Population:
    """Run the arith experiment and return the final population."""
    strategy, factory = make_arith_strategy(
        target, population_size, mutation_probability, mutate_rate, output_dir
    )
    population = make_population(factory, population_size)
    strategy.start(population)
    return population
