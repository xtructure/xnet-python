"""Core evolutionary strategy and supporting components.

Covers:
  GenomeDecoder                      — ABC for genome evaluation
  EvaluationStrategy                 — ABC that calls GenomeDecoder on each genome
  SurvivalFilter                     — ABC that marks genomes for death
  SimpleGenerationalSurvivalFilter   — concrete: mark every genome for death
  ReproductionStrategy               — concrete: fitness-weighted mutation/crossover
  EvolutionStrategy                  — ABC that orchestrates the full epoch loop

Collapses multiple Java interface + abstract + impl layers into a flat hierarchy.
"""

from __future__ import annotations

import os
from abc import ABC, abstractmethod
from collections.abc import Callable

from xnet.xevolution.config import EvolutionConfig
from xnet.xevolution.genome import Genome
from xnet.xevolution.operator import (
    CrossoverOperator,
    MutateOperator,
    OperationFailed,
    OperatorSelecter,
)
from xnet.xevolution.population import Population
from xnet.xutil import random_utils as ru


class GenomeDecoder(ABC):
    """Decodes and evaluates a Genome, returning its fitness.

    Collapses Java's GenomeDecoder<D,T> interface; the generic phenotype T is
    dropped — simulate() returns the fitness score directly.
    """

    @abstractmethod
    def simulate(self, genome: Genome) -> float:
        """Return the fitness of the given genome."""


class EvaluationStrategy(ABC):
    """Evaluates every genome in a population using a GenomeDecoder.

    Collapses AbstractEvaluationStrategy + EvaluationStrategyImpl.
    """

    def __init__(self, genome_decoder: GenomeDecoder) -> None:
        self._decoder = genome_decoder

    @property
    def genome_decoder(self) -> GenomeDecoder:
        return self._decoder

    def evaluate_population(self, population: Population) -> None:
        """Set fitness on every genome in the population."""
        for genome in population:
            genome.fitness = self._decoder.simulate(genome)


class SurvivalFilter(ABC):
    """Marks genomes for death each generation.

    Collapses AbstractSurvivalFilter + SurvivalFilterImpl.
    """

    @abstractmethod
    def mark_dead_genomes(self, population: Population) -> None:
        """Mark genomes that should not survive to the next generation."""


class SimpleGenerationalSurvivalFilter(SurvivalFilter):
    """Marks every current genome for death (full generational replacement).

    Equivalent to Java's AbstractSurvivalFilter default implementation.
    """

    def mark_dead_genomes(self, population: Population) -> None:
        for genome in population:
            genome.mark_for_death()


class ReproductionStrategy:
    """Generates child genomes via fitness-weighted mutation and crossover.

    Collapses AbstractReproductionStrategy + ReproductionStrategyImpl.

    The number of children produced equals the number of genomes marked for
    death, so the population size stays at config.population_size after
    dead genomes are removed and children are added.
    """

    def __init__(
        self,
        config: EvolutionConfig,
        genome_factory: Callable[[int, object], Genome],
        crossover_selecter: OperatorSelecter[CrossoverOperator],
        mutate_selecter: OperatorSelecter[MutateOperator],
    ) -> None:
        self._config = config
        self._factory = genome_factory
        self._crossover_selecter = crossover_selecter
        self._mutate_selecter = mutate_selecter

    @property
    def config(self) -> EvolutionConfig:
        return self._config

    def mutate(self, id_number: int, genome: Genome) -> Genome | None:
        """Try each available mutate operator in turn; return child or None."""
        child: Genome | None = None
        while self._mutate_selecter.available() > 0:
            op = self._mutate_selecter.select()
            try:
                child = op.mutate(id_number, genome)
                child.parent1_id = genome.id
                child.applied_op = type(op).__name__
                break
            except OperationFailed:
                pass
        self._mutate_selecter.reset()
        return child

    def crossover(self, id_number: int, genome1: Genome, genome2: Genome) -> Genome | None:
        """Try each available crossover operator in turn; return child or None."""
        child: Genome | None = None
        while self._crossover_selecter.available() > 0:
            op = self._crossover_selecter.select()
            try:
                child = op.crossover(id_number, genome1, genome2)
                child.parent1_id = genome1.id
                child.parent2_id = genome2.id
                child.applied_op = type(op).__name__
                break
            except OperationFailed:
                pass
        self._crossover_selecter.reset()
        return child

    def generate_children(self, population: Population) -> set[Genome]:
        """Produce enough children to replace all dead genomes."""
        count = self._config.population_size
        for genome in population:
            if not genome.is_marked_for_death():
                count -= 1
        if count <= 0:
            return set()

        ids = sorted(population.ids())
        id_number = 0
        for gid in ids:
            if gid.instance_nums:
                id_number = max(id_number, gid.instance_nums[-1] + 1)

        weights = [
            population.get(gid).fitness  # type: ignore[union-attr]
            for gid in ids
        ]
        normalized = ru.normalize_weights(weights)

        children: set[Genome] = set()
        index = 0
        while len(children) < count:
            do_mutate = ru.event_occurs(self._config.mutation_probability)
            if do_mutate:
                index = ru.roulette_select(index, weights) if normalized else ru.next_int(len(ids))
                parent = population.get(ids[index])
                assert parent is not None
                child = self.mutate(id_number, parent)
            else:
                index = ru.roulette_select(index, weights) if normalized else ru.next_int(len(ids))
                parent1 = population.get(ids[index])
                assert parent1 is not None
                index = ru.roulette_select(index, weights) if normalized else ru.next_int(len(ids))
                parent2 = population.get(ids[index])
                assert parent2 is not None
                child = self.crossover(id_number, parent1, parent2)
            if child is None:
                continue
            id_number += 1
            children.add(child)
        return children


class EvolutionStrategy(ABC):
    """Runs the full evolutionary process on a Population.

    Collapses AbstractEvolutionStrategy + EvolutionStrategyImpl.

    Subclasses override report() for custom output, and may override
    is_terminated() for custom stopping criteria beyond config.termination_condition.
    """

    def __init__(
        self,
        config: EvolutionConfig,
        reproduction_strategy: ReproductionStrategy,
        evaluation_strategy: EvaluationStrategy,
        survival_filter: SurvivalFilter,
        output_dir: str | None = None,
    ) -> None:
        self._config = config
        self._reproduction = reproduction_strategy
        self._evaluation = evaluation_strategy
        self._survival = survival_filter
        self._output_dir = output_dir

    @property
    def config(self) -> EvolutionConfig:
        return self._config

    @property
    def reproduction_strategy(self) -> ReproductionStrategy:
        return self._reproduction

    @property
    def evaluation_strategy(self) -> EvaluationStrategy:
        return self._evaluation

    @property
    def survival_filter(self) -> SurvivalFilter:
        return self._survival

    @property
    def output_dir(self) -> str | None:
        return self._output_dir

    def is_terminated(self, population: Population) -> bool:
        """Return True when evolution should stop.

        Default: delegates to config.termination_condition if set.
        Override for custom or compound termination logic.
        """
        cond = self._config.termination_condition
        return cond is not None and cond(population)

    def start(self, population: Population) -> None:
        """Run initialize() then epoch() until is_terminated() is True."""
        self.initialize(population)
        while not self.is_terminated(population):
            self.epoch(population)

    def initialize(self, population: Population) -> None:
        """Evaluate initial population and produce the first report."""
        self._evaluation.evaluate_population(population)
        population.refresh_stats()
        self.report(population)

    def epoch(self, population: Population) -> None:
        """Run one evolutionary epoch:
        1. Mark dead genomes (survival filter)
        2. Generate children (reproduction)
        3. Remove dead genomes from population
        4. Add children to population
        5. Evaluate new genomes
        6. Refresh statistics
        7. Increment population age
        8. Report
        """
        self._survival.mark_dead_genomes(population)
        children = self._reproduction.generate_children(population)
        population.remove_dead_genomes()
        population.add_all(children)
        self._evaluation.evaluate_population(population)
        population.refresh_stats()
        population.increment_age()
        self.report(population)

    def report(self, population: Population) -> None:
        """Report population state; optionally write to output_dir.

        Default implementation writes a JSON snapshot when output_dir is set.
        Override to add logging, plotting, or other output.
        """
        if self._output_dir is not None:
            from xnet.xevolution import persistence  # noqa: PLC0415

            os.makedirs(self._output_dir, exist_ok=True)
            persistence.write_population(population, self._output_dir)
