"""Tests for xnet.xutil.random_utils.

Statistical tests use a fixed seed and enough trials to give high confidence
without being brittle. Exact sequence comparison against Java is not attempted
(different RNG implementations — see migration_decisions.md).
"""

import math

import pytest

from xnet.xutil.config import Range
from xnet.xutil.random_utils import (
    event_occurs,
    next_boolean,
    next_double,
    next_double_between,
    next_gaussian,
    next_gaussian_clamped,
    next_int,
    next_int_between,
    normalize_weights,
    normalize_weights_map,
    randomly_adjust_gaussian,
    randomly_adjust_uniform,
    roulette_select,
    roulette_select_map,
    roulette_select_map_unnormalized,
    roulette_select_unnormalized,
    select,
    set_seed,
    shuffle,
)

_TRIALS = 10_000


# ---------------------------------------------------------------------------
# Seeded determinism
# ---------------------------------------------------------------------------


def test_set_seed_produces_same_sequence() -> None:
    set_seed(42)
    first = [next_double() for _ in range(20)]
    set_seed(42)
    second = [next_double() for _ in range(20)]
    assert first == second


def test_different_seeds_produce_different_sequences() -> None:
    set_seed(1)
    a = [next_double() for _ in range(10)]
    set_seed(2)
    b = [next_double() for _ in range(10)]
    assert a != b


# ---------------------------------------------------------------------------
# next_double / next_float / next_boolean
# ---------------------------------------------------------------------------


def test_next_double_in_unit_interval() -> None:
    set_seed(0)
    for _ in range(1000):
        v = next_double()
        assert 0.0 <= v < 1.0


def test_next_double_between_in_range() -> None:
    set_seed(0)
    for _ in range(1000):
        v = next_double_between(-5.0, 5.0)
        assert -5.0 <= v <= 5.0


def test_next_double_between_same_min_max() -> None:
    set_seed(0)
    assert next_double_between(3.14, 3.14) == pytest.approx(3.14)


def test_next_boolean_roughly_half_true() -> None:
    set_seed(0)
    trues = sum(1 for _ in range(_TRIALS) if next_boolean())
    assert 0.45 * _TRIALS < trues < 0.55 * _TRIALS


# ---------------------------------------------------------------------------
# next_int / next_int_between
# ---------------------------------------------------------------------------


def test_next_int_within_range() -> None:
    set_seed(0)
    for _ in range(1000):
        v = next_int(10)
        assert 0 <= v < 10


def test_next_int_covers_all_values() -> None:
    set_seed(0)
    seen = set()
    for _ in range(1000):
        seen.add(next_int(5))
    assert seen == {0, 1, 2, 3, 4}


def test_next_int_between_inclusive() -> None:
    set_seed(0)
    seen = set()
    for _ in range(1000):
        v = next_int_between(3, 7)
        assert 3 <= v <= 7
        seen.add(v)
    assert seen == {3, 4, 5, 6, 7}


# ---------------------------------------------------------------------------
# next_gaussian
# ---------------------------------------------------------------------------


def test_next_gaussian_mean_approx_zero() -> None:
    set_seed(0)
    values = [next_gaussian() for _ in range(_TRIALS)]
    mean = sum(values) / len(values)
    assert abs(mean) < 0.05


def test_next_gaussian_custom_mu_sigma() -> None:
    set_seed(0)
    values = [next_gaussian(mu=10.0, sigma=2.0) for _ in range(_TRIALS)]
    mean = sum(values) / len(values)
    assert abs(mean - 10.0) < 0.1


def test_next_gaussian_clamped_stays_in_range() -> None:
    set_seed(0)
    for _ in range(500):
        v = next_gaussian_clamped(0.0, 1.0, -1.0, 1.0)
        assert -1.0 <= v <= 1.0


# ---------------------------------------------------------------------------
# Parameter adjusters
# ---------------------------------------------------------------------------


def test_randomly_adjust_uniform_stays_in_range() -> None:
    set_seed(0)
    r: Range[float] = Range(0.0, 1.0)
    for _ in range(500):
        v = randomly_adjust_uniform(0.5, r)
        assert 0.0 <= v <= 1.0


def test_randomly_adjust_uniform_no_range() -> None:
    set_seed(0)
    # Should not raise; returns a finite float.
    v = randomly_adjust_uniform(0.0)
    assert math.isfinite(v)


def test_randomly_adjust_gaussian_stays_in_range() -> None:
    set_seed(0)
    r: Range[float] = Range(0.0, 1.0)
    for _ in range(500):
        v = randomly_adjust_gaussian(0.5, r)
        assert 0.0 <= v <= 1.0


# ---------------------------------------------------------------------------
# normalize_weights (list form)
# ---------------------------------------------------------------------------


def test_normalize_weights_sums_to_one() -> None:
    weights = [1.0, 2.0, 3.0, 4.0]
    assert normalize_weights(weights)
    assert sum(weights) == pytest.approx(1.0)


def test_normalize_weights_maintains_relative_proportions() -> None:
    weights = [1.0, 3.0]
    normalize_weights(weights)
    assert weights[1] == pytest.approx(3 * weights[0])


def test_normalize_weights_returns_false_for_negative() -> None:
    weights = [1.0, -0.5, 2.0]
    assert not normalize_weights(weights)


def test_normalize_weights_returns_false_for_all_zero() -> None:
    weights = [0.0, 0.0, 0.0]
    assert not normalize_weights(weights)


def test_normalize_weights_with_smoothing() -> None:
    weights = [1.0, 0.0]
    normalize_weights(weights, smoothing_factor=0.1)
    # Both weights should now be > 0
    assert all(w > 0 for w in weights)
    assert sum(weights) == pytest.approx(1.0)


# ---------------------------------------------------------------------------
# normalize_weights_map
# ---------------------------------------------------------------------------


def test_normalize_weights_map_sums_to_one() -> None:
    weights = {"a": 1.0, "b": 3.0}
    result = normalize_weights_map(weights)
    assert result is not None
    assert sum(result.values()) == pytest.approx(1.0)


def test_normalize_weights_map_returns_none_for_zero_sum() -> None:
    assert normalize_weights_map({"a": 0.0, "b": 0.0}) is None


# ---------------------------------------------------------------------------
# roulette_select (list form)
# ---------------------------------------------------------------------------


def test_roulette_select_distribution_matches_weights() -> None:
    set_seed(0)
    weights = [0.1, 0.2, 0.7]
    assert normalize_weights(weights)
    counts = [0, 0, 0]
    for _ in range(_TRIALS):
        i = roulette_select(0, weights)
        counts[i] += 1
    assert abs(counts[0] / _TRIALS - 0.1) < 0.02
    assert abs(counts[1] / _TRIALS - 0.2) < 0.02
    assert abs(counts[2] / _TRIALS - 0.7) < 0.02


def test_roulette_select_out_of_range_raises() -> None:
    with pytest.raises(ValueError):
        roulette_select(5, [0.5, 0.5])


def test_roulette_select_unnormalized_falls_back_on_zero_sum() -> None:
    set_seed(0)
    # All zeros → uniform fallback
    seen = set()
    for _ in range(200):
        seen.add(roulette_select_unnormalized(0, [0.0, 0.0, 0.0]))
    assert len(seen) > 1


# ---------------------------------------------------------------------------
# roulette_select_map / roulette_select_map_unnormalized
# ---------------------------------------------------------------------------


def test_roulette_select_map_distribution() -> None:
    set_seed(0)
    weights = normalize_weights_map({"a": 1.0, "b": 9.0})
    assert weights is not None
    counts: dict[str, int] = {"a": 0, "b": 0}
    for _ in range(_TRIALS):
        k = roulette_select_map(weights)
        counts[k] += 1
    assert abs(counts["a"] / _TRIALS - 0.1) < 0.02
    assert abs(counts["b"] / _TRIALS - 0.9) < 0.02


def test_roulette_select_map_unnormalized() -> None:
    set_seed(0)
    weights = {"x": 1.0, "y": 4.0}
    counts: dict[str, int] = {"x": 0, "y": 0}
    for _ in range(_TRIALS):
        k = roulette_select_map_unnormalized(weights)
        counts[k] += 1
    assert abs(counts["x"] / _TRIALS - 0.2) < 0.02
    assert abs(counts["y"] / _TRIALS - 0.8) < 0.02


# ---------------------------------------------------------------------------
# select
# ---------------------------------------------------------------------------


def test_select_returns_element_from_collection() -> None:
    set_seed(0)
    items = [1, 2, 3, 4, 5]
    for _ in range(100):
        assert select(items) in items


def test_select_uniform_distribution() -> None:
    set_seed(0)
    items = list(range(5))
    counts = [0] * 5
    for _ in range(_TRIALS):
        counts[select(items)] += 1
    for c in counts:
        assert abs(c / _TRIALS - 0.2) < 0.02


def test_select_excludes_ignores() -> None:
    set_seed(0)
    items = [1, 2, 3]
    for _ in range(100):
        assert select(items, [2, 3]) == 1


def test_select_raises_if_no_candidates() -> None:
    with pytest.raises(ValueError):
        select([1, 2], [1, 2])


def test_select_empty_collection_raises() -> None:
    with pytest.raises(ValueError):
        select([])


# ---------------------------------------------------------------------------
# shuffle
# ---------------------------------------------------------------------------


def test_shuffle_contains_all_elements() -> None:
    set_seed(0)
    items = list(range(10))
    result = shuffle(items)
    assert sorted(result) == items


def test_shuffle_excludes_ignores() -> None:
    set_seed(0)
    items = [1, 2, 3, 4, 5]
    result = shuffle(items, [3, 5])
    assert 3 not in result
    assert 5 not in result
    assert sorted(result) == [1, 2, 4]


def test_shuffle_does_not_modify_original() -> None:
    items = [1, 2, 3]
    original = items[:]
    shuffle(items)
    assert items == original


# ---------------------------------------------------------------------------
# event_occurs
# ---------------------------------------------------------------------------


def test_event_occurs_probability_zero_never() -> None:
    set_seed(0)
    assert not any(event_occurs(0.0) for _ in range(1000))


def test_event_occurs_probability_one_always() -> None:
    set_seed(0)
    assert all(event_occurs(1.0) for _ in range(1000))


def test_event_occurs_probability_half() -> None:
    set_seed(0)
    trues = sum(1 for _ in range(_TRIALS) if event_occurs(0.5))
    assert 0.45 * _TRIALS < trues < 0.55 * _TRIALS
