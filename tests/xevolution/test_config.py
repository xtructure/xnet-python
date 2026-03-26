"""Tests for xnet.xevolution.config: EvolutionConfig."""

import pytest

from xnet.xevolution.config import EvolutionConfig
from xnet.xevolution.population import Population


def test_config_stores_population_size() -> None:
    c = EvolutionConfig(population_size=50)
    assert c.population_size == 50


def test_config_default_mutation_probability() -> None:
    c = EvolutionConfig(population_size=10)
    assert c.mutation_probability == pytest.approx(0.5)


def test_config_default_termination_condition_none() -> None:
    c = EvolutionConfig(population_size=10)
    assert c.termination_condition is None


def test_config_custom_mutation_probability() -> None:
    c = EvolutionConfig(population_size=10, mutation_probability=0.8)
    assert c.mutation_probability == pytest.approx(0.8)


def test_config_termination_condition_stored() -> None:
    def cond(pop: Population) -> bool:
        return pop.age >= 5

    c = EvolutionConfig(population_size=10, termination_condition=cond)
    assert c.termination_condition is cond


def test_config_zero_population_size_raises() -> None:
    with pytest.raises(ValueError):
        EvolutionConfig(population_size=0)


def test_config_negative_population_size_raises() -> None:
    with pytest.raises(ValueError):
        EvolutionConfig(population_size=-1)


def test_config_negative_mutation_probability_raises() -> None:
    with pytest.raises(ValueError):
        EvolutionConfig(population_size=10, mutation_probability=-0.1)


def test_config_mutation_probability_above_one_raises() -> None:
    with pytest.raises(ValueError):
        EvolutionConfig(population_size=10, mutation_probability=1.1)


def test_config_boundary_mutation_probability_zero() -> None:
    c = EvolutionConfig(population_size=10, mutation_probability=0.0)
    assert c.mutation_probability == 0.0


def test_config_boundary_mutation_probability_one() -> None:
    c = EvolutionConfig(population_size=10, mutation_probability=1.0)
    assert c.mutation_probability == 1.0


def test_config_is_frozen() -> None:
    c = EvolutionConfig(population_size=10)
    with pytest.raises((AttributeError, TypeError)):
        c.population_size = 20  # type: ignore[misc]
