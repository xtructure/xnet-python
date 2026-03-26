"""Tests for xnet.xevolution.evolution: strategy components."""

import pytest

from xnet.xevolution.config import EvolutionConfig
from xnet.xevolution.evolution import (
    EvaluationStrategy,
    EvolutionStrategy,
    GenomeDecoder,
    ReproductionStrategy,
    SimpleGenerationalSurvivalFilter,
    SurvivalFilter,
)
from xnet.xevolution.genome import Genome
from xnet.xevolution.operator import (
    CopyMutateOperator,
    OperatorSelecter,
)
from xnet.xevolution.population import Population
from xnet.xutil import random_utils as ru


# ---------------------------------------------------------------------------
# Helpers / fixtures
# ---------------------------------------------------------------------------


def _genome(n: int, fitness: float = 1.0) -> Genome:
    g = Genome(n, float(n + 1))
    g.fitness = fitness
    return g


def _factory(id_number: int, data: object) -> Genome:
    return Genome(id_number, data)


class _ConstDecoder(GenomeDecoder):
    """Always returns a fixed fitness."""

    def __init__(self, fitness: float = 1.0) -> None:
        self._fitness = fitness

    def simulate(self, genome: Genome) -> float:
        return self._fitness


class _DataDecoder(GenomeDecoder):
    """Returns float(genome.data) as fitness."""

    def simulate(self, genome: Genome) -> float:
        return float(genome.data)  # type: ignore[arg-type]


class _SimpleEvalStrategy(EvaluationStrategy):
    def __init__(self, decoder: GenomeDecoder) -> None:
        super().__init__(decoder)


class _SimpleSurvivalFilter(SurvivalFilter):
    def mark_dead_genomes(self, population: Population) -> None:
        for genome in population:
            genome.mark_for_death()


def _make_config(n: int = 4, termination_condition=None) -> EvolutionConfig:
    return EvolutionConfig(
        population_size=n,
        mutation_probability=1.0,  # always mutate (deterministic)
        termination_condition=termination_condition,
    )


def _make_reproduction(config: EvolutionConfig) -> ReproductionStrategy:
    mutate_op = CopyMutateOperator(_factory)
    mutate_sel: OperatorSelecter = OperatorSelecter({mutate_op: 1.0})
    crossover_sel: OperatorSelecter = OperatorSelecter()
    return ReproductionStrategy(config, _factory, crossover_sel, mutate_sel)


def _make_population(n: int, start_id: int = 0, fitness: float = 1.0) -> Population:
    p = Population()
    for i in range(start_id, start_id + n):
        p.add(_genome(i, fitness=fitness))
    return p


# ---------------------------------------------------------------------------
# GenomeDecoder
# ---------------------------------------------------------------------------


def test_decoder_returns_fitness() -> None:
    d = _ConstDecoder(3.5)
    g = Genome(0, "d")
    assert d.simulate(g) == pytest.approx(3.5)


# ---------------------------------------------------------------------------
# EvaluationStrategy
# ---------------------------------------------------------------------------


def test_evaluate_population_sets_fitness_on_all_genomes() -> None:
    p = _make_population(3)
    strat = _SimpleEvalStrategy(_ConstDecoder(7.0))
    strat.evaluate_population(p)
    for genome in p:
        assert genome.fitness == pytest.approx(7.0)


def test_evaluation_strategy_exposes_decoder() -> None:
    d = _ConstDecoder(1.0)
    s = _SimpleEvalStrategy(d)
    assert s.genome_decoder is d


# ---------------------------------------------------------------------------
# SurvivalFilter — SimpleGenerationalSurvivalFilter
# ---------------------------------------------------------------------------


def test_simple_filter_marks_all_genomes_for_death() -> None:
    p = _make_population(4)
    f = SimpleGenerationalSurvivalFilter()
    f.mark_dead_genomes(p)
    for genome in p:
        assert genome.is_marked_for_death()


# ---------------------------------------------------------------------------
# ReproductionStrategy.mutate / crossover
# ---------------------------------------------------------------------------


def test_mutate_produces_child_with_parent_id() -> None:
    config = _make_config(4)
    repro = _make_reproduction(config)
    parent = _genome(0)
    child = repro.mutate(1, parent)
    assert child is not None
    assert child.parent1_id == parent.id


def test_mutate_sets_applied_op() -> None:
    config = _make_config(4)
    repro = _make_reproduction(config)
    child = repro.mutate(1, _genome(0))
    assert child is not None
    assert child.applied_op == "CopyMutateOperator"


def test_mutate_no_operators_returns_none() -> None:
    config = _make_config(4)
    crossover_sel: OperatorSelecter = OperatorSelecter()
    mutate_sel: OperatorSelecter = OperatorSelecter()
    repro = ReproductionStrategy(config, _factory, crossover_sel, mutate_sel)
    result = repro.mutate(1, _genome(0))
    assert result is None


# ---------------------------------------------------------------------------
# ReproductionStrategy.generate_children
# ---------------------------------------------------------------------------


def test_generate_children_produces_correct_count() -> None:
    config = _make_config(4)
    p = _make_population(4, fitness=1.0)
    repro = _make_reproduction(config)
    SimpleGenerationalSurvivalFilter().mark_dead_genomes(p)
    children = repro.generate_children(p)
    assert len(children) == 4


def test_generate_children_zero_when_no_dead() -> None:
    config = _make_config(4)
    p = _make_population(4)
    repro = _make_reproduction(config)
    # No genomes marked for death
    children = repro.generate_children(p)
    assert len(children) == 0


def test_generate_children_partial_death() -> None:
    config = _make_config(4)
    repro = _make_reproduction(config)
    p = _make_population(4)
    genomes = list(p)
    genomes[0].mark_for_death()
    genomes[1].mark_for_death()
    children = repro.generate_children(p)
    assert len(children) == 2


# ---------------------------------------------------------------------------
# EvolutionStrategy (concrete subclass for testing)
# ---------------------------------------------------------------------------


class _RecordingEvolutionStrategy(EvolutionStrategy):
    """Records how many times report() and epoch() are called."""

    def __init__(self, config, repro, eval_strat, survival):
        super().__init__(config, repro, eval_strat, survival)
        self.report_calls = 0
        self.epoch_calls_before_term = 0

    def report(self, population: Population) -> None:
        self.report_calls += 1


def test_initialize_evaluates_and_calls_report() -> None:
    config = _make_config(4)
    repro = _make_reproduction(config)
    eval_strat = _SimpleEvalStrategy(_ConstDecoder(1.0))
    survival = SimpleGenerationalSurvivalFilter()
    strat = _RecordingEvolutionStrategy(config, repro, eval_strat, survival)

    p = _make_population(4, fitness=0.0)
    strat.initialize(p)

    assert strat.report_calls == 1
    for g in p:
        assert g.fitness == pytest.approx(1.0)


def test_initialize_calls_refresh_stats() -> None:
    config = _make_config(4)
    repro = _make_reproduction(config)
    eval_strat = _SimpleEvalStrategy(_ConstDecoder(2.5))
    survival = SimpleGenerationalSurvivalFilter()
    strat = _RecordingEvolutionStrategy(config, repro, eval_strat, survival)

    p = _make_population(4)
    strat.initialize(p)
    assert p.get_average("fitness") is not None


def test_epoch_replaces_all_genomes() -> None:
    config = _make_config(4)
    repro = _make_reproduction(config)
    eval_strat = _SimpleEvalStrategy(_ConstDecoder(1.0))
    survival = SimpleGenerationalSurvivalFilter()
    strat = _RecordingEvolutionStrategy(config, repro, eval_strat, survival)

    p = _make_population(4, fitness=1.0)
    old_ids = p.ids()
    strat.epoch(p)
    new_ids = p.ids()
    assert len(new_ids) == 4
    assert new_ids.isdisjoint(old_ids)  # all children have fresh ids


def test_epoch_increments_population_age() -> None:
    config = _make_config(4)
    repro = _make_reproduction(config)
    eval_strat = _SimpleEvalStrategy(_ConstDecoder(1.0))
    survival = SimpleGenerationalSurvivalFilter()
    strat = _RecordingEvolutionStrategy(config, repro, eval_strat, survival)

    p = _make_population(4, fitness=1.0)
    strat.epoch(p)
    assert p.age == 1


def test_epoch_calls_report() -> None:
    config = _make_config(4)
    repro = _make_reproduction(config)
    eval_strat = _SimpleEvalStrategy(_ConstDecoder(1.0))
    survival = SimpleGenerationalSurvivalFilter()
    strat = _RecordingEvolutionStrategy(config, repro, eval_strat, survival)

    p = _make_population(4, fitness=1.0)
    strat.epoch(p)
    assert strat.report_calls == 1


def test_start_terminates_when_condition_met() -> None:
    ru.set_seed(0)
    # Terminate after age 3
    config = EvolutionConfig(
        population_size=4,
        mutation_probability=1.0,
        termination_condition=lambda pop: pop.age >= 3,
    )
    repro = _make_reproduction(config)
    eval_strat = _SimpleEvalStrategy(_ConstDecoder(1.0))
    survival = SimpleGenerationalSurvivalFilter()
    strat = _RecordingEvolutionStrategy(config, repro, eval_strat, survival)

    p = _make_population(4, fitness=1.0)
    strat.start(p)
    # initialize (1 report) + 3 epochs (3 reports) = 4 total
    assert strat.report_calls == 4
    assert p.age == 3


def test_is_terminated_false_when_no_condition() -> None:
    config = _make_config(4)
    repro = _make_reproduction(config)
    eval_strat = _SimpleEvalStrategy(_ConstDecoder(1.0))
    survival = SimpleGenerationalSurvivalFilter()
    strat = _RecordingEvolutionStrategy(config, repro, eval_strat, survival)
    p = _make_population(4)
    assert not strat.is_terminated(p)


def test_is_terminated_true_when_condition_satisfied() -> None:
    config = EvolutionConfig(
        population_size=4,
        termination_condition=lambda pop: True,
    )
    repro = _make_reproduction(config)
    eval_strat = _SimpleEvalStrategy(_ConstDecoder(1.0))
    survival = SimpleGenerationalSurvivalFilter()
    strat = _RecordingEvolutionStrategy(config, repro, eval_strat, survival)
    p = _make_population(4)
    assert strat.is_terminated(p)
